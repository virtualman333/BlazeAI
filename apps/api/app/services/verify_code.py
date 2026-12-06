"""验证码判定：三步顺序与三句话的唯一来源。

`register` 与 `reset_password` 都要做同一组判定，写两遍必然漂移
（漏掉「记录不存在」那一句，用户会看到「验证码不正确」而不是「请先获取」）。
判定只依赖 `.is_expired` / `.code`，不 import 模型，纯函数可单测。

⚠ 空判定：只写 `record.code != code` 的话，`'' != ''` 为假 ——
「没提交码」会撞上「记录里恰好是空串」而通过。所以先拒空。
"""


def code_problem(record, code: str | None) -> str | None:
    """返回给用户看的第一句错误；None 表示通过。"""
    if record is None:
        return "请先获取邮箱验证码"
    if getattr(record, "is_expired", False):
        return "验证码已过期，请重新获取"
    if not code or not code.strip():
        return "请输入验证码"
    if record.code != code.strip():
        return "验证码不正确"
    return None
