"""余额续航预测 —— 纯算术，不碰数据库。

用户此前只能看到「余额还有多少」，看不到「还能用多久」，于是往往在扣费失败
那一刻才知道钱没了。这里把「最近一段时间的消耗速度」与「当前余额」合成一句
人话能读懂的结论。

单位是**积分**（1 积分 = 0.01 元）。观察窗口默认 7 天，且不超过账户产生第一条
消耗至今的跨度 —— 刚用两天的用户拿 7 天去摊，日均会被摊薄成三分之一，续航虚高。
"""

from datetime import date, timedelta
from decimal import Decimal
from math import ceil

DEFAULT_WINDOW = 7
CRITICAL_DAYS = 3
WATCH_DAYS = 7

LEVEL_TEXT = {
    "empty": "余额已用完",
    "idle": "暂无消耗记录",
    "critical": "余额告急",
    "watch": "留意消耗",
    "safe": "余额充足",
}


def _to_float(value) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def estimate_runway(daily_costs, balance, *, today=None, window_days=DEFAULT_WINDOW) -> dict:
    today = today or date.today()
    balance_f = _to_float(balance)

    rows = [(d, _to_float(c)) for d, c in (daily_costs or []) if d is not None]
    if not rows:
        # 零余额的新用户一条流水都没有，若报 idle，低余额预警恰好漏掉最该提醒的人
        return _result(balance_f, 0, 0, 0.0, None, "empty" if balance_f <= 0 else "idle")

    earliest = min(d for d, _ in rows)
    span = max(1, (today - earliest).days + 1)
    used_window = max(1, min(int(window_days), span))

    start = today - timedelta(days=used_window - 1)
    in_window = [(d, c) for d, c in rows if start <= d <= today]

    total = sum(c for _, c in in_window)
    active_days = len({d for d, c in in_window if c > 0})
    avg_daily = total / used_window if used_window else 0.0

    if balance_f <= 0:
        return _result(balance_f, used_window, active_days, avg_daily, None, "empty")
    if avg_daily <= 0:
        return _result(balance_f, used_window, active_days, avg_daily, None, "idle")

    runway = int(ceil(balance_f / avg_daily))
    if runway <= CRITICAL_DAYS:
        level = "critical"
    elif runway <= WATCH_DAYS:
        level = "watch"
    else:
        level = "safe"
    return _result(balance_f, used_window, active_days, avg_daily, runway, level, today)


def _result(balance, window_days, active_days, avg_daily, runway_days, level, today=None) -> dict:
    exhaust_date = None
    if runway_days is not None and today is not None:
        exhaust_date = (today + timedelta(days=runway_days)).isoformat()

    return {
        "balance": round(balance, 2),
        "window_days": window_days,
        "active_days": active_days,
        "avg_daily_cost": round(avg_daily, 2),
        "runway_days": runway_days,
        "exhaust_date": exhaust_date,
        "level": level,
        "level_text": LEVEL_TEXT[level],
        "advice": _advice(level, window_days, active_days, avg_daily, runway_days),
    }


def _advice(level, window_days, active_days, avg_daily, runway_days) -> str:
    if level == "empty":
        return "余额已用完，充值后才能继续调用。"
    if level == "idle":
        return "最近没有产生消耗，暂时算不出续航；有调用记录后再来看。"
    days = (
        f"最近 {window_days} 天里有 {active_days} 天在消耗"
        if window_days > 1
        else "今天刚开始消耗"
    )
    return f"按{days}的速度（日均 {avg_daily:.0f} 积分），余额大约还能用 {runway_days} 天。"
