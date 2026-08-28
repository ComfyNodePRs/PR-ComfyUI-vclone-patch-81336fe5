"""ComfyUI MiniMax H3 value-clone runtime patch."""

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

# ComfyUI imports custom-node directories as packages. Keep repository-level
# inspection tools from importing ComfyUI when they load this file directly.
if __package__:
    from .patch import install_patch

    install_patch()

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
