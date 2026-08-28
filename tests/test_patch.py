from __future__ import annotations

import importlib.util
from pathlib import Path


PATCH_PATH = Path(__file__).parents[1] / "patch.py"
SPEC = importlib.util.spec_from_file_location("h3_vclone_patch", PATCH_PATH)
PATCH = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(PATCH)


class TrackedValue:
    def __init__(self):
        self.clone_calls = 0

    def clone(self):
        self.clone_calls += 1
        return self


class AttentionWithClone:
    def forward(self, v, transformer_options={}):
        marker = transformer_options.get("marker")
        v = v.clone()
        return v, marker


class AttentionWithoutClone:
    def forward(self, v):
        return v


def test_patch_removes_only_clone_and_is_idempotent():
    original = AttentionWithClone.forward
    try:
        assert PATCH.patch_attention_class(AttentionWithClone) == PATCH.PATCHED

        value = TrackedValue()
        result, marker = AttentionWithClone().forward(
            value, transformer_options={"marker": "preserved"}
        )
        assert result is value
        assert marker == "preserved"
        assert value.clone_calls == 0
        assert PATCH.patch_attention_class(AttentionWithClone) == PATCH.ALREADY_PATCHED
    finally:
        AttentionWithClone.forward = original
        if hasattr(AttentionWithClone, PATCH._PATCH_MARKER):
            delattr(AttentionWithClone, PATCH._PATCH_MARKER)


def test_patch_is_not_needed_when_upstream_clone_is_absent():
    original = AttentionWithoutClone.forward
    assert PATCH.patch_attention_class(AttentionWithoutClone) == PATCH.NOT_NEEDED
    assert AttentionWithoutClone.forward is original
