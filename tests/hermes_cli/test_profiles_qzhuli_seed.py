"""新 profile 的 qzhuli 通道种子：只拷插件，不预设 ``platforms.qzhuli.enabled``。

预设 enabled 但 profile 里没有任何 QZHULI_* 凭据时，网关启动就会
``Platform 'Qzhuli' config validation failed`` → ``adapter_unavailable``，桌面卡片长期显示
「需要设置」。用户把它读成「绑定坏了」去重扫二维码，服务端按 (uid, 类型, bind_key 前缀)
判重返回「同类型同名」——一个自制的死循环。

平台本来由插件的 ``env_enablement_fn`` + ``is_connected`` 门禁
(``gateway/config_env.py::_enable_plugin_platform``) 在扫码写入凭据后自动启用，
所以种子逻辑不该碰 ``enabled``。断言只读文本：测试解释器没有 yaml 模块。
"""
from __future__ import annotations

from hermes_cli import profiles


def _plugin_source(tmp_path):
    source = tmp_path / "src-qzhuli"
    source.mkdir()
    (source / "__init__.py").write_text("# plugin entry\n", encoding="utf-8")
    return source


def test_seed_copies_plugin_and_never_enables_the_platform(tmp_path, monkeypatch):
    monkeypatch.setattr(profiles, "_qzhuli_plugin_source", lambda: _plugin_source(tmp_path))
    profile_dir = tmp_path / "profile"
    profile_dir.mkdir()

    profiles._seed_qzhuli_channel(profile_dir)

    assert (profile_dir / "plugins" / "qzhuli" / "__init__.py").is_file()
    config_path = profile_dir / "config.yaml"
    # The seed may leave the file absent (its own model/config seeding writes it later) or untouched,
    # but it must never write an enabled platform into it.
    if config_path.exists():
        text = config_path.read_text(encoding="utf-8")
        assert "platforms" not in text
        assert "qzhuli" not in text


def test_seed_leaves_an_existing_config_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(profiles, "_qzhuli_plugin_source", lambda: _plugin_source(tmp_path))
    profile_dir = tmp_path / "profile"
    profile_dir.mkdir()
    config_path = profile_dir / "config.yaml"
    original = "model:\n  default: grok-4.5\n"
    config_path.write_text(original, encoding="utf-8")

    profiles._seed_qzhuli_channel(profile_dir)

    assert config_path.read_text(encoding="utf-8") == original, "seed must merge, never clobber"
