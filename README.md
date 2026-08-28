# ComfyUI MiniMax H3 `v.clone()` patch

Temporary runtime workaround for
[Comfy-Org/ComfyUI#15665](https://github.com/Comfy-Org/ComfyUI/issues/15665).
It removes the `v = v.clone()` statement added to MiniMax H3 attention by
[Comfy-Org/ComfyUI#15486](https://github.com/Comfy-Org/ComfyUI/pull/15486).

The patch operates in memory when ComfyUI loads its custom nodes. It does not
edit `comfy/ldm/minimax/model.py`. It matches exactly one direct
`v = v.clone()` assignment in `Attention.forward`; if ComfyUI changes that
method unexpectedly, the patch refuses to install. It also becomes a no-op
when upstream removes the clone.

## Install

Place or clone this directory under `ComfyUI/custom_nodes`, then restart
ComfyUI:

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/ethanfel/ComfyUI-vclone-patch.git
```

On a successful load, the server log contains:

```text
[H3 v.clone patch] enabled; the workaround may increase peak VRAM use
```

No workflow node is added. The patch applies automatically to MiniMax H3.

## Tradeoff

Removing the clone restores the pre-#15486 attention behavior and has been
reported to recover full-resolution H3 performance. The clone was introduced
to reduce peak-memory pressure later in attention, so removing it may restore
an out-of-memory failure on workloads that depended on that fix. Use this as a
temporary workaround for the confirmed performance regression and remove it
after ComfyUI ships an upstream resolution.

## Test

```bash
pytest -q
```

To uninstall, remove this directory from `ComfyUI/custom_nodes` and restart
ComfyUI.
