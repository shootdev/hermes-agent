"""Q助理 绑定 bot 名与 machine id 的单元测试（纯函数，不依赖 fastapi）。"""

from __future__ import annotations

import re

import pytest

from hermes_cli import machine_id as machine_id_mod
from hermes_cli.qzhuli_binding import (
    BOT_NAME_MAX,
    bot_name_from_bind_key,
    machine_suffix,
    machine_suffixed_bot_name,
    sanitize_bot_name,
)


def test_sanitize_lowercases_and_flattens_separators():
    assert sanitize_bot_name(" Mac Mini ") == "mac_mini"
    assert sanitize_bot_name("my-bot") == "my_bot"
    assert sanitize_bot_name(None) == "hermes"
    assert sanitize_bot_name("") == "hermes"


def test_sanitize_keeps_chinese_and_truncates():
    assert sanitize_bot_name("研发") == "研发"
    long_name = "x" * (BOT_NAME_MAX + 10)
    assert len(sanitize_bot_name(long_name)) == BOT_NAME_MAX


def test_machine_suffix_is_safe_for_bind_key():
    # 服务端按第一个 '-' 切 bot 名，后缀里绝不能出现 '-'
    assert machine_suffix("ab12cd34") == "_ab12cd34"
    assert "-" not in machine_suffix("AB-12-cd34")
    assert machine_suffix("") == ""
    assert machine_suffix(None) == ""


def test_machine_suffixed_bot_name_appends_machine_id():
    assert machine_suffixed_bot_name("hermes", "ab12cd34") == "hermes_ab12cd34"
    assert machine_suffixed_bot_name("ops", "AB12CD34") == "ops_ab12cd34"
    # 两个不同机器上的同名 profile 必须得到不同的 bot 名
    assert machine_suffixed_bot_name("hermes", "aaaaaaaa") != machine_suffixed_bot_name("hermes", "bbbbbbbb")


def test_machine_suffixed_bot_name_is_idempotent():
    once = machine_suffixed_bot_name("hermes", "ab12cd34")
    assert machine_suffixed_bot_name(once, "ab12cd34") == once


def test_machine_suffixed_bot_name_fits_server_limit():
    name = machine_suffixed_bot_name("p" * 40, "ab12cd34")
    assert len(name) <= BOT_NAME_MAX
    assert name.endswith("_ab12cd34")


def test_bot_name_from_bind_key_matches_server_rule():
    assert bot_name_from_bind_key("hermes_ab12cd34-9f8e7d6c") == "hermes_ab12cd34"
    assert bot_name_from_bind_key("hermes") == "hermes"
    assert bot_name_from_bind_key("") == "hermes"
    assert bot_name_from_bind_key(None) == "hermes"


def test_machine_id_is_stable_and_shared_across_profiles(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "home"))
    first = machine_id_mod.machine_id()
    assert re.fullmatch(r"[0-9a-f]{8}", first), first
    # 同一 home 下重复调用不变（跨 profile、跨重启都用这一个）
    assert machine_id_mod.machine_id() == first
    assert machine_id_mod.machine_id_path().read_text(encoding="utf-8").strip() == first


def test_machine_id_persists_existing_value(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / "machine_id").write_text("deadbeef\n", encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    assert machine_id_mod.machine_id() == "deadbeef"