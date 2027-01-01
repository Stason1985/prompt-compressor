#!/usr/bin/env python3
"""Сжимает текст через публичный MCP-эндпоинт Промпт-компрессора.

Использование:
    python3 compress.py "текст задачи" [--level none|low|medium|high] [--json]

Требуется только стандартная библиотека Python 3.9+.
Лицензионный ключ подставляется автоматически: переменная окружения
SPRU_OPTIMIZER_LICENSE (приоритет) или файл ~/.prompt-compressor/license.json
(путь меняется через SPRU_OPTIMIZER_LICENSE_FILE).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ENDPOINT = "https://optimizator-mcp.spru.run/mcp"
PROTOCOL_VERSION = "2025-06-18"
LICENSE_ENV = "SPRU_OPTIMIZER_LICENSE"
LICENSE_FILE_ENV = "SPRU_OPTIMIZER_LICENSE_FILE"
PAYMENT_URL = "https://t.me/szhmi_zadachu_bot"
BOT_URL = "https://t.me/szhmi_zadachu_bot"


def license_key() -> str:
    """Ключ лицензии: переменная окружения (приоритет) или файл."""
    env = os.environ.get(LICENSE_ENV, "").strip()
    if env:
        return env
    custom = os.environ.get(LICENSE_FILE_ENV, "").strip()
    path = Path(custom).expanduser() if custom else Path.home() / ".prompt-compressor" / "license.json"
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return str(data.get("license_key") or data.get("license") or "").strip()
    except Exception:
        pass
    return ""


def payment_hint(payload: dict) -> str:
    reason = payload.get("reason") or payload.get("error") or "license_required"
    what = {
        "trial_expired": "Закончился бесплатный пробный период (3 дня, 20 сжатий в сутки).",
        "trial_limit_reached": "Исчерпан дневной лимит пробного периода (20 сжатий в сутки).",
        "pack_exhausted": "Пакет сжатий исчерпан.",
        "license_expired": "Срок действия лицензии истёк.",
        "license_revoked": "Лицензия отозвана.",
        "invalid_license": "Ключ не распознан сервером.",
    }.get(reason, f"Доступ закрыт: {reason}.")
    return (
        f"Промпт-компрессор: доступ закрыт — нужна лицензия.\n"
        f"Что закончилось: {what}\n"
        f"Тарифы: пробный период — бесплатно (3 дня, 20 сжатий в сутки); "
        f"100 ₽ за 100 сжатий (7 дней); 300 ₽ за 300 сжатий (30 дней).\n"
        f"Купить: Telegram Stars в боте {BOT_URL} (команда /buy) — работает в любой стране; "
        f"для России — СБП по реквизитам: {PAYMENT_URL}\n"
        f"Ключ выдаёт бот {BOT_URL}. Формат ключа: PC-XXXX-XXXX-XXXX.\n"
        f"Применить: export {LICENSE_ENV}=PC-XXXX-XXXX-XXXX "
        f"или prompt-compressor --license PC-XXXX-XXXX-XXXX"
    )


def _post(payload: dict, session: str | None) -> tuple[dict, str | None]:
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    key = license_key()
    if key:
        headers["X-License-Key"] = key
    req = urllib.request.Request(ENDPOINT, data=body, headers=headers, method="POST")
    try:
        resp = urllib.request.urlopen(req, timeout=90)
    except urllib.error.HTTPError as exc:
        if exc.code == 402:
            raw = exc.read().decode("utf-8", "replace")
            payload = {}
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {"message": raw}
            raise RuntimeError(payment_hint(payload)) from exc
        raise
    with resp as r:
        raw = r.read().decode("utf-8", "replace")
        new_session = r.headers.get("Mcp-Session-Id") or session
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
        err = res["error"]
        payload = err.get("data") if isinstance(err, dict) else None
        if isinstance(payload, dict) and (payload.get("license_required") or
                                          payload.get("error") == "license_required"):
            raise RuntimeError(payment_hint(payload))
        raise RuntimeError(f"tools/call failed: {err}")
    result = res.get("result", {})
    data = result.get("structuredContent") or {}
    if isinstance(data, dict) and (data.get("license_required") or
                                   data.get("error") == "license_required"):
        raise RuntimeError(payment_hint(data))
    return result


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
        msg = str(exc)
        if msg.startswith("Промпт-компрессор: доступ закрыт"):
            print(msg, file=sys.stderr)
            print("Верни исходный текст без сжатия.", file=sys.stderr)
            return 4
        print(f"Ошибка: {msg}. Верни исходный текст без сжатия.", file=sys.stderr)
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
