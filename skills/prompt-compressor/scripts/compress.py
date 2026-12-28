#!/usr/bin/env python3
"""Сжимает текст через публичный MCP-эндпоинт Промпт-компрессора.

Использование:
    python3 compress.py "текст задачи" [--level none|low|medium|high] [--json]

Требуется только стандартная библиотека Python 3.9+.
Ключ не нужен: MCP-эндпоинт публичный.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://optimizator-mcp.spru.run/mcp"
PROTOCOL_VERSION = "2025-06-18"


def _post(payload: dict, session: str | None) -> tuple[dict, str | None]:
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    req = urllib.request.Request(ENDPOINT, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read().decode("utf-8", "replace")
        new_session = resp.headers.get("Mcp-Session-Id") or session
    if raw.startswith("event:") or "\ndata:" in raw:
        chunks = []
        for line in raw.splitlines():
            if line.startswith("data:"):
                chunks.append(line[5:].strip())
        raw = "".join(chunks)
    if not raw.strip():
        # уведомление notifications/* возвращается с пустым телом
        return {}, new_session
    return json.loads(raw), new_session


def call_tool(text: str, level: str) -> dict:
    init, session = _post(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "prompt-compressor-skill", "version": "1.0.0"},
            },
        },
        None,
    )
    if "error" in init:
        raise RuntimeError(f"initialize failed: {init['error']}")
    _post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}, session)
    res, session = _post(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "spru_squeeze",
                "arguments": {"task": text, "level": level},
            },
        },
        session,
    )
    if "error" in res:
        raise RuntimeError(f"tools/call failed: {res['error']}")
    return res.get("result", {})


def main() -> int:
    ap = argparse.ArgumentParser(description="Сжатие промпта через MCP-эндпоинт.")
    ap.add_argument("text", help="текст задачи")
    ap.add_argument("--level", default="medium",
                    choices=["none", "low", "medium", "high"])
    ap.add_argument("--json", action="store_true", help="вывести сырой JSON")
    args = ap.parse_args()

    try:
        result = call_tool(args.text, args.level)
    except (urllib.error.URLError, urllib.error.HTTPError) as exc:
        print(f"Сервер недоступен: {exc}. Верни исходный текст без сжатия.", file=sys.stderr)
        return 2
    except (RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"Ошибка: {exc}. Верни исходный текст без сжатия.", file=sys.stderr)
        return 3

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    structured = result.get("structuredContent") or {}
    content = result.get("content") or []
    raw_text = ""
    for block in content:
        if block.get("type") == "text":
            raw_text = block.get("text", "")
            break

    data = structured
    if not data and raw_text.strip().startswith("{"):
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError:
            data = {}
    if not data:
        data = structured or {}

    body = data.get("body") or data.get("compressed") or data.get("command") or ""
    if not body:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(body)
    saving = data.get("saving_pct")
    if saving is not None:
        print(f"\n-- сэкономлено ~{saving}% токенов", file=sys.stderr)
    safety = data.get("safety") or {}
    missing = []
    for key in ("missing_numbers", "missing_files", "missing_urls", "missing_constraints"):
        val = safety.get(key)
        if val:
            missing.append(f"{key}: {val}")
    if missing:
        print("-- ВНИМАНИЕ, возможные потери: " + "; ".join(missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
