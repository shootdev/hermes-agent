"""安装级机器标识（machine id）。

用途：Q助理 扫码绑定时，bot 名会编成 ``<profile>_<machine_id>``。
每台机器的第一个 profile 都叫 ``default``（映射为 ``hermes``），只靠 profile 名
无法区分两台机器，Q助理 服务端按 ``(cid, bot name)`` 幂等去重，会把两台机器的
default 判成同一个 bot。加上机器标识后各机器互不冲突。

生成规则：首次调用生成 8 位十六进制，写入 ``$HERMES_HOME/machine_id``（0600），
跨 profile 共享、跨重启稳定。同一台机器上的所有 profile 用同一个标识。
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

MACHINE_ID_CHARS = 8


def machine_id_path() -> Path:
    """``$HERMES_HOME/machine_id``（HERMES_HOME 未设置时是 ~/.hermes）。"""
    from hermes_constants import get_hermes_home

    return get_hermes_home() / "machine_id"


def machine_id() -> str:
    """读取本机 machine id，不存在就创建。永远返回非空字符串。"""
    path = machine_id_path()
    try:
        value = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        value = ""
    except OSError:
        value = ""
    if value:
        return value
    return _create(path)


def _create(path: Path) -> str:
    value = secrets.token_hex(MACHINE_ID_CHARS // 2)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(value + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    try:
        os.replace(tmp, path)
    except OSError:
        # 并发写或只读目录：尽量用已有内容，实在没有就用本次生成的值（不落盘）
        try:
            tmp.unlink()
        except OSError:
            pass
        try:
            existing = path.read_text(encoding="utf-8").strip()
        except OSError:
            existing = ""
        return existing or value
    # 并发的另一个进程可能先写入；以落盘内容为准，保证全机一致
    try:
        settled = path.read_text(encoding="utf-8").strip()
    except OSError:
        settled = ""
    return settled or value