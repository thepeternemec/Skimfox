# -*- coding: utf-8 -*-
"""Contract tests for channel adapters."""

import inspect

from agent_reach.channels import get_all_channels
from agent_reach.runtime.dispatch import validate_action


def test_channel_registry_contract():
    channels = get_all_channels()
    assert channels, "channel registry must not be empty"
    names = [ch.name for ch in channels]
    assert len(names) == len(set(names)), "channel names must be unique"
    assert "xiaoyuzhou" in names

    for ch in channels:
        assert isinstance(ch.name, str) and ch.name
        assert isinstance(ch.description, str) and ch.description
        assert ch.level in {"default", "optional", "experimental"}
        assert ch.actions, f"{ch.name} exposes no actions"
        assert len({a.name for a in ch.actions}) == len(ch.actions), f"Duplicate actions in {ch.name}"
        for action in ch.actions:
            context = f"{ch.name}.{action.name}"
            params = {p.name: p.default for p in action.params}
            assert len(params) == len(action.params), f"Duplicate parameter in {context}"
            assert params.keys().isdisjoint({"channel", "action", "backend", "timeout"}), context
            if action.name == "read":
                assert [p.name for p in action.params if p.required] == ["target"], context
            labels = [label for label, _ in action.backends]
            assert labels and len(set(labels)) == len(labels), f"Missing or duplicate backend in {context}"
            for _label, method in action.backends:
                fn = getattr(ch, method, None)
                assert callable(fn), f"{ch.name}.{method}"
                # Verify the exact keyword call the dispatcher will make without running any backend.
                inspect.signature(fn).bind(timeout=1, **params)
            if action.live_test is not None:
                validate_action(ch, action.name, action.live_test)


def test_channel_can_handle_contract():
    url_samples = {
        "github": "https://github.com/thepeternemec/Coco",
        "eu": "https://data.europa.eu/data/datasets/velo-paris?locale=fr",
        "twitter": "https://x.com/user/status/1",
        "youtube": "https://youtube.com/watch?v=abc",
        "reddit": "https://reddit.com/r/python",
        "facebook": "https://www.facebook.com/zuck",
        "instagram": "https://www.instagram.com/openai/",
        "bilibili": "https://www.bilibili.com/video/BV1xx411",
        "xiaohongshu": "https://www.xiaohongshu.com/explore/123",
        "linkedin": "https://www.linkedin.com/in/test",
        "xueqiu": "https://xueqiu.com/S/SH600519",
        "web": "https://example.com",
        "boss": "https://www.zhipin.com/job_detail/123.html",
        "xiaoyuzhou": "https://www.xiaoyuzhoufm.com/episode/123",
    }
    for ch in get_all_channels():
        if ch.name in url_samples:
            assert ch.can_handle(url_samples[ch.name]) is True, ch.name
        if ch.name != "web":
            assert ch.can_handle("https://example.invalid/") is False, ch.name
