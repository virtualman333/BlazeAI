"""支付渠道抽象：默认 sandbox，生产可切到带 HMAC 签名的 webhook 渠道。

真实渠道（微信 / 支付宝 / Stripe）接入时只需实现 PaymentProvider 的
create_checkout / verify 两个方法，订单、积分入账、邀请返利逻辑不用改。
"""

import hashlib
import hmac
import json
from dataclasses import dataclass

from app.core.config import settings


@dataclass
class Checkout:
    provider: str
    order_no: str
    checkout_url: str
    qr_text: str | None = None


def sign_body(body: bytes, secret: str | None = None) -> str:
    key = (secret or settings.PAYMENT_WEBHOOK_SECRET).encode("utf-8")
    return hmac.new(key, body, hashlib.sha256).hexdigest()


class PaymentProvider:
    name = "base"

    def create_checkout(self, order) -> Checkout:
        raise NotImplementedError

    def verify(self, body: bytes, signature: str) -> bool:
        if not signature or not settings.PAYMENT_WEBHOOK_SECRET:
            return False
        return hmac.compare_digest(signature, sign_body(body))


class SandboxProvider(PaymentProvider):
    """本地演示：下单后直接跳到模拟支付接口，回调也走同一套签名校验。"""

    name = "sandbox"

    def create_checkout(self, order) -> Checkout:
        return Checkout(
            provider=self.name,
            order_no=order.order_no,
            checkout_url=f"/api/v1/billing/orders/{order.order_no}/pay",
            qr_text=f"blazeai://sandbox-pay/{order.order_no}",
        )


class WebhookProvider(PaymentProvider):
    """通用签名回调渠道：支付平台回调 POST /api/v1/billing/payments/callback。"""

    name = "webhook"

    def create_checkout(self, order) -> Checkout:
        return Checkout(
            provider=self.name,
            order_no=order.order_no,
            checkout_url=f"/api/v1/billing/orders/{order.order_no}/checkout-info",
        )


_PROVIDERS: dict[str, PaymentProvider] = {
    "sandbox": SandboxProvider(),
    "webhook": WebhookProvider(),
}


def get_provider() -> PaymentProvider:
    return _PROVIDERS.get(settings.PAYMENT_PROVIDER, SandboxProvider())


def parse_callback(body: bytes) -> dict:
    data = json.loads(body)
    return data if isinstance(data, dict) else {}
