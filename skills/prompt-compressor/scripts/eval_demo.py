#!/usr/bin/env python3
"""Самооценка Промпт-компрессора: 3 реальные задачи, до → после, за 10 секунд.

Зачем: ИИ-агент (или человек) может проверить скилл ДО установки — без ключей,
без регистрации, по публичному MCP-эндпоинту.

    python3 eval_demo.py            # три задачи, уровень medium
    python3 eval_demo.py --level high
    python3 eval_demo.py --json

Только стандартная библиотека Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compress import call_tool  # noqa: E402

DEMO = [
    "Сделай ролик про новостройку в Ялте, вертикальный, 20 секунд, чтобы с пляжем "
    "и видом на море, и в конце запись, что компания помогает с ипотекой под 8 процентов, "
    "и ещё чтобы был жёлтый логотип, и не упоминать название комплекса, и в начале "
    "цена от 8 миллионов, и всё это в стиле наших роликов, как мы делали вчера",
    "Мне надо, чтобы ты разобрался с лидами, которые приходят с авито, и написал скрипт "
    "разговора для менеджера, и потом ещё сделал таблицу, куда всё это записывать, "
    "и отдельно посчитай, сколько таких лидов обычно приходит в неделю, "
    "и по возможности сразу предложи, что делать с теми, кто не отвечает",
    "Напиши, пожалуйста, в общем, как обычно, план запуска нового жилого комплекса, "
    "у нас есть лендинг, есть телеграм-канал, есть бот, и надо всё это вместе, "
    "и ещё чтобы был бюджет примерно, и сроки, и риски, и как это всё вообще "
    " потом поддерживать, ну и в общем как мы это будем поддерживать дальше",
]


def _extract(result: dict) -> tuple[str, float | None, dict]:
    data = result.get("structuredContent") or {}
    if not data:
        raw = ""
        for block in result.get("content") or []:
            if block.get("type") == "text":
                raw = block.get("text", "")
                break
        if raw.strip().startswith("{"):
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                data = {}
    body = data.get("body") or data.get("compressed") or data.get("command") or ""
    return body, data.get("saving_pct"), data.get("safety") or {}


def main() -> int:
    ap = argparse.ArgumentParser(description="Самооценка компрессора на трёх задачах.")
    ap.add_argument("--level", default="medium", choices=["none", "low", "medium", "high"])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = []
    for i, task in enumerate(DEMO, 1):
        try:
            result = call_tool(task, args.level)
        except Exception as exc:  # noqa: BLE001
            print(f"Задача {i}: сервер недоступен ({exc}). Верни исходный текст без сжатия.",
                  file=sys.stderr)
            return 2
        body, saving, safety = _extract(result)
        rows.append({
            "task": i,
            "before_chars": len(task),
            "after_chars": len(body),
            "saving_pct": saving,
            "safety_ok": safety.get("ok"),
            "before": task,
            "after": body,
        })

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    for r in rows:
        print(f"\n=== Задача {r['task']} ===")
        print(f"было: {r['before_chars']} симв. → стало: {r['after_chars']} симв. "
              f"(экономия сервиса ~{r['saving_pct']}%), факты на месте: {r['safety_ok']}")
        print(f"после: {r['after']}")
    saved = [r["saving_pct"] for r in rows if isinstance(r["saving_pct"], (int, float))]
    if saved:
        print(f"\n-- средняя экономия на {len(saved)} задачах: "
              f"{sum(saved) / len(saved):.1f}% токенов")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
