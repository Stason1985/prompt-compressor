# Установка «Промпт-компрессора» без GitHub

Одна команда, без регистрации (установка бесплатная, платится использование):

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

## Лицензия и оплата

Установка бесплатная — платится использование. Ключ выдаёт Telegram-бот
[@szhmi_zadachu_bot](https://t.me/szhmi_zadachu_bot) (команда `/buy`), формат
`PC-XXXX-XXXX-XXXX`.

- Пробный период — бесплатно, 3 дня, 20 сжатий в сутки.
- Пакет 100 — 100 ₽ за 100 сжатий, 7 дней.
- Пакет 300 — 300 ₽ за 300 сжатий, 30 дней.

Оплата — Telegram Stars прямо в боте (работает в любой стране); для России — ручной
СБП по реквизитам от бота. Годовых и корпоративных тарифов нет.

Как передать ключ (подхватывается автоматически, в заголовке `X-License-Key`):

```bash
export SPRU_OPTIMIZER_LICENSE=PC-XXXX-XXXX-XXXX
# или файл ~/.prompt-compressor/license.json с полем "license_key"
# путь файла меняется через SPRU_OPTIMIZER_LICENSE_FILE
```

Тарифы и оплата: <https://optimizator-demo.spru.run/>.


## Установка через npm и PyPI

Пакеты `prompt-compressor-spru` собраны и проверены; публикация в реестрах ждёт учётных данных владельца. После публикации:

```sh
npx prompt-compressor-spru --check
pipx install prompt-compressor-spru
```
