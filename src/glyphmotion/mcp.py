"""Minimal stdio MCP server (JSON-RPC 2.0) exposing glyphmotion tools to AI clients."""
import json, sys
from . import __version__
from .layers import LAYERS
from .render import render_still, render_video
from .scene import Scene

TOOLS = [
    {"name": "list_layers", "description": "List available glyphmotion layer types and their parameters.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "validate_spec", "description": "Validate a glyphmotion JSON scene spec.",
     "inputSchema": {"type": "object", "required": ["spec"], "properties": {"spec": {"type": "object"}}}},
    {"name": "render_still", "description": "Render a single frame at time t to a PNG file.",
     "inputSchema": {"type": "object", "required": ["spec", "out"], "properties": {"spec": {"type": "object"}, "t": {"type": "number"}, "out": {"type": "string"}}}},
    {"name": "render_video", "description": "Render a glyphmotion spec to MP4, GIF, or WebP.",
     "inputSchema": {"type": "object", "required": ["spec", "out"], "properties": {"spec": {"type": "object"}, "out": {"type": "string"}}}},
]


def _call_tool(name, args):
    if name == "list_layers":
        return json.dumps({k: {"doc": v.DOC, "params": v.PARAMS} for k, v in LAYERS.items()}, indent=2)
    if name == "validate_spec":
        sc = Scene(args["spec"])
        return f"ok: {sc.w}x{sc.h} @{sc.fps}fps, {sc.duration}s, {len(sc.layers)} layers, palette={sc.pal.name}"
    if name == "render_still":
        sc = Scene(args["spec"])
        render_still(sc, float(args.get("t", 0.0)), args["out"])
        return f"rendered {args['out']}"
    if name == "render_video":
        sc = Scene(args["spec"])
        render_video(sc, args["out"], progress=False)
        return f"rendered {args['out']}"
    raise ValueError(f"unknown tool: {name}")


def handle_request(req):
    """Handle one JSON-RPC 2.0 MCP request dict -> response dict (or None for notifications)."""
    mid = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}
    if method == "notifications/initialized" or mid is None:
        return None
    try:
        if method == "initialize":
            res = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                   "serverInfo": {"name": "glyphmotion", "version": __version__}}
        elif method == "tools/list":
            res = {"tools": TOOLS}
        elif method == "tools/call":
            txt = _call_tool(params.get("name"), params.get("arguments") or {})
            res = {"content": [{"type": "text", "text": txt}]}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": res}
    except Exception as e:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32000, "message": str(e)}}


def serve_stdio():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_request(json.loads(line))
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
