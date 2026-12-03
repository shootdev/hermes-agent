"""Q助理 绑定用的 bot 名（纯函数，无 fastapi 依赖，便于单测）。

服务端约定：bind_key 形如 ``<bot_name>-<random>``，PHP/Go 两侧都取第一个 ``-``
之前的部分作为 bot 名，并按 ``(cid, bot_name)`` 幂等去重（重扫同一个 bot 复用同一
个会话）。所以：

* bot 名里**不能出现 ``-``**，否则会被截成前半段；
* 想区分两台机器的同名 profile（每台第一个 profile 都叫 ``default``），只能把
  机器标识编进 bot 名——这里用 ``_<machine_id>`` 后缀。
"""

from __future__ import annotations

import re

BOT_NAME_MAX = 32
_FALLBACK_NAME = "hermes"


def sanitize_bot_name(name: str | None) -> str:
    """把面板传入的 bot 名清洗成可编入 bind_key 前缀的形态。

    小写、空白与 ``-`` 折叠为 ``_``、截断 32 字符、空值回退 ``hermes``。
    保留中文/字母/数字/下划线——旧规则把非 ``[a-z0-9_]`` 全部替换为 ``_``，会把
    不同长度的中文名折叠成相同的下划线串，导致两个不同 bot 被误判为同名。
    """
    bot_name = (name or _FALLBACK_NAME).strip().lower()
    bot_name = re.sub(r"[\s-]+", "_", bot_name)[:BOT_NAME_MAX] or _FALLBACK_NAME
    return bot_name


def machine_suffix(machine: str | None) -> str:
    """``_<machine_id>``。machine 为空或清洗后为空时返回空串。"""
    raw = (machine or "").strip().lower()
    cleaned = re.sub(r"[^a-z0-9]", "", raw)
    return f"_{cleaned}" if cleaned else ""


def machine_suffixed_bot_name(name: str | None, machine: str | None = None) -> str:
    """``<profile 名>_<machine_id>``，超过 32 字符时截短 profile 部分。

    幂等：已经带本机后缀的名字原样返回（面板重复点击、重扫不会叠成两层后缀）。
    """
    if machine is None:
        from hermes_cli.machine_id import machine_id

        machine = machine_id()
    base = sanitize_bot_name(name)
    suffix = machine_suffix(machine)
    if not suffix or base.endswith(suffix):
        return base
    keep = BOT_NAME_MAX - len(suffix)
    base = base[:keep].rstrip("_") or _FALLBACK_NAME
    return f"{base}{suffix}"


def bot_name_from_bind_key(bind_key: str | None) -> str:
    """按服务端规则取 bind_key 里的 bot 名（第一个 ``-`` 之前），没有则回退默认名。"""
    key = (bind_key or "").strip()
    prefix, sep, _rest = key.partition("-")
    prefix = prefix.strip()
    return prefix if sep and prefix else _FALLBACK_NAME