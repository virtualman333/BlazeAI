"""Anthropic 适配层用例：口径错了不会报错，只会少收钱，所以必须钉住。"""

import json

from app.gateway.anthropic import (
    AnthropicStreamToOpenAIConverter,
    anthropic_endpoint,
    anthropic_headers,
    anthropic_to_openai,
    map_stop_reason,
    openai_to_anthropic,
)


# ---------- 请求转换 ----------


def test_system_messages_become_system_field():
    body = openai_to_anthropic(
        {
            "model": "gpt-4o",
            "messages": [
                {"role": "system", "content": "你是助手"},
                {"role": "system", "content": [{"type": "text", "text": "只答中文"}]},
                {"role": "user", "content": "你好"},
            ],
        },
        "claude-sonnet-4-5",
    )
    assert body["system"] == "你是助手\n\n只答中文"
    assert body["model"] == "claude-sonnet-4-5"
    assert body["messages"] == [{"role": "user", "content": "你好"}]


def test_max_tokens_is_always_present():
    # Anthropic 的 max_tokens 是必填，缺了直接 400
    assert openai_to_anthropic({"messages": [{"role": "user", "content": "x"}]})["max_tokens"] == 4096
    assert (
        openai_to_anthropic({"messages": [], "max_output_tokens": 128})["max_tokens"] == 128
    )


def test_no_user_message_gets_placeholder():
    body = openai_to_anthropic({"messages": [{"role": "system", "content": "只有系统提示"}]})
    assert body["messages"] == [{"role": "user", "content": "(continuing conversation)"}]


def test_tool_calls_and_results_convert():
    body = openai_to_anthropic(
        {
            "messages": [
                {"role": "user", "content": "北京天气"},
                {
                    "role": "assistant",
                    "content": "我查一下",
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "get_weather",
                                "arguments": '{"city": "北京"}',
                            },
                        }
                    ],
                },
                {"role": "tool", "tool_call_id": "call_1", "content": "晴 3℃"},
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "description": "查天气",
                        "parameters": {"type": "object", "properties": {}},
                    },
                }
            ],
            "tool_choice": "required",
        }
    )
    assistant = body["messages"][1]
    assert assistant["content"][0] == {"type": "text", "text": "我查一下"}
    assert assistant["content"][1] == {
        "type": "tool_use",
        "id": "call_1",
        "name": "get_weather",
        "input": {"city": "北京"},
    }
    assert body["messages"][2]["content"][0] == {
        "type": "tool_result",
        "tool_use_id": "call_1",
        "content": "晴 3℃",
    }
    assert body["tools"][0]["input_schema"] == {"type": "object", "properties": {}}
    assert body["tool_choice"] == {"type": "any"}


def test_broken_tool_arguments_do_not_crash():
    body = openai_to_anthropic(
        {
            "messages": [
                {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "id": "c",
                            "type": "function",
                            "function": {"name": "f", "arguments": "not json"},
                        }
                    ],
                }
            ]
        }
    )
    assert body["messages"][0]["content"][0]["input"] == {}


def test_stop_and_stream_pass_through():
    body = openai_to_anthropic(
        {"messages": [{"role": "user", "content": "x"}], "stop": "END", "stream": True}
    )
    assert body["stop_sequences"] == ["END"]
    assert body["stream"] is True


def test_image_url_becomes_image_block():
    body = openai_to_anthropic(
        {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "看图"},
                        {"type": "image_url", "image_url": {"url": "https://x/a.png"}},
                    ],
                }
            ]
        }
    )
    assert body["messages"][0]["content"][1] == {
        "type": "image",
        "source": {"type": "url", "url": "https://x/a.png"},
    }


def test_data_url_becomes_base64_image_block():
    body = openai_to_anthropic(
        {
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,QUJD"}}
                    ],
                }
            ]
        }
    )
    assert body["messages"][0]["content"][0]["source"] == {
        "type": "base64",
        "media_type": "image/jpeg",
        "data": "QUJD",
    }


def test_stream_options_never_leaks_to_anthropic():
    # Anthropic 不认 stream_options，塞进去直接 400
    body = openai_to_anthropic(
        {"messages": [{"role": "user", "content": "x"}], "stream": True,
         "stream_options": {"include_usage": True}}
    )
    assert "stream_options" not in body


# ---------- 响应转换 ----------


def test_cache_tokens_are_counted_into_prompt_tokens():
    data = anthropic_to_openai(
        {
            "id": "msg_1",
            "model": "claude-sonnet-4-5",
            "content": [{"type": "text", "text": "你好"}],
            "stop_reason": "end_turn",
            "usage": {
                "input_tokens": 100,
                "output_tokens": 20,
                "cache_creation_input_tokens": 50,
                "cache_read_input_tokens": 900,
            },
        }
    )
    usage = data["usage"]
    # 100 + 50 + 900：只拿 input_tokens 会少算 950
    assert usage["prompt_tokens"] == 1050
    assert usage["completion_tokens"] == 20
    assert usage["total_tokens"] == 1070
    assert usage["prompt_tokens_details"]["cached_tokens"] == 900


def test_tool_use_becomes_tool_calls():
    data = anthropic_to_openai(
        {
            "id": "msg_2",
            "model": "claude",
            "content": [
                {"type": "text", "text": "查一下"},
                {"type": "tool_use", "id": "tu_1", "name": "search", "input": {"q": "x"}},
            ],
            "stop_reason": "tool_use",
            "usage": {"input_tokens": 5, "output_tokens": 3},
        }
    )
    message = data["choices"][0]["message"]
    assert message["content"] == "查一下"
    assert message["tool_calls"][0] == {
        "id": "tu_1",
        "type": "function",
        "function": {"name": "search", "arguments": '{"q": "x"}'},
    }
    assert data["choices"][0]["finish_reason"] == "tool_calls"


def test_stop_reason_mapping():
    assert map_stop_reason("end_turn") == "stop"
    assert map_stop_reason("max_tokens") == "length"
    assert map_stop_reason("stop_sequence") == "stop"
    assert map_stop_reason("tool_use") == "tool_calls"
    assert map_stop_reason(None) is None


# ---------- 流式转换 ----------


def sse(event: str, data: dict) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")


def feed_all(converter: AnthropicStreamToOpenAIConverter, chunks: list[bytes]) -> list[dict]:
    events: list[dict] = []
    for chunk in chunks:
        for raw in converter.feed(chunk):
            body = raw.removeprefix("data: ").strip()
            if body == "[DONE]":
                events.append({"done": True})
            else:
                events.append(json.loads(body))
    return events


def test_stream_text_and_usage():
    converter = AnthropicStreamToOpenAIConverter("claude")
    events = feed_all(
        converter,
        [
            sse(
                "message_start",
                {
                    "type": "message_start",
                    "message": {
                        "id": "msg_9",
                        "model": "claude-sonnet-4-5",
                        "usage": {
                            "input_tokens": 10,
                            "output_tokens": 1,
                            "cache_read_input_tokens": 40,
                        },
                    },
                },
            ),
            sse(
                "content_block_delta",
                {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "你"}},
            ),
            sse(
                "content_block_delta",
                {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "好"}},
            ),
            sse(
                "message_delta",
                {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 7}},
            ),
            sse("message_stop", {"type": "message_stop"}),
        ],
    )

    assert events[0]["choices"][0]["delta"] == {"role": "assistant"}
    assert events[0]["id"] == "msg_9"
    assert [e["choices"][0]["delta"].get("content") for e in events[1:3]] == ["你", "好"]
    final = events[3]
    assert final["choices"][0]["finish_reason"] == "stop"
    assert final["usage"]["completion_tokens"] == 7
    assert events[-1] == {"done": True}

    assert converter.usage["prompt_tokens"] == 50  # 10 + 40
    assert converter.usage["completion_tokens"] == 7
    assert converter.usage["prompt_tokens_details"]["cached_tokens"] == 40
    assert converter.text == "你好"


def test_stream_tool_use_deltas():
    converter = AnthropicStreamToOpenAIConverter("claude")
    events = feed_all(
        converter,
        [
            sse("message_start", {"type": "message_start", "message": {"id": "m", "model": "c"}}),
            sse(
                "content_block_start",
                {
                    "type": "content_block_start",
                    "index": 0,
                    "content_block": {"type": "tool_use", "id": "tu", "name": "search"},
                },
            ),
            sse(
                "content_block_delta",
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "input_json_delta", "partial_json": '{"q":'},
                },
            ),
            sse(
                "content_block_delta",
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "input_json_delta", "partial_json": '"x"}'},
                },
            ),
            sse(
                "message_delta",
                {"type": "message_delta", "delta": {"stop_reason": "tool_use"}, "usage": {"output_tokens": 2}},
            ),
        ],
    )
    start = events[1]["choices"][0]["delta"]["tool_calls"][0]
    assert start["id"] == "tu"
    assert start["function"]["name"] == "search"
    parts = "".join(
        e["choices"][0]["delta"]["tool_calls"][0]["function"]["arguments"] for e in events[2:4]
    )
    assert parts == '{"q":"x"}'
    assert events[4]["choices"][0]["finish_reason"] == "tool_calls"


def test_stream_handles_utf8_split_across_chunks():
    converter = AnthropicStreamToOpenAIConverter("claude")
    payload = (
        'event: content_block_delta\ndata: {"type":"content_block_delta","index":0,'
        '"delta":{"type":"text_delta","text":"汉字"}}\n\n'
    ).encode("utf-8")
    # 把一个 3 字节汉字切在两个 chunk 中间
    cut = payload.index("汉".encode("utf-8")) + 1
    events = feed_all(converter, [payload[:cut], payload[cut:]])
    assert events[0]["choices"][0]["delta"]["content"] == "汉字"
    assert "�" not in converter.text


def test_stream_ignores_malformed_event_and_finishes_once():
    converter = AnthropicStreamToOpenAIConverter("claude")
    events = feed_all(converter, [b"event: ping\ndata: {not json}\n\n"])
    assert events == []
    assert converter.finish() == ["data: [DONE]\n\n"]
    assert converter.finish() == []


# ---------- 端点与鉴权 ----------


def test_endpoint_and_headers():
    assert anthropic_endpoint("https://api.anthropic.com") == "https://api.anthropic.com/v1/messages"
    assert anthropic_endpoint("https://api.anthropic.com/v1") == "https://api.anthropic.com/v1/messages"
    assert anthropic_endpoint("https://gw.example.com/api/v3") == "https://gw.example.com/api/v3/messages"
    assert anthropic_endpoint("") == "https://api.anthropic.com/v1/messages"

    headers = anthropic_headers("sk-ant-x")
    assert headers["x-api-key"] == "sk-ant-x"
    assert headers["anthropic-version"] == "2023-06-01"
    assert "Authorization" not in headers
