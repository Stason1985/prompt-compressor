# Установка «Промпт-компрессора» без GitHub

Одна команда, без ключей, без регистрации:

```sh
curl -fsSL https://optimizator-demo.spru.run/install.sh | sh
```

Что делает скрипт:

1. скачивает архив и разложить его в `~/.prompt-compressor/`;
2. выводит готовый MCP-конфиг;
3. проверяет связь с публичным MCP через `spru_squeeze` на коротком тесте
   и печатает реальный сжатый текст с процентом экономии.

Флаги:

- `--check` — только проверка связи, ничего не ставится;
- `--client claude-code|claude-desktop|cursor|vscode|windsurf|continue` —
  дописать конфиг в конфигурацию выбранного клиента (с бэкапом `*.bak`);
- `--dir PATH` — другой каталог установки;
- `--no-config` — файлы разложить, конфиги клиентов не трогать.

MCP-эндпоинт: `https://optimizator-mcp.spru.run/mcp`
Инструменты: `spru_prepare`, `spru_squeeze`, `spru_coach`, `spru_decompose`.
Тарифы: 3 дня бесплатно, 100 ₽ за неделю, 300 ₽ за месяц.

## Установка через npm и PyPI

Пакеты `prompt-compressor-spru` собраны и проверены; публикация в реестрах ждёт учётных данных владельца. После публикации:

```sh
npx prompt-compressor-spru --check
pipx install prompt-compressor-spru
```
