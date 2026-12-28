"""Промпт-компрессор — MCP-сервер для Claude Desktop, Cursor, VS Code и любого
другого MCP-клиента.

Это тонкий локальный прокси: он поднимает stdio-транспорт и перенаправляет
вызовы инструментов на публичный MCP-эндпоинт «Промпт-компрессора».

Никаких API-ключей и никакого корпуса в репозитории не нужно:
  SPRU_OPTIMIZER_MCP_URL — адрес публичного MCP-эндпоинта (по умолчанию
                           https://optimizator-mcp.spru.run/mcp)
  SPRU_OPTIMIZER_MCP_TOKEN — необязательный токен, если сервер его требует

Запуск вручную (для проверки):
  python mcp_server.py

Зависимости: pip install "mcp>=2" httpx
"""
from __future__ import annotations

import asyncio
import os
import sys
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.client.streamable_http import streamable_http_client
from mcp import ClientSession

DEFAULT_URL = "https://optimizator-mcp.spru.run/mcp"
URL = os.environ.get("SPRU_OPTIMIZER_MCP_URL", DEFAULT_URL).strip()
TOKEN = os.environ.get("SPRU_OPTIMIZER_MCP_TOKEN", "").strip()

app = MCPServer(
    name="prompt-compressor",
    title="Промпт-компрессор",
    instructions=(
        "Сжимает размытую формулировку задачи в короткую команду, сохраняя факты "
        "(числа, имена, файлы, ссылки, ограничения, запреты). "
        "Вызывай spru_prepare перед работой над сложной формулировкой."
    ),
)

LEVELS = ("none", "low", "medium", "high")


def _headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    return headers


async def _call_remote(tool: str, arguments: dict[str, Any]) -> str:
    """Вызывает инструмент на публичном MCP-эндпоинте и возвращает текст ответа."""
    import httpx

    async with httpx.AsyncClient(timeout=60.0, headers=_headers()) as client:
        async with streamable_http_client(URL, http_client=client) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool, arguments)
                chunks: list[str] = []
                for item in result.content:
                    text = getattr(item, "text", None)
                    if text:
                        chunks.append(text)
                if not chunks:
                    return "Пустой ответ от сервиса."
                return "\n".join(chunks)


@app.tool(description=(
    "Главный вход: сжатая версия задачи + факты + ограничения + вопросы. "
    "Сохраняет цифры, файлы, ссылки и запреты. "
    "level: none | low | medium | high (по умолчанию medium)."
))
async def spru_prepare(task: str, level: str = "medium") -> str:
    """Разбирает и сжимает формулировку задачи."""
    return await _call_remote("spru_prepare", {"task": task, "level": level})


@app.tool(description=(
    "Только сжатие: короткая команда + проверка сохранности фактов. "
    "level: none | low | medium | high (по умолчанию medium)."
))
async def spru_squeeze(task: str, level: str = "medium") -> str:
    """Сжимает текст задачи, сохраняя факты."""
    return await _call_remote("spru_squeeze", {"task": task, "level": level})


@app.tool(description="Подсказки «как писать задачу»: что убрать, что добавить + готовая короткая версия.")
async def spru_coach(task: str) -> str:
    """Подсказывает, как переформулировать задачу."""
    return await _call_remote("spru_coach", {"task": task})


@app.tool(description="Разбор длинного опуса: центральная мысль, подзадачи, ограничения, критерии готовности.")
async def spru_decompose(task: str) -> str:
    """Декомпозиция задачи на подзадачи."""
    return await _call_remote("spru_decompose", {"task": task})


def main() -> None:
    asyncio.run(app.run_stdio_async())


if __name__ == "__main__":
    main()
