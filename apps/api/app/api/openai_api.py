"""OpenAI 兼容转发入口：/v1/chat/completions、/v1/models、/v1/images/generations。

鉴权用平台发放的密钥（自有密钥 sk- 开头；uniTokenHub 迁来的老密钥为 utk_ 开头，同样有效）；
转发前校验额度/限流/余额，转发后按 token 计费并落用量日志。
"""

import json
import re
import time
import uuid

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal, get_db
from app.core.redis import get_redis
from app.gateway.anthropic import (
    AnthropicStreamToOpenAIConverter,
    anthropic_endpoint,
    anthropic_headers,
    anthropic_to_openai,
    openai_to_anthropic,
)
from app.models.apikey import ApiKey
from app.models.catalog import ModelCatalog
from app.models.user import User
from app.services.apikey import allow_rate, key_rejection_reason, resolve_api_key
from app.services.apiproxy import (
    bump_key_counters,
    charge_api_credits,
    compute_cost,
    estimate_tokens,
    extract_usage,
    has_api_pricing,
    mark_upstream_failure,
    pick_upstream,
    upstream_endpoint,
    upstream_model_of,
    write_call_log,
)

router = APIRouter(tags=["openai"])

PROXY_TIMEOUT = 300.0
USAGE_RE = re.compile(
    r'"prompt_tokens"\s*:\s*(\d+).*?"completion_tokens"\s*:\s*(\d+)', re.S
)
CACHED_RE = re.compile(r'"cached_tokens"\s*:\s*(\d+)')

#: 让上游在流末尾补一个 usage chunk。OpenAI 协议里流式响应**默认不带 usage**，
#: 不主动索取就只能指望上游顺手给 —— 严格按规范实现的网关不给，于是
#: 「用户白用、用量全 0」，与真免费长得一模一样。索取是计费的前置条件，不是可选项。
STREAM_OPTIONS_INCLUDE_USAGE = "include_usage"


def wants_usage_option(body: dict) -> dict:
    """返回带了 `stream_options.include_usage = true` 的请求体副本。

    客户端自己传的其它 `stream_options` 键保留；传 `null` 或非 dict 当空表处理，
    不能把强制项吃掉。不修改入参（还要拿去写日志）。
    """
    options = body.get("stream_options")
    options = dict(options) if isinstance(options, dict) else {}
    options[STREAM_OPTIONS_INCLUDE_USAGE] = True
    merged = dict(body)
    merged["stream_options"] = options
    return merged


def _demo_reply(messages) -> str:
    """内置演示模型的确定性回复：让新环境无需外部上游也能跑通网关。"""
    last = ""
    for msg in reversed(messages or []):
        if isinstance(msg, dict) and msg.get("role") == "user":
            last = str(msg.get("content") or "")
            break
    return f"[BlazeAI 演示模型] 已收到：{last[:200] or '（空消息）'}"


def upstream_error_payload(data) -> dict | None:
    """上游 HTTP 200 但 body 里带 error —— 视为失败，不扣费。

    不少中转网关把上游的 4xx/5xx 包成 200 返回（`{"error": {...}}`）。
    只按状态码判定的话，这里会当成成功、按 0 token 记一笔，用户也拿到一段
    「调用成功」的假数据。
    """
    if not isinstance(data, dict):
        return None
    error = data.get("error")
    if not error:
        return None
    if isinstance(error, dict):
        payload = {"message": error.get("message") or "上游返回错误"}
        payload["type"] = error.get("type") or "upstream_error"
        if error.get("code"):
            payload["code"] = str(error["code"])
        return payload
    return {"message": str(error), "type": "upstream_error"}


def api_error(message: str, status_code: int, type_: str = "invalid_request_error", code: str = ""):
    return JSONResponse(
        status_code=status_code,
        content={"error": {"message": message, "type": type_, "param": None, "code": code}},
    )


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


async def authenticate(
    request: Request,
    db: AsyncSession,
    endpoint: str,
    model: str = "",
    redis_client=None,
) -> tuple[ApiKey, User, str] | JSONResponse:
    """校验密钥；返回 (key, user, upstream_ip)，失败时直接返回错误响应。"""
    auth = request.headers.get("authorization") or request.headers.get("Authorization") or ""
    raw = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
    if not raw:
        return api_error("缺少 API Key，请在 Authorization 头中携带 Bearer 密钥", 401, "authentication_error", "invalid_api_key")

    # 明显不是密钥的输入直接拒绝，省掉一次数据库查询。
    # ⚠ 不能按前缀（如 sk-）过滤：uniTokenHub 迁过来的老密钥是 utk_ 开头，
    # 按前缀拒掉等于「老密钥继续可用」这句承诺是假的。
    if len(raw) < 16 or len(raw) > 256:
        return api_error("API key 无效", 401, "authentication_error", "invalid_api_key")

    resolved = await resolve_api_key(db, raw)
    if resolved is None:
        return api_error("API key 无效", 401, "authentication_error", "invalid_api_key")
    key, user = resolved

    reason = key_rejection_reason(key, user, client_ip(request))
    if reason:
        code = "quota_exceeded" if "额度" in reason else "invalid_api_key"
        return api_error(reason, 429 if code == "quota_exceeded" else 401, "authentication_error", code)

    allowed, count = await allow_rate(key, redis_client)
    if not allowed:
        return api_error(
            f"触发限流：每分钟最多 {key.rate_limit} 次请求（当前 {count} 次）",
            429,
            "rate_limit_error",
            "rate_limit_exceeded",
        )

    if user.credits <= 0:
        return api_error("余额不足，请先充值", 402, "billing_error", "insufficient_balance")

    return key, user, client_ip(request) or ""


async def load_catalog(db: AsyncSession, model_key: str) -> ModelCatalog | None:
    return (
        await db.execute(
            select(ModelCatalog).where(
                ModelCatalog.model_key == model_key, ModelCatalog.published.is_(True)
            )
        )
    ).scalar_one_or_none()


@router.get("/v1/models")
async def list_models(request: Request, db: AsyncSession = Depends(get_db)):
    auth = await authenticate(request, db, "/v1/models", redis_client=get_redis())
    if isinstance(auth, JSONResponse):
        return auth

    rows = (
        await db.execute(
            select(ModelCatalog)
            .where(ModelCatalog.published.is_(True))
            .order_by(ModelCatalog.sort_order, ModelCatalog.id)
        )
    ).scalars().all()

    data = [
        {
            "id": item.model_key,
            "object": "model",
            "created": int(item.created_at.timestamp()),
            "owned_by": item.upstream_name or "unitokenhub",
            "kind": item.kind,
        }
        for item in rows
        if item.kind == "text" and has_api_pricing(item)
    ]
    return {"object": "list", "data": data}


@router.get("/v1/models/{model_id:path}")
async def retrieve_model(model_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    auth = await authenticate(request, db, "/v1/models", model=model_id, redis_client=get_redis())
    if isinstance(auth, JSONResponse):
        return auth
    item = await load_catalog(db, model_id)
    if item is None:
        return api_error(f"模型 {model_id} 不存在或未上架", 404, "invalid_request_error", "model_not_found")
    return {
        "id": item.model_key,
        "object": "model",
        "created": int(item.created_at.timestamp()),
        "owned_by": item.upstream_name or "unitokenhub",
    }


async def _resolve_target(db: AsyncSession, model_key: str, required_kind: str):
    """返回 (catalog, upstream) 或错误响应。"""
    catalog = await load_catalog(db, model_key)
    if catalog is None or catalog.kind != required_kind:
        return api_error(
            f"模型 {model_key} 不存在、未上架或类型不匹配",
            404,
            "invalid_request_error",
            "model_not_found",
        )
    if required_kind == "text" and not has_api_pricing(catalog):
        return api_error(
            f"模型 {model_key} 未配置 API 计价，请联系管理员",
            402,
            "billing_error",
            "model_not_priced",
        )
    upstream = await pick_upstream(db, catalog, get_redis())
    if upstream is None:
        # stub 类型的目录项由内置演示模型承接，不需要外部上游
        if catalog.provider_type == "stub":
            return catalog, None
        return api_error(
            f"模型 {model_key} 暂无可用上游", 503, "server_error", "no_upstream"
        )
    return catalog, upstream


async def _finalize(
    *,
    user_id: int,
    api_key_id: int | None,
    endpoint: str,
    model: str,
    upstream: str,
    status_code: int,
    started: float,
    stream: bool,
    input_tokens: int,
    output_tokens: int,
    cached_tokens: int,
    cost: int,
    upstream_cost: int,
    ip: str,
    error: str | None,
) -> None:
    """独立事务写日志与扣费：流式响应结束时请求级 session 可能已关闭。"""
    async with AsyncSessionLocal() as db:
        try:
            billed = await charge_api_credits(
                db,
                user_id,
                cost,
                f"api:{int(time.time() * 1000)}",
                f"API 调用 {model}（输入 {input_tokens} / 输出 {output_tokens} tokens）",
            )
            await write_call_log(
                db,
                user_id=user_id,
                api_key_id=api_key_id,
                endpoint=endpoint,
                model=model,
                upstream=upstream,
                status_code=status_code,
                latency_ms=int((time.perf_counter() - started) * 1000),
                stream=stream,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                cached_tokens=cached_tokens,
                cost_credits=cost if billed else 0,
                upstream_cost_credits=upstream_cost,
                ip=ip or None,
                error=error,
            )
            await bump_key_counters(db, api_key_id, input_tokens + output_tokens)
            await db.commit()
        except Exception:
            await db.rollback()


def _upstream_headers(upstream, stream: bool = False) -> dict[str, str]:
    """按上游协议生成鉴权头。

    Anthropic 用 `x-api-key` + `anthropic-version`，把 Bearer 头发给它只会被 401。
    """
    if getattr(upstream, "provider_type", "") == "anthropic":
        headers = anthropic_headers(upstream.api_key_encrypted or "")
    else:
        headers = {
            "Authorization": f"Bearer {upstream.api_key_encrypted or ''}",
            "Content-Type": "application/json",
        }
    if stream:
        headers["Accept"] = "text/event-stream"
    return headers


@router.post("/v1/chat/completions")
async def chat_completions(request: Request, db: AsyncSession = Depends(get_db)):
    started = time.perf_counter()
    try:
        payload = await request.json()
    except Exception:
        return api_error("请求体必须是合法 JSON", 400)
    if not isinstance(payload, dict):
        return api_error("请求体必须是 JSON 对象", 400)

    model_key = str(payload.get("model") or "").strip()
    if not model_key:
        return api_error("缺少必填参数: model", 400, code="missing_required_parameter")

    auth = await authenticate(request, db, "/v1/chat/completions", model_key, get_redis())
    if isinstance(auth, JSONResponse):
        return auth
    key, user, ip = auth

    target = await _resolve_target(db, model_key, "text")
    if isinstance(target, JSONResponse):
        return target
    catalog, upstream = target

    if upstream is None:
        # ---- 内置演示模型：OpenAI 兼容协议，零外部依赖 ----
        messages = payload.get("messages") or []
        reply = _demo_reply(messages)
        in_tokens = estimate_tokens(messages)
        out_tokens = estimate_tokens(reply)
        cost, upstream_cost = compute_cost(catalog, in_tokens, out_tokens, 0)
        completion_id = f"chatcmpl-demo-{uuid.uuid4().hex[:12]}"
        created = int(time.time())

        if payload.get("stream"):
            def demo_stream():
                step = max(1, len(reply) // 12)
                for i in range(0, len(reply), step):
                    chunk = {
                        "id": completion_id,
                        "object": "chat.completion.chunk",
                        "created": created,
                        "model": model_key,
                        "choices": [{"index": 0, "delta": {"content": reply[i:i + step]}, "finish_reason": None}],
                    }
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                final = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": created,
                    "model": model_key,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                    "usage": {
                        "prompt_tokens": in_tokens,
                        "completion_tokens": out_tokens,
                        "total_tokens": in_tokens + out_tokens,
                    },
                }
                yield f"data: {json.dumps(final, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"

            async def event_stream():
                for part in demo_stream():
                    yield part
                await _finalize(
                    user_id=user.id, api_key_id=key.id, endpoint="/v1/chat/completions",
                    model=model_key, upstream="stub", status_code=200,
                    started=started, stream=True, input_tokens=in_tokens,
                    output_tokens=out_tokens, cached_tokens=0, cost=cost,
                    upstream_cost=upstream_cost, ip=ip, error=None,
                )

            return StreamingResponse(
                event_stream(), media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        await _finalize(
            user_id=user.id, api_key_id=key.id, endpoint="/v1/chat/completions",
            model=model_key, upstream="stub", status_code=200,
            started=started, stream=False, input_tokens=in_tokens,
            output_tokens=out_tokens, cached_tokens=0, cost=cost,
            upstream_cost=upstream_cost, ip=ip, error=None,
        )
        return JSONResponse(
            status_code=200,
            content={
                "id": completion_id,
                "object": "chat.completion",
                "created": created,
                "model": model_key,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": reply}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": in_tokens,
                    "completion_tokens": out_tokens,
                    "total_tokens": in_tokens + out_tokens,
                },
            },
        )

    streaming = bool(payload.get("stream"))
    is_anthropic = getattr(upstream, "provider_type", "") == "anthropic"
    upstream_model = catalog.upstream_model or None

    if is_anthropic:
        # Anthropic 的流自带 usage，不认 stream_options —— 塞进去直接 400
        body = openai_to_anthropic(payload, upstream_model)
        url = anthropic_endpoint(upstream.base_url or "")
    else:
        body = dict(payload)
        if catalog.upstream_model:
            body["model"] = catalog.upstream_model
        if streaming:
            # 只对流式索取 usage：非流式本来就会返回 usage，多传参数反而可能被上游判非法。
            body = wants_usage_option(body)
        url = upstream_endpoint(upstream.base_url or "", "chat/completions")
    input_tokens = estimate_tokens(payload.get("messages") or payload.get("prompt"))
    output_text: list[str] = []

    if not streaming:
        try:
            async with httpx.AsyncClient(timeout=PROXY_TIMEOUT) as client:
                response = await client.post(
                    url, headers=_upstream_headers(upstream), json=body
                )
        except httpx.HTTPError as exc:
            await _finalize(
                user_id=user.id, api_key_id=key.id, endpoint="/v1/chat/completions",
                model=model_key, upstream=upstream.name, status_code=502,
                started=started, stream=False, input_tokens=input_tokens,
                output_tokens=0, cached_tokens=0, cost=0, upstream_cost=0, ip=ip,
                error=f"上游连接失败: {exc}",
            )
            await mark_upstream_failure(upstream, get_redis())
            return api_error(f"上游连接失败: {exc}", 502, "server_error", "upstream_error")

        try:
            data = response.json()
        except Exception:
            data = {"error": {"message": response.text[:200] or "upstream error"}}

        # 200 但 body 含 error：按失败处理（不扣费、记日志），状态码返回 502
        body_error = upstream_error_payload(data) if response.status_code < 400 else None
        if body_error is not None:
            await _finalize(
                user_id=user.id, api_key_id=key.id, endpoint="/v1/chat/completions",
                model=model_key, upstream=upstream.name, status_code=502,
                started=started, stream=False, input_tokens=input_tokens, output_tokens=0,
                cached_tokens=0, cost=0, upstream_cost=0, ip=ip,
                error=json.dumps(body_error, ensure_ascii=False)[:1000],
            )
            return JSONResponse(
                status_code=502,
                content={
                    "error": {
                        "message": body_error.get("message") or "上游返回错误",
                        "type": "upstream_error",
                        "code": str(body_error.get("code") or "upstream_error"),
                    }
                },
            )

        if response.status_code >= 400:
            await _finalize(
                user_id=user.id, api_key_id=key.id, endpoint="/v1/chat/completions",
                model=model_key, upstream=upstream.name, status_code=response.status_code,
                started=started, stream=False, input_tokens=input_tokens, output_tokens=0,
                cached_tokens=0, cost=0, upstream_cost=0, ip=ip,
                error=json.dumps(data, ensure_ascii=False)[:1000],
            )
            if response.status_code >= 500:
                await mark_upstream_failure(upstream, get_redis())
            if is_anthropic:
                # 客户端只认 OpenAI 错误结构，不能把 Anthropic 的 {"error": {"type": ...}} 原样丢出去
                message = (
                    (data.get("error") or {}).get("message")
                    if isinstance(data, dict)
                    else None
                ) or "上游返回错误"
                return api_error(
                    message,
                    response.status_code,
                    "invalid_request_error" if response.status_code < 500 else "server_error",
                    f"http_{response.status_code}",
                )
            return JSONResponse(status_code=response.status_code, content=data)

        if is_anthropic and isinstance(data, dict):
            data = anthropic_to_openai(data)

        in_tokens, out_tokens, cached = extract_usage(data)
        if not in_tokens and not out_tokens:
            in_tokens = input_tokens
            content = ""
            choices = data.get("choices") or []
            if choices:
                content = ((choices[0].get("message") or {}).get("content")) or ""
            out_tokens = estimate_tokens(content)
        cost, upstream_cost = compute_cost(catalog, in_tokens, out_tokens, cached)

        async def finish() -> None:
            await write_call_log(
                db,
                user_id=user.id,
                api_key_id=key.id,
                endpoint="/v1/chat/completions",
                model=model_key,
                upstream=upstream.name,
                status_code=response.status_code,
                latency_ms=int((time.perf_counter() - started) * 1000),
                stream=False,
                input_tokens=in_tokens,
                output_tokens=out_tokens,
                cached_tokens=cached,
                cost_credits=cost,
                upstream_cost_credits=upstream_cost,
                ip=ip or None,
            )
            await charge_api_credits(
                db, user.id, cost, f"api:{key.id}:{int(time.time() * 1000)}",
                f"API 调用 {model_key}（输入 {in_tokens} / 输出 {out_tokens} tokens）",
            )
            await bump_key_counters(db, key.id, in_tokens + out_tokens)

        await finish()
        return JSONResponse(status_code=response.status_code, content=data)

    # ---- 流式：逐块透传，结束后补记账 ----
    sse_buffer: list[str] = []
    converter = (
        AnthropicStreamToOpenAIConverter(upstream_model or model_key)
        if is_anthropic
        else None
    )

    async def event_stream():
        status_code = 0
        error_text: str | None = None
        client = httpx.AsyncClient(timeout=PROXY_TIMEOUT)
        try:
            async with client.stream(
                "POST", url, headers=_upstream_headers(upstream, stream=True), json=body
            ) as response:
                status_code = response.status_code
                if status_code >= 400:
                    raw = (await response.aread()).decode("utf-8", "replace")
                    error_text = raw[:1000]
                    yield (
                        "data: "
                        + json.dumps(
                            {
                                "error": {
                                    "message": raw[:500] or "upstream error",
                                    "type": "upstream_error",
                                    "code": f"http_{status_code}",
                                }
                            },
                            ensure_ascii=False,
                        )
                        + "\n\n"
                    ).encode("utf-8")
                else:
                    async for chunk in response.aiter_bytes():
                        if not chunk:
                            continue
                        if converter is not None:
                            for event in converter.feed(chunk):
                                yield event.encode("utf-8")
                            continue
                        yield chunk
                        # 只保留尾部，避免长对话把内存撑爆
                        sse_buffer.append(chunk.decode("utf-8", "ignore"))
                        if sum(len(s) for s in sse_buffer) > 65536:
                            sse_buffer[:] = ["".join(sse_buffer)[-32768:]]
                    if converter is not None:
                        for event in converter.finish():
                            yield event.encode("utf-8")
        except httpx.HTTPError as exc:
            error_text = f"上游连接中断: {exc}"
            yield (
                "data: "
                + json.dumps({"error": {"message": error_text, "type": "server_error"}})
                + "\n\n"
            ).encode("utf-8")
        finally:
            await client.aclose()

        text = "".join(sse_buffer)
        in_tokens, out_tokens, cached = 0, 0, 0
        if converter is not None:
            # Anthropic 的用量来自事件（message_start / message_delta），缓存 token 单列
            usage = converter.usage
            in_tokens = int(usage.get("prompt_tokens") or 0)
            out_tokens = int(usage.get("completion_tokens") or 0)
            cached = int((usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
            if not out_tokens:
                out_tokens = estimate_tokens(converter.text)
        else:
            match = USAGE_RE.search(text)
            if match:
                in_tokens, out_tokens = int(match.group(1)), int(match.group(2))
            cached_match = CACHED_RE.search(text)
            if cached_match:
                cached = int(cached_match.group(1))
            if not out_tokens:
                out_tokens = estimate_tokens(text)
        if not in_tokens:
            in_tokens = input_tokens

        cost, upstream_cost = compute_cost(catalog, in_tokens, out_tokens, cached)
        await _finalize(
            user_id=user.id,
            api_key_id=key.id,
            endpoint="/v1/chat/completions",
            model=model_key,
            upstream=upstream.name,
            status_code=status_code or 200,
            started=started,
            stream=True,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            cached_tokens=cached,
            cost=cost if status_code and status_code < 400 else 0,
            upstream_cost=upstream_cost if status_code and status_code < 400 else 0,
            ip=ip,
            error=error_text,
        )
        if status_code >= 500:
            await mark_upstream_failure(upstream, get_redis())

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/v1/images/generations")
async def images_generations(request: Request, db: AsyncSession = Depends(get_db)):
    started = time.perf_counter()
    try:
        payload = await request.json()
    except Exception:
        return api_error("请求体必须是合法 JSON", 400)
    model_key = str(payload.get("model") or "gpt-image-1").strip()

    auth = await authenticate(request, db, "/v1/images/generations", model_key, get_redis())
    if isinstance(auth, JSONResponse):
        return auth
    key, user, ip = auth

    target = await _resolve_target(db, model_key, "image")
    if isinstance(target, JSONResponse):
        return target
    catalog, upstream = target

    count = max(1, min(5, int(payload.get("n") or 1)))
    unit = max(1, catalog.credits_per_call or 1)
    cost = unit * count

    # 先算钱再出图：`charge_api_credits` 只会扣到余额为止，余额不够时
    # 图已经生成、钱只扣了一部分 —— 那不叫扣费，叫白送。所以余额校验必须前置。
    if user.credits < cost:
        await _finalize(
            user_id=user.id, api_key_id=key.id, endpoint="/v1/images/generations",
            model=model_key, upstream=upstream.name, status_code=402, started=started,
            stream=False, input_tokens=0, output_tokens=0, cached_tokens=0, cost=0,
            upstream_cost=0, ip=ip,
            error=f"余额不足：需要 {cost} 积分，当前 {user.credits}",
        )
        return api_error(
            f"余额不足：本次需要 {cost} 积分，当前余额 {user.credits}",
            402,
            "billing_error",
            "insufficient_balance",
        )

    body = dict(payload)
    if catalog.upstream_model:
        body["model"] = catalog.upstream_model

    url = upstream_endpoint(upstream.base_url or "", "images/generations")
    try:
        async with httpx.AsyncClient(timeout=PROXY_TIMEOUT) as client:
            response = await client.post(url, headers=_upstream_headers(upstream), json=body)
        data = response.json()
    except Exception as exc:
        await _finalize(
            user_id=user.id, api_key_id=key.id, endpoint="/v1/images/generations",
            model=model_key, upstream=upstream.name, status_code=502, started=started,
            stream=False, input_tokens=0, output_tokens=0, cached_tokens=0, cost=0,
            upstream_cost=0, ip=ip, error=f"上游调用失败: {exc}",
        )
        await mark_upstream_failure(upstream, get_redis())
        return api_error(f"上游调用失败: {exc}", 502, "server_error", "upstream_error")

    body_error = upstream_error_payload(data) if response.status_code < 400 else None
    if body_error is not None:
        await _finalize(
            user_id=user.id, api_key_id=key.id, endpoint="/v1/images/generations",
            model=model_key, upstream=upstream.name, status_code=502, started=started,
            stream=False, input_tokens=0, output_tokens=0, cached_tokens=0, cost=0,
            upstream_cost=0, ip=ip,
            error=json.dumps(body_error, ensure_ascii=False)[:1000],
        )
        return JSONResponse(
            status_code=502,
            content={
                "error": {
                    "message": body_error.get("message") or "上游返回错误",
                    "type": "upstream_error",
                    "code": str(body_error.get("code") or "upstream_error"),
                }
            },
        )

    if response.status_code >= 400:
        await _finalize(
            user_id=user.id, api_key_id=key.id, endpoint="/v1/images/generations",
            model=model_key, upstream=upstream.name, status_code=response.status_code,
            started=started, stream=False, input_tokens=0, output_tokens=0, cached_tokens=0,
            cost=0, upstream_cost=0, ip=ip,
            error=json.dumps(data, ensure_ascii=False)[:1000],
        )
        return JSONResponse(status_code=response.status_code, content=data)

    await _finalize(
        user_id=user.id, api_key_id=key.id, endpoint="/v1/images/generations",
        model=model_key, upstream=upstream.name, status_code=response.status_code,
        started=started, stream=False, input_tokens=0, output_tokens=0, cached_tokens=0,
        cost=cost, upstream_cost=0, ip=ip, error=None,
    )
    return JSONResponse(status_code=response.status_code, content=data)
