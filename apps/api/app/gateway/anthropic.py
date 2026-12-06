"""Anthropic Messages 协议 ↔ OpenAI Chat Completions 协议的适配层。

为什么需要
----------
平台对外只暴露 OpenAI 兼容接口（`/v1/chat/completions`），但上游可能是 Claude
官方协议。两者差别不在字段名，而在**三件会算错钱、出错还不报错的事**：

1. **缓存 token 不在 `input_tokens` 里**。Anthropic 把 `cache_creation_input_tokens`
   与 `cache_read_input_tokens` 单列，`input_tokens` 只是未命中缓存的部分。
   直接拿 `input_tokens` 当 prompt_tokens，命中缓存的请求会被少算一大截。
2. **流式 usage 的位置不同**。OpenAI 要显式 `stream_options.include_usage` 才给；
   Anthropic 的流自带（`message_start` 给输入、`message_delta` 给输出），而且它
   不认 `stream_options`，塞进去直接 400。
3. **工具调用的形状不同**。OpenAI 把 `tool_calls` 挂在 message 上、参数是 JSON 字符串；
   Anthropic 是 `tool_use` / `tool_result` 内容块，参数是对象。

本模块只做转换，不碰数据库、不发请求，因此可以完整单测。
"""

import codecs
import json
import re
import time
from typing import Any

ANTHROPIC_VERSION = "2023-06-01"
#: Anthropic 的 `max_tokens` 是必填字段，客户端没传时的兜底
DEFAULT_MAX_TOKENS = 4096


# ---------------------------------------------------------------- 请求转换


def openai_to_anthropic(payload: dict, model: str | None = None) -> dict:
    """OpenAI Chat Completions 请求体 → Anthropic Messages 请求体。"""
    body: dict[str, Any] = {
        "model": model or payload.get("model"),
        "max_tokens": payload.get("max_tokens") or payload.get("max_output_tokens") or DEFAULT_MAX_TOKENS,
    }

    system_parts: list[str] = []
    messages: list[dict] = []

    for message in payload.get("messages") or []:
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        content = message.get("content", "")

        if role == "system":
            text = content_to_text(content)
            if text:
                system_parts.append(text)
            continue

        if role == "tool":
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": message.get("tool_call_id", ""),
                            "content": content_to_text(content),
                        }
                    ],
                }
            )
            continue

        if role == "assistant":
            blocks: list[dict] = []
            text_content = content_to_blocks(content)
            if text_content:
                blocks.append({"type": "text", "text": text_content})
            for call in message.get("tool_calls") or []:
                if not isinstance(call, dict) or call.get("type") != "function":
                    continue
                function = call.get("function") or {}
                arguments = function.get("arguments", "{}")
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except json.JSONDecodeError:
                        arguments = {}
                blocks.append(
                    {
                        "type": "tool_use",
                        "id": call.get("id", ""),
                        "name": function.get("name", ""),
                        "input": arguments if isinstance(arguments, dict) else {},
                    }
                )
            if blocks:
                messages.append({"role": "assistant", "content": blocks})
            continue

        if role == "user":
            converted = content_to_anthropic_content(content)
            if converted:
                messages.append({"role": "user", "content": converted})
            continue

    if system_parts:
        body["system"] = "\n\n".join(system_parts)

    # Anthropic 不接受「没有 user 消息」的请求（纯 system 或纯工具链会撞上），
    # 补一条占位消息，避免整次调用被打成 400。
    if not messages:
        messages.append({"role": "user", "content": "(continuing conversation)"})

    body["messages"] = messages

    for key in ("temperature", "top_p", "stream"):
        if key in payload:
            body[key] = payload[key]

    if "stop" in payload:
        stop = payload["stop"]
        body["stop_sequences"] = stop if isinstance(stop, list) else [stop]

    tools = openai_tools_to_anthropic(payload.get("tools") or [])
    if tools:
        body["tools"] = tools

    tool_choice = openai_tool_choice_to_anthropic(payload.get("tool_choice"))
    if tool_choice:
        body["tool_choice"] = tool_choice

    return body


def content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(part.get("text") or "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        )
    return "" if content is None else str(content)


def content_to_blocks(content: Any) -> str:
    """assistant 文本：多模态数组里只保留 text，其余（图片等）无法映射成 tool_use。"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(part.get("text") or "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        )
    return "" if content is None else str(content)


def content_to_anthropic_content(content: Any) -> Any:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        converted: list[dict] = []
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text" or "text" in part:
                converted.append({"type": "text", "text": str(part.get("text") or "")})
            elif part.get("type") == "image_url":
                url = (part.get("image_url") or {}).get("url") or ""
                converted.append(image_block(url))
        return converted
    return "" if content is None else str(content)


def image_block(url: str) -> dict:
    """OpenAI 的 image_url → Anthropic 的 image 块（支持 data URL 与 http URL）。"""
    if url.startswith("data:"):
        header, _, data = url.partition(",")
        media_type = header[5:].split(";")[0] or "image/png"
        return {
            "type": "image",
            "source": {"type": "base64", "media_type": media_type, "data": data},
        }
    return {"type": "image", "source": {"type": "url", "url": url}}


def openai_tools_to_anthropic(tools: list) -> list[dict]:
    converted: list[dict] = []
    for tool in tools:
        if not isinstance(tool, dict) or tool.get("type") != "function":
            continue
        function = tool.get("function")
        if not isinstance(function, dict):
            continue
        converted.append(
            {
                "name": function.get("name", ""),
                "description": function.get("description", ""),
                "input_schema": function.get("parameters") or {},
            }
        )
    return converted


def openai_tool_choice_to_anthropic(tool_choice: Any) -> dict | None:
    if not tool_choice:
        return None
    if tool_choice == "auto":
        return {"type": "auto"}
    if tool_choice == "none":
        return {"type": "none"}
    if tool_choice == "required":
        return {"type": "any"}
    if isinstance(tool_choice, str):
        return {"type": "tool", "name": tool_choice}
    if isinstance(tool_choice, dict):
        if tool_choice.get("type") in ("auto", "none", "any"):
            return {"type": tool_choice["type"]}
        function = tool_choice.get("function") or {}
        name = function.get("name") or tool_choice.get("name")
        if name:
            return {"type": "tool", "name": name}
    return None


# ---------------------------------------------------------------- 响应转换


def map_stop_reason(stop_reason: str | None) -> str | None:
    return {
        "end_turn": "stop",
        "max_tokens": "length",
        "stop_sequence": "stop",
        "tool_use": "tool_calls",
    }.get(stop_reason or "")


def anthropic_to_openai(resp: dict) -> dict:
    """Anthropic Messages 响应 → OpenAI Chat Completions 响应。"""
    blocks = resp.get("content") or []
    text = "".join(
        block.get("text", "")
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "text"
    )

    message: dict[str, Any] = {"role": "assistant", "content": text}

    tool_calls = [
        {
            "id": block.get("id"),
            "type": "function",
            "function": {
                "name": block.get("name", ""),
                "arguments": json.dumps(block.get("input") or {}, ensure_ascii=False),
            },
        }
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "tool_use"
    ]
    if tool_calls:
        message["tool_calls"] = tool_calls

    usage = resp.get("usage") or {}
    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    cache_creation = int(usage.get("cache_creation_input_tokens") or 0)
    cache_read = int(usage.get("cache_read_input_tokens") or 0)
    # 缓存部分不在 input_tokens 里，必须并进 prompt_tokens，否则命中缓存的请求被少算
    prompt_tokens = input_tokens + cache_creation + cache_read

    return {
        "id": resp.get("id"),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": resp.get("model", ""),
        "choices": [
            {
                "index": 0,
                "message": message,
                "finish_reason": map_stop_reason(resp.get("stop_reason")),
            }
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": output_tokens,
            "total_tokens": prompt_tokens + output_tokens,
            "prompt_tokens_details": {"cached_tokens": cache_read},
        },
    }


# ---------------------------------------------------------------- 流式转换


class IncrementalUtf8Decoder:
    """跨 chunk 的 UTF-8 增量解码器。

    TCP/HTTP 的分片边界与字符边界无关：一个汉字（3 字节）或 emoji（4 字节）
    完全可能被切在两个 chunk 中间。单次 `decode` 会把这段不完整序列判成非法字节，
    用 `errors='replace'` 换成 U+FFFD 之后**不可恢复** —— 字节已经丢了。
    """

    def __init__(self, errors: str = "replace") -> None:
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors)

    def decode(self, chunk: bytes) -> str:
        return self._decoder.decode(chunk, final=False)

    def flush(self) -> str:
        return self._decoder.decode(b"", final=True)


_EVENT_BOUNDARY = re.compile(r"\r?\n\r?\n")


class AnthropicStreamToOpenAIConverter:
    """Anthropic Messages SSE → OpenAI Chat Completions SSE。

    用法：`for chunk in upstream: for event in converter.feed(chunk): yield event`，
    流结束时再 `converter.finish()`。`usage` 在流结束后给出完整用量。
    """

    def __init__(self, model: str = "") -> None:
        self.buffer = ""
        self.message_id = ""
        self.model = model
        self.created = int(time.time())
        self.sent_done = False
        self.stop_reason: str | None = None
        self.input_tokens = 0
        self.output_tokens = 0
        self.cache_creation_tokens = 0
        self.cache_read_tokens = 0
        #: 累计的文本，用于上游没给 usage 时估算输出 token
        self.text = ""
        self._decoder = IncrementalUtf8Decoder()

    @property
    def usage(self) -> dict[str, Any]:
        prompt_tokens = self.input_tokens + self.cache_creation_tokens + self.cache_read_tokens
        return {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": self.output_tokens,
            "total_tokens": prompt_tokens + self.output_tokens,
            "prompt_tokens_details": {"cached_tokens": self.cache_read_tokens},
        }

    def feed(self, chunk: bytes) -> list[str]:
        events: list[str] = []
        self.buffer += self._decoder.decode(chunk)

        while True:
            match = _EVENT_BOUNDARY.search(self.buffer)
            if match is None:
                break
            raw_event = self.buffer[: match.start()]
            self.buffer = self.buffer[match.end() :]
            event_name, data = self._parse_event(raw_event)
            if data is None:
                continue
            events.extend(self._process_event(event_name, data))
        return events

    def finish(self) -> list[str]:
        if self.sent_done:
            return []
        self.sent_done = True
        return ["data: [DONE]\n\n"]

    def _parse_event(self, raw_event: str) -> tuple[str, dict | None]:
        event_name = ""
        data_lines: list[str] = []
        for line in raw_event.splitlines():
            line = line.strip()
            if line.startswith("event:"):
                event_name = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
        if not data_lines:
            return event_name, None
        try:
            return event_name, json.loads("\n".join(data_lines))
        except json.JSONDecodeError:
            return event_name, None

    def _process_event(self, event_name: str, data: dict) -> list[str]:
        event_type = data.get("type") or event_name

        if event_type == "message_start":
            message = data.get("message") or {}
            self.message_id = message.get("id") or self.message_id
            self.model = message.get("model") or self.model
            usage = message.get("usage") or {}
            self.input_tokens = int(usage.get("input_tokens") or self.input_tokens or 0)
            self.output_tokens = int(usage.get("output_tokens") or self.output_tokens or 0)
            self.cache_creation_tokens = int(
                usage.get("cache_creation_input_tokens") or self.cache_creation_tokens or 0
            )
            self.cache_read_tokens = int(
                usage.get("cache_read_input_tokens") or self.cache_read_tokens or 0
            )
            return [self._chunk({"role": "assistant"})]

        if event_type == "content_block_start":
            index = int(data.get("index") or 0)
            block = data.get("content_block") or {}
            if block.get("type") != "tool_use":
                return []
            return [
                self._chunk(
                    {
                        "tool_calls": [
                            {
                                "index": index,
                                "id": block.get("id"),
                                "type": "function",
                                "function": {
                                    "name": block.get("name", ""),
                                    "arguments": "",
                                },
                            }
                        ]
                    }
                )
            ]

        if event_type == "content_block_delta":
            index = int(data.get("index") or 0)
            delta = data.get("delta") or {}
            if delta.get("type") == "text_delta":
                text = delta.get("text", "")
                self.text += text
                return [self._chunk({"content": text})]
            if delta.get("type") == "input_json_delta":
                partial = delta.get("partial_json", "")
                return [
                    self._chunk(
                        {
                            "tool_calls": [
                                {"index": index, "function": {"arguments": partial}}
                            ]
                        }
                    )
                ]
            return []

        if event_type == "message_delta":
            delta = data.get("delta") or {}
            self.stop_reason = delta.get("stop_reason") or self.stop_reason
            usage = data.get("usage") or {}
            if "output_tokens" in usage:
                self.output_tokens = int(usage.get("output_tokens") or 0)
            if "cache_creation_input_tokens" in usage:
                self.cache_creation_tokens = int(usage.get("cache_creation_input_tokens") or 0)
            if "cache_read_input_tokens" in usage:
                self.cache_read_tokens = int(usage.get("cache_read_input_tokens") or 0)
            return [
                self._chunk(
                    {},
                    finish_reason=map_stop_reason(self.stop_reason),
                    usage=self.usage,
                )
            ]

        if event_type == "message_stop":
            return self.finish()

        return []

    def _chunk(
        self,
        delta: dict,
        finish_reason: str | None = None,
        usage: dict | None = None,
    ) -> str:
        payload: dict[str, Any] = {
            "id": self.message_id,
            "object": "chat.completion.chunk",
            "created": self.created,
            "model": self.model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
        }
        if usage is not None:
            payload["usage"] = usage
        return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ---------------------------------------------------------------- 端点与鉴权


def anthropic_endpoint(base_url: str, path: str = "messages") -> str:
    """Anthropic 端点：`{base}/messages`；裸域名补一层 `/v1`。

    Anthropic 官方路径是 `/v1/messages`。用户通常把 base_url 配成
    `https://api.anthropic.com/v1`，此时原样拼接即可；只给了裸域名才补 `/v1`。
    """
    base = (base_url or "").strip().rstrip("/")
    if not base:
        base = "https://api.anthropic.com/v1"
    if not re.search(r"/v\d", base, re.I) and "/api/" not in base.lower():
        base = f"{base}/v1"
    return f"{base}/{path.lstrip('/')}"


def anthropic_headers(api_key: str) -> dict[str, str]:
    """Anthropic 用 `x-api-key` + `anthropic-version`，**不是** Bearer。"""
    return {
        "content-type": "application/json",
        "x-api-key": api_key or "",
        "anthropic-version": ANTHROPIC_VERSION,
    }
