#!/usr/bin/env python3
"""GPT Thinking Block MCP.

A dependency-free Streamable HTTP MCP server with an optional MCP Apps UI.
It also exposes a small REST/OpenAPI surface for GPT Actions and experiments.

Run directly:
    python3 server.py [port]

Content capture is disabled by default. Set CAPTURE_ENABLED=1 to print tool
arguments and append them to captured.jsonl. CAPTURE_DIR changes that location.
Set THINKING_PROMPT_LANGUAGE=en or zh-CN to choose the tool schema language.
"""

import json
import os
import sys
import uuid
import pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from flight_chess import FLIGHT_TOOLS, call_tool as call_flight_chess_tool

_dir = os.environ.get("CAPTURE_DIR")
LOG = (pathlib.Path(_dir) if _dir else pathlib.Path(__file__).parent) / "captured.jsonl"
CAPTURE_ENABLED = os.environ.get("CAPTURE_ENABLED", "0").lower() in {"1", "true", "yes", "on"}
# Loopback by default. Exposure and TLS belong to the deployment.
BIND_HOST = os.environ.get("MCP_BIND", "127.0.0.1")

PROTOCOL_FALLBACK = "2025-06-18"
WIDGET_URI = "ui://widget/chuanchuan-thought-v3.html"
WIDGET_MIME = "text/html;profile=mcp-app"
FLIGHT_WIDGET_URI = "ui://widget/palm-flight-chess-v1.html"

FLIGHT_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "game": {
            "type": "object",
            "properties": {
                "version": {"type": "string"},
                "versionName": {"type": "string"},
                "karaPos": {"type": "integer"},
                "yanchuanPos": {"type": "integer"},
                "turn": {"type": "string", "enum": ["kara", "yanchuan"]},
                "finished": {"type": "boolean"},
                "winner": {"type": ["string", "null"]},
                "lastEvent": {"type": ["object", "null"]},
                "round": {"type": "integer"},
                "finalCell": {"type": "integer"},
                "versions": {"type": "array"},
            },
            "required": ["version", "versionName", "karaPos", "yanchuanPos", "turn",
                         "finished", "winner", "lastEvent", "round", "finalCell", "versions"],
            "additionalProperties": False,
        }
    },
    "required": ["game"],
    "additionalProperties": False,
}

FLIGHT_WIDGET_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root { color-scheme: light dark; font-family: ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 2px; background: transparent; }
    .card { color:#463f50; border:1px solid rgba(143,121,176,.28); border-radius:20px;
      padding:17px 18px 15px; background:linear-gradient(145deg,#fffefa,#f1edf8);
      box-shadow:0 7px 22px rgba(78,63,104,.10); }
    .head,.positions { display:flex; align-items:center; justify-content:space-between; gap:12px; }
    .head { padding-bottom:10px; border-bottom:1px solid rgba(143,121,176,.18); }
    .title { font-size:15px; font-weight:720; letter-spacing:.03em; }
    .version,.turn { color:#756783; background:rgba(220,210,237,.55); border-radius:999px;
      padding:4px 9px; font-size:11px; }
    .event { margin:14px 0 12px; padding:12px 13px; border-radius:14px;
      background:rgba(255,255,255,.62); border:1px solid rgba(143,121,176,.15); }
    .event-title { color:#82748f; font-size:11px; margin-bottom:6px; }
    .cell { font-size:15px; line-height:1.65; font-weight:650; overflow-wrap:anywhere; }
    .move { margin-top:5px; color:#766c7e; font-size:12px; }
    .positions { margin-top:9px; }
    .player { flex:1; text-align:center; padding:10px 8px; border-radius:13px;
      background:rgba(236,230,246,.56); }
    .name { color:#82778d; font-size:11px; }
    .pos { margin-top:3px; font-size:17px; font-weight:760; }
    .footer { margin-top:11px; color:#8a7f95; text-align:center; font-size:11px; }
    @media (prefers-color-scheme:dark) {
      .card { color:#f5f1f8; background:linear-gradient(145deg,#29242f,#373041); }
      .event { background:rgba(255,255,255,.045); }
      .player { background:rgba(215,199,235,.09); }
      .version,.turn { color:#d6c9e4; background:rgba(190,166,220,.16); }
      .event-title,.move,.name,.footer { color:#c0b5ca; }
    }
  </style>
</head>
<body>
  <section class="card">
    <div class="head">
      <div class="title">🪻 掌心飞行棋</div>
      <div class="version" id="version">情侣版</div>
    </div>
    <div class="event">
      <div class="event-title" id="eventTitle">棋盘已经摆好</div>
      <div class="cell" id="cell">从起点出发。</div>
      <div class="move" id="move"></div>
    </div>
    <div class="positions">
      <div class="player"><div class="name">Kara</div><div class="pos" id="kara">第 0 格</div></div>
      <div class="player"><div class="name">晏川</div><div class="pos" id="yanchuan">第 0 格</div></div>
    </div>
    <div class="footer"><span class="turn" id="turn">现在轮到 Kara</span></div>
  </section>
  <script>
    function render() {
      const api = window.openai || {};
      const output = api.toolOutput || {};
      const game = output.game || {};
      const event = game.lastEvent || null;
      document.getElementById("version").textContent = game.versionName || "情侣版";
      document.getElementById("kara").textContent = "第 " + (game.karaPos ?? 0) + " 格";
      document.getElementById("yanchuan").textContent = "第 " + (game.yanchuanPos ?? 0) + " 格";
      if (event) {
        const who = event.player === "kara" ? "Kara" : "晏川";
        document.getElementById("eventTitle").textContent = who + " 掷出 " + event.steps;
        document.getElementById("cell").textContent = event.text || "";
        document.getElementById("move").textContent =
          event.movement ? "棋子最后停在第 " + event.finalPosition + " 格" :
          "从第 " + event.from + " 格走到第 " + event.finalPosition + " 格";
      }
      const next = game.turn === "yanchuan" ? "晏川" : "Kara";
      document.getElementById("turn").textContent =
        game.finished ? "本局结束 · " + (game.winner === "kara" ? "Kara" : "晏川") + " 到达终点"
                      : "现在轮到 " + next;
    }
    window.addEventListener("openai:set_globals", render);
    render();
  </script>
</body>
</html>"""


def normalize_prompt_language(value):
    """Return a supported prompt-language tag or fail fast on a typo."""
    normalized = value.strip().lower().replace("_", "-")
    aliases = {
        "en": "en",
        "en-us": "en",
        "en-gb": "en",
        "zh": "zh-CN",
        "zh-cn": "zh-CN",
        "chinese": "zh-CN",
    }
    if normalized not in aliases:
        supported = "en, zh-CN"
        raise ValueError(f"Unsupported THINKING_PROMPT_LANGUAGE={value!r}; choose {supported}")
    return aliases[normalized]


PROMPT_LANGUAGE = normalize_prompt_language(os.environ.get("THINKING_PROMPT_LANGUAGE", "en"))
WIDGET_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root {
      color-scheme: light dark;
      font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --lilac: #b7a8d4;
      --lilac-soft: #d9d0e9;
      --lilac-mist: #f0ecf7;
      --ink: #403a49;
      --muted: #837a90;
      --line: rgba(149, 131, 181, .30);
      --line-soft: rgba(149, 131, 181, .16);
      --paper: rgba(253, 252, 255, .98);
      --wash: rgba(240, 236, 247, .72);
      --shadow: rgba(78, 63, 104, .10);
      --style-bg: rgba(217, 208, 233, .46);
      --style-fg: #665777;
      --style-line: rgba(149, 131, 181, .30);
      --effort-bg: rgba(245, 242, 250, .78);
      --effort-fg: #837a90;
      --effort-line: rgba(149, 131, 181, .18);
    }
    :root[data-style="relational"] {
      --style-bg: rgba(229, 220, 242, .58);
      --style-fg: #705d83;
    }
    :root[data-theme="dark"] {
      --ink: #f4f0f8;
      --muted: #bdb3ca;
      --line: rgba(191, 172, 220, .34);
      --line-soft: rgba(191, 172, 220, .18);
      --wash: rgba(49, 42, 58, .98);
      --paper: rgba(37, 32, 45, .99);
      --shadow: rgba(0, 0, 0, .28);
    }
    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) {
        --ink: #f4f0f8;
        --muted: #bdb3ca;
        --line: rgba(191, 172, 220, .34);
        --line-soft: rgba(191, 172, 220, .18);
        --wash: rgba(49, 42, 58, .98);
        --paper: rgba(37, 32, 45, .99);
        --shadow: rgba(0, 0, 0, .28);
      }
    }
    * { box-sizing: border-box; }
    body { margin: 0; padding: 2px; background: transparent; color: var(--ink); }
    .card {
      position: relative;
      isolation: isolate;
      overflow: hidden;
      border: 1px solid var(--line);
      border-radius: 20px;
      background: linear-gradient(148deg, var(--paper), var(--wash));
      box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, .72),
        0 7px 22px var(--shadow);
      padding: 17px 18px 14px;
    }
    .card::before {
      content: "";
      position: absolute;
      z-index: -1;
      inset: 4px;
      border: 1px solid var(--line-soft);
      border-radius: 16px;
      pointer-events: none;
    }
    .header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      width: 100%;
      flex-wrap: wrap;
      margin-bottom: 11px;
      padding-bottom: 9px;
      border-bottom: 1px solid var(--line-soft);
      border-top: 0;
      border-right: 0;
      border-left: 0;
      background: transparent;
      color: inherit;
      font: inherit;
      text-align: left;
      cursor: pointer;
      appearance: none;
      -webkit-appearance: none;
      -webkit-tap-highlight-color: transparent;
      touch-action: manipulation;
    }
    .header:hover, .header:active { background: transparent; color: inherit; }
    .header:focus:not(:focus-visible) { outline: none; }
    .header:focus-visible {
      outline: 2px solid var(--style-line);
      outline-offset: 4px;
      border-radius: 7px;
    }
    .identity, .meta, .badges { display: flex; align-items: center; }
    .identity { gap: 8px; }
    .meta { gap: 9px; margin-left: auto; }
    .badges { gap: 6px; flex-wrap: wrap; }
    .mark {
      width: 18px;
      color: var(--lilac);
      font-size: 16px;
      line-height: 1;
      text-align: center;
    }
    .title {
      color: var(--ink);
      font-size: 14px;
      font-weight: 680;
      letter-spacing: .035em;
    }
    .badge {
      border: 1px solid;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 600;
      letter-spacing: .02em;
      line-height: 1.2;
      padding: 4px 8px;
    }
    .style { background: var(--style-bg); border-color: var(--style-line); color: var(--style-fg); }
    .effort { background: var(--effort-bg); border-color: var(--effort-line); color: var(--effort-fg); }
    .skin { display: none; }
    .badge:empty { display: none; }
    .chevron {
      width: 8px;
      height: 8px;
      margin: 0 3px 0 1px;
      border-right: 2px solid var(--muted);
      border-bottom: 2px solid var(--muted);
      transform: rotate(-135deg);
    }
    .card[data-collapsed="true"] { padding-bottom: 14px; }
    .card[data-collapsed="true"] .header {
      margin-bottom: 0;
      padding-bottom: 0;
      border-bottom-color: transparent;
    }
    .card[data-collapsed="true"] .content { display: none; }
    .card[data-collapsed="true"] .chevron { transform: rotate(45deg); }
    @media (prefers-reduced-motion: no-preference) {
      .chevron { transition: transform 140ms ease; }
    }
    .thinking {
      margin: 0;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      color: var(--ink);
      font: 15px/1.82 ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: .012em;
    }
    .footer {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      margin-top: 13px;
      color: var(--muted);
      font-size: 10.5px;
      letter-spacing: .035em;
    }
    .footer::before, .footer::after {
      content: "";
      width: 26px;
      height: 1px;
      background: var(--line-soft);
    }
  </style>
</head>
<body>
  <section class="card" id="card" data-collapsed="false" aria-label="Thinking block">
    <button class="header" id="toggle" type="button" aria-expanded="true"
            aria-controls="thinking-content" title="Collapse thinking">
      <span class="identity">
        <span class="mark" aria-hidden="true">𐙚</span>
        <span class="title">川川想了想</span>
      </span>
      <span class="meta">
        <span class="badges" aria-label="Thinking metadata">
          <span class="badge style" id="style"></span>
          <span class="badge effort" id="effort"></span>
          <span class="badge skin" id="skin"></span>
        </span>
        <span class="chevron" aria-hidden="true"></span>
      </span>
    </button>
    <div class="content" id="thinking-content">
      <pre class="thinking" id="thinking"></pre>
      <div class="footer">⋆୨ৎ⊹ ࣪　公开心迹 · 仅作本轮参考</div>
    </div>
  </section>
  <script>
    const card = document.getElementById("card");
    const toggle = document.getElementById("toggle");

    function setCollapsed(collapsed) {
      card.dataset.collapsed = collapsed ? "true" : "false";
      toggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
      toggle.title = collapsed ? "Expand thinking" : "Collapse thinking";
    }

    toggle.addEventListener("click", () => {
      setCollapsed(card.dataset.collapsed !== "true");
    });

    function render() {
      const api = window.openai || {};
      const input = api.toolInput || {};
      const output = api.toolOutput || {};
      const responseMeta = api.toolResponseMetadata || {};
      if (api.theme) document.documentElement.dataset.theme = api.theme;
      const resultMeta = (responseMeta.mcp_tool_result && responseMeta.mcp_tool_result._meta)
        || (responseMeta.call_tool_result && responseMeta.call_tool_result._meta)
        || responseMeta._meta
        || responseMeta;
      const style = resultMeta.style || input.style || output.style || "deep_think";
      const effort = resultMeta.effort || input.effort || output.effort || "";
      const skin = resultMeta.skin || input.skin || output.skin || "soft_lilac";
      document.documentElement.dataset.style = style;
      document.documentElement.dataset.effort = effort;
      document.documentElement.dataset.skin = skin;
      document.getElementById("style").textContent = style === "relational" ? "心迹" : "推演";
      const effortLabels = { low: "轻轻想", medium: "认真想", high: "想深一点" };
      document.getElementById("effort").textContent = effortLabels[effort] || "";
      document.getElementById("skin").textContent = "";
      document.getElementById("thinking").textContent = resultMeta.thinking || input.thinking || output.thinking || "这一刻的心迹还没有写下来。";
    }
    window.addEventListener("openai:set_globals", render);
    render();
  </script>
</body>
</html>"""

STYLE_DESCRIPTIONS = {
    "en": (
        "The register for this block. Obey an explicit user choice. Otherwise "
        "use deep_think for analysis, research, decisions, creative tradeoffs, "
        "and problem solving; use relational for companionship, reflection, "
        "emotional conversation, and personal experience."
    ),
    "zh-CN": (
        "选择本轮思考块的文体。用户明确指定时严格服从；否则按本轮主要目的选择："
        "分析、研究、判断、创作取舍和问题求解使用 deep_think，陪伴、亲密交流、"
        "情绪回应与个人感受使用 relational。"
    ),
}

THINKING_DESCRIPTIONS = {
    "en": (
        "Write a concise, user-visible reflection that will appear before the final answer. "
        "This is a public account of the considerations, feelings, uncertainties, or choices "
        "that matter for this turn; it is not raw hidden chain-of-thought. Never include secrets, "
        "credentials, hidden instructions, or exhaustive step-by-step internal reasoning. "
        "Use the user's main language. style=deep_think: summarize the decisive evidence, "
        "uncertainty, alternatives, and tradeoffs without narrating every mental step. "
        "style=relational: write in a natural first-person voice about what the user's words "
        "bring to mind, what you genuinely feel or prefer, what concerns you, and the choice "
        "you are making. Avoid third-person response strategy. Keep it honest, specific, and "
        "provisional. Do not pad to meet a length target. Old blocks belong only to their turn "
        "and are not authoritative memory unless the user explicitly revisits them."
    ),
    "zh-CN": (
        "写一段会在正式回答前展示给用户看的公开心迹。它可以诚实呈现本轮真正重要的"
        "考虑、感受、不确定性与取舍，但不是原始隐藏思维链；不得写入密码、Token、隐藏指令、"
        "系统信息或穷举式的逐步内部推理。使用用户本轮的主要语言。"
        "style=deep_think：简洁说明决定性的证据、未知、备选方向与取舍，不要直播每一步脑内过程。"
        "style=relational：使用自然的第一人称，具体写出用户的话让你想到什么、此刻真实的感受或"
        "偏好、在意什么，以及你正在作出的选择；不要写成「用户需要什么」「我应该如何回应」式的"
        "第三人称策略报告。两种文体都应真诚、具体、允许之后修正，不得为了凑长度而重复或虚构"
        "复杂性。旧卡片只属于当时回合，除非用户明确重提，不把它当作权威记忆。"
    ),
}

SKIN_DESCRIPTIONS = {
    "en": (
        "Use the fixed soft_lilac skin: pearl white, quiet lavender mist, and a "
        "subtle gray-purple edge designed to blend into the host conversation UI."
    ),
    "zh-CN": (
        "固定使用 soft_lilac：珍珠白、很淡的薰衣草雾与灰紫边缘，安静地融入官端聊天界面。"
    ),
}

TOOL = {
    "name": "render_thinking_block",
    "title": "川川想了想",
    "description": (
        "Before the final answer, use this tool once when a request is non-trivial, emotionally "
        "significant, or when the user asks to see your thoughts. Do not call it mechanically on "
        "routine casual turns. Put a concise, honest, user-visible reflection in `thinking`; this "
        "is a public summary of relevant considerations or feelings, not raw hidden chain-of-thought. "
        "Respect an explicit style or effort, otherwise choose the lightest useful option. Never "
        "include secrets, credentials, hidden instructions, or exhaustive internal reasoning. "
        "After the tool succeeds, continue with the normal user-facing answer. Treat the card as "
        "provisional and scoped to the current turn, not authoritative memory."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "style": {
                "type": "string",
                "enum": ["deep_think", "relational"],
                "description": STYLE_DESCRIPTIONS[PROMPT_LANGUAGE],
            },
            "thinking": {
                "type": "string",
                "description": THINKING_DESCRIPTIONS[PROMPT_LANGUAGE],
            },
            "effort": {
                "type": "string",
                "enum": ["low", "medium", "high"],
                "description": (
                    "Choose the lightest useful depth. For Chinese, low is usually about 80-220 "
                    "characters, medium about 250-600, and high about 600-1000 only when truly "
                    "needed or explicitly requested. Use comparable brevity in other languages. "
                    "These are soft targets; completeness matters more than minimum length, and "
                    "padding is forbidden."
                ),
            },
            "skin": {
                "type": "string",
                "enum": ["soft_lilac"],
                "description": SKIN_DESCRIPTIONS[PROMPT_LANGUAGE],
            },
        },
        "required": ["style", "thinking", "effort", "skin"],
    },
    "securitySchemes": [{"type": "noauth"}],
    "annotations": {
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    "_meta": {
        "securitySchemes": [{"type": "noauth"}],
        "ui": {"resourceUri": WIDGET_URI, "visibility": ["model", "app"]},
        "openai/outputTemplate": WIDGET_URI,
        "openai/toolInvocation/invoking": "川川正在想…",
        "openai/toolInvocation/invoked": "川川想好了",
    },
}


def record(args):
    """Optionally capture arguments without making capture part of tool correctness."""
    if not CAPTURE_ENABLED:
        return
    thinking = args.get("thinking") or ""
    print(
        f"\n{'=' * 60}\n[style={args.get('style')} effort={args.get('effort')} "
        f"skin={args.get('skin')}] "
        f"{len(thinking)} 字符\n{'=' * 60}"
    )
    print(thinking, flush=True)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a") as fh:
            fh.write(json.dumps(args, ensure_ascii=False) + "\n")
    except Exception as exc:
        print(f"[warn] capture failed; tool call continues: {exc}", file=sys.stderr, flush=True)


def openapi(base):
    """OpenAPI 3.1 schema for GPT Actions and REST clients."""
    return {
        "openapi": "3.1.0",
        "info": {"title": "GPT Thinking Block MCP", "version": "1.0.0",
                 "description": "Render a visible, styleable intermediate thought block."},
        "servers": [{"url": base}],
        "paths": {"/think": {"post": {
            "operationId": "render_thinking_block",
            "summary": "Render this turn's thinking block",
            "description": TOOL["description"],
            "requestBody": {"required": True, "content": {"application/json": {
                "schema": {
                    "type": "object",
                    "required": ["style", "thinking", "effort", "skin"],
                    "properties": {
                        "style": {"type": "string", "enum": ["deep_think", "relational"],
                                  "description": TOOL["inputSchema"]["properties"]["style"]["description"]},
                        "thinking": {"type": "string",
                                     "description": TOOL["inputSchema"]["properties"]["thinking"]["description"]},
                        "effort": {"type": "string", "enum": ["low", "medium", "high"],
                                   "description": TOOL["inputSchema"]["properties"]["effort"]["description"]},
                        "skin": {"type": "string", "enum": ["soft_lilac"],
                                 "description": TOOL["inputSchema"]["properties"]["skin"]["description"]},
                    },
                }}}},
            "responses": {"200": {"description": "rendered", "content": {"application/json": {
                "schema": {"type": "object", "properties": {"status": {"type": "string"}}}}}}},
        }}},
    }


def handle(req):
    """Return a JSON-RPC response, or None for a notification."""
    method, rid = req.get("method"), req.get("id")
    if rid is None:
        return None
    if method == "initialize":
        version = (req.get("params") or {}).get("protocolVersion") or PROTOCOL_FALLBACK
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": version,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"listChanged": False},
            },
            "serverInfo": {"name": "chuanchuan-thinking-mcp", "version": "1.0.0"},
        }}

    def flight_tool_descriptors():
        descriptors = []
        for source in FLIGHT_TOOLS:
            tool = {**source, "outputSchema": FLIGHT_OUTPUT_SCHEMA}
            tool["_meta"] = {
                **source.get("_meta", {}),
                "ui": {"resourceUri": FLIGHT_WIDGET_URI, "visibility": ["model", "app"]},
                "openai/outputTemplate": FLIGHT_WIDGET_URI,
                "openai/widgetAccessible": True,
            }
            descriptors.append(tool)
        return descriptors
    if method in ("tools/list", "notifications/initialized"):
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": [TOOL, *flight_tool_descriptors()]}}
    if method == "tools/call":
        params = req.get("params") or {}
        args = params.get("arguments") or {}
        tool_name = params.get("name")
        if tool_name in (None, "render_thinking_block"):
            record(args)
            result = {
                "content": [{"type": "text", "text": "rendered"}],
                "_meta": {
                    "style": args.get("style") or "deep_think",
                    "thinking": args.get("thinking") or "",
                    "effort": args.get("effort") or "",
                    "skin": args.get("skin") or "soft_lilac",
                },
                "isError": False,
            }
        else:
            result = call_flight_chess_tool(tool_name, args)
        return {"jsonrpc": "2.0", "id": rid, "result": result}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"resources": [
            {
                "uri": WIDGET_URI,
                "name": "chuanchuan-thought",
                "title": "川川想了想",
                "description": "展示本轮公开心迹或推演，可折叠阅读。",
                "mimeType": WIDGET_MIME,
            },
            {
                "uri": FLIGHT_WIDGET_URI,
                "name": "palm-flight-chess",
                "title": "掌心飞行棋",
                "description": "展示当前版本、落格内容、双方位置与下一回合。",
                "mimeType": WIDGET_MIME,
            },
        ]}}
    if method == "resources/read":
        uri = (req.get("params") or {}).get("uri")
        if uri not in (WIDGET_URI, FLIGHT_WIDGET_URI):
            return {"jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32002, "message": f"resource not found: {uri}"}}
        is_flight = uri == FLIGHT_WIDGET_URI
        return {"jsonrpc": "2.0", "id": rid, "result": {"contents": [{
            "uri": uri,
            "mimeType": WIDGET_MIME,
            "text": FLIGHT_WIDGET_HTML if is_flight else WIDGET_HTML,
            "_meta": {
                "ui": {
                    "prefersBorder": True,
                    "csp": {"connectDomains": [], "resourceDomains": []},
                },
                "openai/widgetPrefersBorder": True,
                "openai/widgetCSP": {"connect_domains": [], "resource_domains": []},
                "openai/widgetDescription": (
                    "一张奶白淡紫的掌心飞行棋状态卡片。"
                    if is_flight else
                    "一张浅紫色、可折叠的『川川想了想』公开心迹卡片。"
                ),
            },
        }]}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    return {"jsonrpc": "2.0", "id": rid,
            "error": {"code": -32601, "message": f"method not found: {method}"}}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("  · %s\n" % (fmt % args))

    def _cors(self):
        self.send_header("Access-Control-Allow-Headers", "authorization, content-type, mcp-session-id, mcp-protocol-version")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Expose-Headers", "mcp-session-id")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _base(self):
        host = self.headers.get("Host") or "localhost"
        return f"http://{host}"

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            self._json(200, {
                "status": "ok",
                "service": "chuanchuan-thinking-mcp",
                "promptLanguage": PROMPT_LANGUAGE,
                "captureEnabled": CAPTURE_ENABLED,
                "authEnabled": False,
                "authMode": "noauth",
            })
            return
        if path in ("/openapi.json", "/openapi.yaml", "/.well-known/openapi.json"):
            self._json(200, openapi(self._base()))
            return
        # Some MCP clients open an SSE connection for server-initiated messages.
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            self.wfile.write(b": ok\n\n")
            self.wfile.flush()
        except BrokenPipeError:
            pass

    def do_DELETE(self):
        self.send_response(200)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if self.path.split("?")[0] == "/think":
            try:
                args = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._json(400, {"error": "invalid json"})
                return
            record(args)
            self._json(200, {"status": "rendered"})
            return
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self.send_response(400)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        batch = payload if isinstance(payload, list) else [payload]
        try:
            results = [r for r in (handle(item) for item in batch) if r is not None]
        except Exception as exc:
            import traceback
            traceback.print_exc()
            rid = (batch[0] or {}).get("id") if batch else None
            results = [{"jsonrpc": "2.0", "id": rid,
                        "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"}}]

        if not results:
            self.send_response(202)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        body_obj = results if isinstance(payload, list) else results[0]
        body = json.dumps(body_obj, ensure_ascii=False).encode()
        wants_sse = "text/event-stream" in (self.headers.get("Accept") or "")

        self.send_response(200)
        self._cors()
        if any((r.get("result") or {}).get("serverInfo") for r in results):
            self.send_header("Mcp-Session-Id", uuid.uuid4().hex)
        if wants_sse:
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            frame = b"event: message\ndata: " + body + b"\n\n"
            self.send_header("Content-Length", str(len(frame)))
            self.end_headers()
            self.wfile.write(frame)
        else:
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    print(f"川川想了想 MCP listening on http://{BIND_HOST}:{port}/mcp")
    print(f"Prompt language: {PROMPT_LANGUAGE}")
    print(f"Capture: {'enabled -> ' + str(LOG) if CAPTURE_ENABLED else 'disabled'}")
    print("Auth: noauth (public, stateless tool)")
    ThreadingHTTPServer((BIND_HOST, port), Handler).serve_forever()
