"""生产配置自检：演示密钥不允许带到线上。"""

import pytest

from app.core.config import settings
from app.core.startup_check import ensure_production_ready


def test_dev_mode_allows_defaults(monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", True)
    ensure_production_ready()


def test_production_rejects_demo_secret(monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "SECRET_KEY", "dev-only-change-me")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        ensure_production_ready()


def test_production_rejects_missing_webhook_secret(monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "SECRET_KEY", "a-real-secret")
    monkeypatch.setattr(settings, "PAYMENT_PROVIDER", "webhook")
    monkeypatch.setattr(settings, "PAYMENT_WEBHOOK_SECRET", "")
    with pytest.raises(RuntimeError, match="PAYMENT_WEBHOOK_SECRET"):
        ensure_production_ready()


def test_production_accepts_configured_settings(monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "SECRET_KEY", "a-real-secret")
    monkeypatch.setattr(settings, "PAYMENT_PROVIDER", "sandbox")
    ensure_production_ready()
