#!/bin/sh
# Промпт-компрессор — установка одной командой.
#   curl -fsSL https://optimizator-demo.spru.run/install.sh | sh
# Установка бесплатная, оплачивается использование: лицензионный ключ
# (PC-XXXX-XXXX-XXXX) выдаёт Telegram-бот https://t.me/szhmi_zadachu_bot (/buy).
# Ключ подхватывается автоматически: переменная окружения SPRU_OPTIMIZER_LICENSE
# (приоритет) или файл ~/.prompt-compressor/license.json (SPRU_OPTIMIZER_LICENSE_FILE).
# Только стандартная библиотека Python 3.
#
# Флаги:
#   --check      проверить связь с MCP и ничего не устанавливать (dry-run)
#   --client ID  подключить конфиг к клиенту: claude-code | claude-desktop |
#                cursor | vscode | windsurf | continue
#   --dir PATH   каталог установки (по умолчанию ~/.prompt-compressor)
#   --no-config  только разложить файлы, конфиги клиентов не трогать

set -eu

BASE_URL="${PROMPT_COMPRESSOR_BASE:-https://optimizator-demo.spru.run}"
ARCHIVE_URL="${BASE_URL}/prompt-compressor.zip"
MCP_URL="${SPRU_OPTIMIZER_MCP_URL:-https://optimizator-mcp.spru.run/mcp}"
INSTALL_DIR="${HOME}/.prompt-compressor"
CLIENT=""
CHECK_ONLY=0
WRITE_CONFIG=1

while [ $# -gt 0 ]; do
  case "$1" in
    --check) CHECK_ONLY=1 ;;
    --client) CLIENT="${2:-}"; shift ;;
    --dir) INSTALL_DIR="${2:-}"; shift ;;
    --no-config) WRITE_CONFIG=0 ;;
    --help|-h) sed -n '2,14p' "$0"; exit 0 ;;
    *) echo "Неизвестный флаг: $1" >&2; exit 2 ;;
  esac
  shift
done

say() { printf '%s\n' "$*"; }

need_python() {
  if command -v python3 >/dev/null 2>&1; then return 0; fi
  if command -v python >/dev/null 2>&1; then return 0; fi
  say "Нужен Python 3 — не найден. Установите Python 3 и повторите." >&2
  exit 1
}

PY=python3
command -v python3 >/dev/null 2>&1 || PY=python

need_python

download() {
  # $1 — url, $2 — куда
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$1" -o "$2"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$2" "$1"
  else
    "$PY" - "$1" "$2" <<'PYEOF'
import sys, urllib.request
urllib.request.urlretrieve(sys.argv[1], sys.argv[2])
PYEOF
  fi
}

say "== Промпт-компрессор: проверка связи с MCP =="
CHECK_OUT=$("$PY" - "$MCP_URL" <<'PYEOF'
import json, os, sys, urllib.error, urllib.request
from pathlib import Path

url = sys.argv[1]

LICENSE_ENV = "SPRU_OPTIMIZER_LICENSE"
LICENSE_FILE_ENV = "SPRU_OPTIMIZER_LICENSE_FILE"


def license_key():
    """Ключ лицензии: переменная окружения (приоритет), иначе файл."""
    env = os.environ.get(LICENSE_ENV, "").strip()
    if env:
        return env
    path = os.environ.get(LICENSE_FILE_ENV, "").strip()
    if not path:
        path = str(Path.home() / ".prompt-compressor" / "license.json")
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception:
        return ""
    return str(data.get("license_key") or data.get("license") or "").strip()


def post(payload, session=None):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    key = license_key()
    if key:
        req.add_header("X-License-Key", key)
    if session:
        req.add_header("Mcp-Session-Id", session)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read().decode("utf-8", "replace")
        sid = r.headers.get("Mcp-Session-Id") or session
    if raw.startswith("event:"):
        raw = "".join(
            line[5:].strip() for line in raw.split("\n") if line.startswith("data:")
        )
    try:
        return json.loads(raw), sid
    except Exception:
        return {}, sid

try:
    _, sid = post({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "prompt-compressor-installer", "version": "1.0.0"},
        },
    })
    post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}, sid)
    res, _ = post({
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {
            "name": "spru_squeeze",
            "arguments": {
                "task": "Сделай, пожалуйста, разбор вот этого большого задания и по нему подготовь "
                        "лендинг для нового жилого комплекса в Ялте, а потом телеграм-канал, "
                        "а потом бота для лидов, а потом расчёт бюджета, а потом сроки и риски, "
                        "и в конце отдельно посчитай лиды с авито и по каждому лиду составь краткое КП, "
                        "всё вместе, потом будем поддерживать",
                "level": "medium",
            },
        },
    }, sid)
    result = (res or {}).get("result") or {}
    data = result.get("structuredContent") or {}
    if not data:
        for block in result.get("content") or []:
            if block.get("type") == "text":
                try:
                    data = json.loads(block["text"])
                except Exception:
                    data = {"body": block["text"]}
    body = data.get("body") or data.get("command") or ""
    saving = data.get("saving_pct")
    if saving is None:
        saving = data.get("savings_pct") or data.get("economy_pct")
    lost = (data.get("safety") or {}).get("missing_facts")
    print("Сжатый текст: " + body)
    print("Экономия: " + str(saving) + " %")
    print("Потерянные факты: " + (", ".join(lost) if lost else "нет"))
    print(json.dumps({"ok": True, "body": body, "saving": saving, "missing": lost},
                     ensure_ascii=False))
except urllib.error.HTTPError as e:
    if e.code == 402:
        print("== Промпт-компрессор: доступ закрыт — нужна лицензия ==")
        print("Закончилось: пробный период или пакет сжатий.")
        print("")
        print("Тарифы:")
        print("  • Пробный период — бесплатно, 3 дня, 20 сжатий в сутки.")
        print("  • Пакет 100 — 100 ₽ за 100 сжатий, 7 дней.")
        print("  • Пакет 300 — 300 ₽ за 300 сжатий, 30 дней.")
        print("")
        print("Как купить: Telegram Stars прямо в боте https://t.me/szhmi_zadachu_bot (любая страна).")
        print("Для России — СБП по реквизитам вручную: реквизиты выдаёт бот https://t.me/szhmi_zadachu_bot")
        print("Ключ выдаёт бот (команда /buy), формат PC-XXXX-XXXX-XXXX.")
        print("")
        print("Как применить ключ:")
        print("  export SPRU_OPTIMIZER_LICENSE=PC-XXXX-XXXX-XXXX")
        print("  или сохранить в файл ~/.prompt-compressor/license.json")
        print(json.dumps({"ok": False, "error": "license_required"}, ensure_ascii=False))
    else:
        print(json.dumps({"ok": False, "error": "HTTP %s" % e.code}, ensure_ascii=False))
except Exception as e:
    print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
PYEOF
)
say "$CHECK_OUT"

case "$CHECK_OUT" in
  *'"ok": true'*|*'"ok":true'*) : ;;
  *license_required*) say "Установка остановлена: нужна лицензия. Купить — https://t.me/szhmi_zadachu_bot (/buy)" >&2; exit 1 ;;
  *) say "Связь с MCP не установлена — установка не продолжена." >&2; exit 1 ;;
esac

if [ "$CHECK_ONLY" -eq 1 ]; then
  say ""
  say "Режим --check: файлы не устанавливались, конфиги не менялись."
  exit 0
fi

say ""
say "== Установка в $INSTALL_DIR =="
mkdir -p "$INSTALL_DIR"
TMP_ZIP="$(mktemp -t prompt-compressor.XXXXXX.zip 2>/dev/null || mktemp)"
trap 'rm -f "$TMP_ZIP"' EXIT
download "$ARCHIVE_URL" "$TMP_ZIP"
"$PY" - "$TMP_ZIP" "$INSTALL_DIR" <<'PYEOF'
import os, sys, zipfile

zip_path, dest = sys.argv[1], sys.argv[2]
os.makedirs(dest, exist_ok=True)
with zipfile.ZipFile(zip_path) as z:
    for name in z.namelist():
        target = os.path.normpath(os.path.join(dest, name))
        if not target.startswith(os.path.abspath(dest) + os.sep) and target != os.path.abspath(dest):
            continue
        if name.endswith("/"):
            os.makedirs(target, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with z.open(name) as src, open(target, "wb") as out:
            out.write(src.read())
print("Файлы разложены в", dest)
PYEOF

CONFIG_FILE="$INSTALL_DIR/configs/mcp-config.json"
say ""
say "== Готовый MCP-конфиг (вставьте в свой клиент) =="
say ""
cat "$CONFIG_FILE"
say ""
say "Поддерживаются: Claude Code, Claude Desktop, Cursor, VS Code, Windsurf, Continue."
say "Адрес сервера https://optimizator-mcp.spru.run/mcp уже в конфиге."
say ""
say "== Лицензия и оплата =="
say "Установка бесплатная, платится использование."
say "Ключ выдаёт Telegram-бот: https://t.me/szhmi_zadachu_bot (команда /buy), формат PC-XXXX-XXXX-XXXX."
say "Оплата — Telegram Stars в боте (работает в любой стране); для России — СБП по реквизитам вручную."
say "Тарифы: пробный период 3 дня / 20 сжатий в сутки бесплатно; 100 ₽ за 100 сжатий (7 дней); 300 ₽ за 300 сжатий (30 дней)."
say ""
say "Как передать ключ (подхватывается автоматически):"
say "  export SPRU_OPTIMIZER_LICENSE=PC-XXXX-XXXX-XXXX"
say "  или файл ~/.prompt-compressor/license.json (путь меняется через SPRU_OPTIMIZER_LICENSE_FILE)"
say "Ключ подставляется сам в заголовке X-License-Key — вручную передавать не нужно."
say "Документация: https://optimizator-demo.spru.run/  Тарифы и оплата: бот https://t.me/szhmi_zadachu_bot"

if [ -n "$CLIENT" ] && [ "$WRITE_CONFIG" -eq 1 ]; then
  say ""
  say "== Подключение к клиенту: $CLIENT =="
  "$PY" - "$INSTALL_DIR" "$CLIENT" <<'PYEOF'
import json, os, shutil, sys

dest, client = sys.argv[1], sys.argv[2]
home = os.path.expanduser("~")
cfg = json.load(open(os.path.join(dest, "configs", "mcp-config.json")))
block = cfg["mcpServers"]["prompt-compressor"]

targets = {
    "claude-code": os.path.join(home, ".mcp.json"),
    "claude-desktop": {
        "darwin": os.path.join(home, "Library/Application Support/Claude/claude_desktop_config.json"),
        "linux": os.path.join(home, ".config/Claude/claude_desktop_config.json"),
        "win32": os.path.join(home, "AppData/Roaming/Claude/claude_desktop_config.json"),
    },
    "cursor": os.path.join(home, ".cursor", "mcp.json"),
    "vscode": os.path.join(home, ".vscode", "mcp.json"),
    "windsurf": os.path.join(home, ".codeium", "windsurf", "mcp_config.json"),
    "continue": os.path.join(home, ".continue", "config.json"),
}

path = targets.get(client)
if path is None:
    print("Неизвестный клиент. Доступны: claude-code, claude-desktop, cursor, vscode, windsurf, continue")
    sys.exit(2)
if isinstance(path, dict):
    path = path.get("win32" if sys.platform == "win32" else ("darwin" if sys.platform == "darwin" else "linux"))

os.makedirs(os.path.dirname(path), exist_ok=True)
data = {}
if os.path.exists(path):
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception:
        data = {}
data.setdefault("mcpServers", {})["prompt-compressor"] = block
if os.path.exists(path):
    shutil.copyfile(path, path + ".bak")
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("Конфиг записан:", path)
print("Перезапустите клиент, чтобы MCP подключился.")
PYEOF
fi

say ""
say "Готово."
