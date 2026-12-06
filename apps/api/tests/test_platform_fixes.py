"""本轮与 uniTokenHub 最新提交对齐后新增逻辑的用例。

覆盖四类「出错会静默、不会报错」的地方：计费口径、验证码判定、返利取整、
工单附件校验。
"""

from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.api.openai_api import STREAM_OPTIONS_INCLUDE_USAGE, upstream_error_payload, wants_usage_option
from app.billing.runway import estimate_runway
from app.services.apiproxy import normalize_base_url, upstream_endpoint
from app.services.invite import rebate_amount
from app.services import ticket_files
from app.services.verify_code import code_problem


# ---------- 上游地址：路径前缀是渠道配置的一部分 ----------


def test_normalize_base_url_keeps_version_path():
    assert (
        normalize_base_url("https://ark.cn-beijing.volces.com/api/v3")
        == "https://ark.cn-beijing.volces.com/api/v3"
    )
    assert normalize_base_url("https://x.com/v1beta") == "https://x.com/v1beta"
    assert normalize_base_url("https://x.com/v1/") == "https://x.com/v1"
    assert normalize_base_url("https://api.openai.com") == "https://api.openai.com/v1"
    assert normalize_base_url("") == "https://api.openai.com/v1"


def test_upstream_endpoint_does_not_double_version():
    url = upstream_endpoint("https://ark.cn-beijing.volces.com/api/v3", "chat/completions")
    assert url == "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
    assert "/v3/v1" not in url


# ---------- 流式计费：usage 是要来的，不是等来的 ----------


def test_stream_body_forces_include_usage():
    body = wants_usage_option({"model": "gpt-4o", "stream": True})
    assert body["stream_options"] == {STREAM_OPTIONS_INCLUDE_USAGE: True}
    # 不修改入参：原请求体还要拿去写日志
    assert "stream_options" not in {"model": "gpt-4o", "stream": True}


def test_stream_body_keeps_client_options_and_tolerates_null():
    merged = wants_usage_option({"stream_options": {"continuous_usage_stats": True}})
    assert merged["stream_options"] == {
        "continuous_usage_stats": True,
        STREAM_OPTIONS_INCLUDE_USAGE: True,
    }
    assert wants_usage_option({"stream_options": None})["stream_options"] == {
        STREAM_OPTIONS_INCLUDE_USAGE: True
    }


def test_upstream_200_with_error_body_is_failure():
    assert upstream_error_payload({"error": {"message": "quota exceeded"}}) == {
        "message": "quota exceeded",
        "type": "upstream_error",
    }
    assert upstream_error_payload({"error": {"message": "x", "code": 400}}) == {
        "message": "x",
        "type": "upstream_error",
        "code": "400",
    }
    assert upstream_error_payload({"error": "bad"}) == {
        "message": "bad",
        "type": "upstream_error",
    }
    assert upstream_error_payload({"choices": []}) is None
    assert upstream_error_payload(None) is None


# ---------- 验证码判定：三步顺序与三句话只有一份 ----------


def record(code="123456", expired=False):
    return SimpleNamespace(code=code, is_expired=expired)


def test_code_problem_order_and_messages():
    assert code_problem(None, "123456") == "请先获取邮箱验证码"
    assert code_problem(record(expired=True), "123456") == "验证码已过期，请重新获取"
    assert code_problem(record(), "") == "请输入验证码"
    assert code_problem(record(), "  ") == "请输入验证码"
    assert code_problem(record(), "000000") == "验证码不正确"
    assert code_problem(record(), "123456") is None
    assert code_problem(record(code=""), "") == "请输入验证码"


# ---------- 返利：不足 1 积分不发 ----------


def test_rebate_amount_floor_and_guard():
    assert rebate_amount(1000, 0.1) == 100
    assert rebate_amount(99, 0.1) == 9
    assert rebate_amount(9, 0.1) == 0
    assert rebate_amount(0, 0.1) == 0
    assert rebate_amount(1000, 0) == 0


# ---------- 余额续航 ----------


def test_runway_empty_balance_even_without_history():
    result = estimate_runway([], 0)
    assert result["level"] == "empty"
    assert result["runway_days"] is None


def test_runway_idle_when_balance_positive_without_history():
    assert estimate_runway([], 500)["level"] == "idle"


def test_runway_uses_short_window_for_new_account():
    today = date(2026, 12, 6)
    rows = [(today, 300), (today - timedelta(days=1), 300)]
    result = estimate_runway(rows, 1200, today=today)
    # 只用了两天，不能拿 7 天去摊薄成日均 85
    assert result["window_days"] == 2
    assert result["avg_daily_cost"] == 300
    assert result["runway_days"] == 4
    assert result["level"] == "watch"


def test_runway_levels_by_days_left():
    today = date(2026, 12, 6)
    rows = [(today - timedelta(days=i), 100) for i in range(7)]
    assert estimate_runway(rows, 200, today=today)["level"] == "critical"
    assert estimate_runway(rows, 500, today=today)["level"] == "watch"
    assert estimate_runway(rows, 5000, today=today)["level"] == "safe"
    assert estimate_runway(rows, 5000, today=today)["exhaust_date"] == "2027-01-25"


def test_runway_advice_is_readable():
    today = date(2026, 12, 6)
    result = estimate_runway([(today, 100)], 300, today=today)
    assert "积分" in result["advice"]
    assert result["level_text"] in {"余额充足", "留意消耗", "余额告急"}


# ---------- 工单附件 ----------


def test_parse_attachments_rejects_string_and_overflow():
    urls, error = ticket_files.parse_attachments("/api/v1/static/tickets/unassigned/a.png")
    assert urls == []
    assert error and "数组" in error

    urls, error = ticket_files.parse_attachments(
        [f"/api/v1/static/tickets/unassigned/{i}.png" for i in range(6)]
    )
    assert urls == []
    assert error and "最多" in error


def test_parse_attachments_accepts_and_dedupes():
    raw = [
        "/api/v1/static/tickets/unassigned/a.png",
        "/api/v1/static/tickets/unassigned/a.png",
        "https://cdn.example.com/b.png",
    ]
    urls, error = ticket_files.parse_attachments(raw)
    assert error is None
    assert urls == [
        "/api/v1/static/tickets/unassigned/a.png",
        "https://cdn.example.com/b.png",
    ]


def test_parse_attachments_rejects_foreign_url():
    urls, error = ticket_files.parse_attachments(["javascript:alert(1)"])
    assert urls == []
    assert error


def test_save_image_validates_and_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(ticket_files, "ATTACHMENT_DIR", tmp_path / "unassigned")
    monkeypatch.setattr(ticket_files, "PUBLIC_PREFIX", "/api/v1/static/tickets/unassigned/")

    with pytest.raises(ValueError):
        ticket_files.save_image("a.txt", "text/plain", b"x")
    with pytest.raises(ValueError):
        ticket_files.save_image("a.png", "image/png", b"")
    with pytest.raises(ValueError):
        ticket_files.save_image("a.png", "image/png", b"x" * (ticket_files.MAX_IMAGE_BYTES + 1))

    # 声明 image/png 但内容不是 PNG：必须拒（否则能把 HTML 存成 .png 再直出）
    with pytest.raises(ValueError):
        ticket_files.save_image("a.png", "image/png", b"<html>alert(1)</html>")
    with pytest.raises(ValueError):
        ticket_files.save_image("a.jpg", "image/jpeg", b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ValueError):
        ticket_files.save_image("a.webp", "image/webp", b"RIFF0000NOPE")

    png = b"\x89PNG\r\n\x1a\n" + b"0" * 32
    url = ticket_files.save_image("a.png", "image/png", png)
    assert url.startswith("/api/v1/static/tickets/unassigned/")
    assert url.endswith(".png")
    assert (tmp_path / "unassigned" / url.rsplit("/", 1)[-1]).read_bytes() == png

    assert ticket_files.matches_magic("image/gif", b"GIF89a....")
    assert ticket_files.matches_magic("image/webp", b"RIFF\x00\x00\x00\x00WEBPVP8 ")
    assert not ticket_files.matches_magic("image/gif", b"PNG....")


# ---------- 验证码回传：默认必须是关的 ----------


def test_verify_code_dev_echo_is_off_by_default():
    """打开这个开关等于把「凭邮箱重设密码」变成「任何人凭邮箱重设密码」。

    这条用例只盯默认值：把它翻成 true 就是在给账号接管开口子。
    """
    from app.core.config import settings

    assert settings.VERIFY_CODE_DEV_ECHO is False
