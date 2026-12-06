"""邮件发码：SMTP 是唯一通道，没配就明确报错，不假装发出去了。

为什么不用「静默失败」
--------------------
忘记密码这条链上，用户唯一的反馈是「我收到没收到」。如果没配 SMTP 却仍然
返回 200，用户会一直等一封永远不会来的邮件，客服也查不出所以然。
所以未配置直接抛 `EmailNotConfigured`，接口回 503 并说明原因；
本地自测可打开 `VERIFY_CODE_DEV_ECHO` 把验证码放进响应；默认关闭，生产不会出现。
"""

import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings

PURPOSE_LABEL = {
    "reset_password": "重设密码",
}


class EmailNotConfigured(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_FROM)


def render_code_email(code: str, purpose: str) -> tuple[str, str]:
    label = PURPOSE_LABEL.get(purpose, purpose)
    subject = f"【{settings.PROJECT_NAME}】{label}验证码"
    minutes = settings.VERIFY_CODE_TTL_MINUTES
    body = (
        f"你正在{label}，验证码为：{code}\n\n"
        f"有效期 {minutes} 分钟。如果不是你本人操作，请忽略这封邮件。"
    )
    return subject, body


def send_code_email(to: str, code: str, purpose: str) -> None:
    if not is_configured():
        raise EmailNotConfigured(
            "邮件服务未配置（SMTP_HOST / SMTP_FROM），暂时无法发送验证码"
        )

    subject, body = render_code_email(code, purpose)
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM
    message["To"] = to
    message.set_content(body)

    if settings.SMTP_SSL:
        with smtplib.SMTP_SSL(
            settings.SMTP_HOST, settings.SMTP_PORT, context=ssl.create_default_context()
        ) as smtp:
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(message)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(message)
