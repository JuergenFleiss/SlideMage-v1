# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later
"""The tools an outside agent (the embedded Claude Code, a plugin's own MCP server) is offered: the one place
that assembles them, so the Claude Code session and Host.ai_tools() give the same box. No Qt."""
from __future__ import annotations

from dataclasses import replace
from io import BytesIO
from pathlib import Path

from .. import compiler
from . import focus_scope
from .agent_types import EDIT_AUTO
from .tools import CLAUDE_CODE_TOOLS, Tool, ToolBox, build_toolbox
from .workspace import Workspace


def _plugin_image(data: bytes) -> bytes:
    # ToolResult exposes PNG or JPEG to plugins. Cached preview pages use WebP.
    if not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
        return data
    from PIL import Image

    with Image.open(BytesIO(data)) as image, BytesIO() as output:
        image.save(output, format="PNG")
        return output.getvalue()


def _plugin_tool(tool: Tool) -> Tool:
    def run(ctx, args):
        result = tool.run(ctx, args)
        if isinstance(result, str):
            return result
        text, images = result
        return text, [_plugin_image(image) for image in images]

    return replace(tool, run=run)


_PLUGIN_TOOLS = [_plugin_tool(tool) for tool in CLAUDE_CODE_TOOLS]


def agent_toolbox(
    workspace: Workspace, scope: str, focus_path: Path | None, cancel: compiler.CancelToken | None = None,
    mode: str = EDIT_AUTO,
) -> ToolBox:
    """The Claude Code tool set on `workspace`, limited to `scope` ("slide": the focused slide, "deck"). `focus_path`
    is the file the editor shows; it counts as the focus only if it is a slide."""
    box = build_toolbox(workspace, lambda _event: None, cancel or compiler.CancelToken(), mode, tools=_PLUGIN_TOOLS)
    box.ctx.scope = scope
    box.ctx.focus_slide = focus_scope.slide_focus(box.ctx.root, focus_path)
    return box
