"""Remove MiniMax H3's value-tensor clone from its attention hot path."""

from __future__ import annotations

import ast
import functools
import importlib
import inspect
import logging
import textwrap
from types import FunctionType
from typing import Any


LOGGER = logging.getLogger(__name__)
_PATCH_MARKER = "_h3_vclone_patch_original_forward"

PATCHED = "patched"
ALREADY_PATCHED = "already-patched"
NOT_NEEDED = "not-needed"
UNSUPPORTED = "unsupported"


def _is_value_clone_assignment(statement: ast.stmt) -> bool:
    """Return whether a statement is exactly ``v = v.clone()``."""

    if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
        return False
    target = statement.targets[0]
    value = statement.value
    return (
        isinstance(target, ast.Name)
        and target.id == "v"
        and isinstance(value, ast.Call)
        and not value.args
        and not value.keywords
        and isinstance(value.func, ast.Attribute)
        and value.func.attr == "clone"
        and isinstance(value.func.value, ast.Name)
        and value.func.value.id == "v"
    )


def _compile_without_value_clone(original: FunctionType) -> FunctionType | None:
    """Recompile a method after deleting its one direct value-clone statement."""

    source = textwrap.dedent(inspect.getsource(original))
    tree = ast.parse(source, filename=original.__code__.co_filename)
    functions = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == original.__name__
    ]
    if len(functions) != 1:
        return None

    function = functions[0]
    matches = [
        index
        for index, statement in enumerate(function.body)
        if _is_value_clone_assignment(statement)
    ]
    if len(matches) != 1:
        return None

    del function.body[matches[0]]
    ast.increment_lineno(tree, original.__code__.co_firstlineno - 1)
    ast.fix_missing_locations(tree)

    namespace: dict[str, Any] = {}
    code = compile(tree, original.__code__.co_filename, "exec")
    exec(code, original.__globals__, namespace)
    patched = namespace[original.__name__]
    functools.update_wrapper(patched, original)
    return patched


def patch_attention_class(attention_class: type) -> str:
    """Patch one compatible Attention class and return the resulting status."""

    if hasattr(attention_class, _PATCH_MARKER):
        return ALREADY_PATCHED

    original = attention_class.forward
    try:
        source = inspect.getsource(original)
        patched = _compile_without_value_clone(original)
    except (IndentationError, OSError, SyntaxError, TypeError):
        return UNSUPPORTED

    if patched is None:
        return NOT_NEEDED if "v.clone" not in source else UNSUPPORTED

    setattr(attention_class, _PATCH_MARKER, original)
    attention_class.forward = patched
    return PATCHED


def install_patch() -> bool:
    """Install the guarded MiniMax H3 attention patch once."""

    try:
        minimax_model = importlib.import_module("comfy.ldm.minimax.model")
    except ImportError as error:
        LOGGER.warning("[H3 v.clone patch] MiniMax H3 module is unavailable: %s", error)
        return False

    status = patch_attention_class(minimax_model.Attention)
    if status == PATCHED:
        LOGGER.warning(
            "[H3 v.clone patch] enabled; the workaround may increase peak VRAM use"
        )
        return True
    if status == ALREADY_PATCHED:
        return True
    if status == NOT_NEEDED:
        LOGGER.info(
            "[H3 v.clone patch] not needed; this ComfyUI version has no value clone"
        )
        return True

    LOGGER.warning(
        "[H3 v.clone patch] not applied; MiniMax Attention.forward has an "
        "unexpected implementation"
    )
    return False


__all__ = ["install_patch", "patch_attention_class"]
