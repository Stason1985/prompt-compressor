# Prompt Compressor

<!-- skills.sh -->
[![skills.sh](https://skills.sh/Stason1985/prompt-compressor)](https://skills.sh/Stason1985/prompt-compressor) · [skills.sh listing](https://skills.sh/Stason1985/prompt-compressor) · [prompt-compressor-spru on npm](https://www.npmjs.com/package/prompt-compressor-spru)

## Try it free, then a paid key

The trial is open to everyone: install and use it **without a key** — 3 days, 20 compressions
per day, gated on the server (reinstalling does not reset it). After that a license key is
needed; it is issued manually on request. A star and a review are not a paywall, they are
a bonus on top (they belong to the ST Skills portfolio, not to this package):

| Action | What you get | How it is verified |
|---|---|---|
| ⭐ GitHub star on [Stason1985/st-skills](https://github.com/Stason1985/st-skills) | +1 month of Pro (all skills and recipes) | automatically, in 2 seconds |
| 📝 Catalogue review or a case post | Lifetime at 50 % off — a 19 950 ₽ promo code | manually: link or screenshot |
| 🐛 Case study or bug report | Pro forever | manually: an issue or a public case |

Claim a bonus: https://st-skills.ru/reward/
Repository: https://github.com/Stason1985/st-skills

## Install into an AI agent (skills.sh)

```bash
npx skills add Stason1985/prompt-compressor
```

Сжимает размытый и длинный промпт в короткую полную задачу, не теряя факты, цифры и запреты. Installing the skill is free.

The same skill as an npm package (npx, nothing to install in your project):

```bash
npx prompt-compressor-spru --help
```


An MCP server and client that compresses a vague task description into one short
command — **without losing** numbers, names, file paths, links, constraints or
prohibitions.

- 🌐 Public MCP endpoint: `https://optimizator-mcp.spru.run/mcp`
  (SSE: `https://optimizator-mcp.spru.run/sse`)
- 🔌 HTTP API: `https://optimizator-api.spru.run/` (header `X-License-Key`)
- 🔑 License: key `PC-XXXX-XXXX-XXXX` from the Telegram bot, attached automatically
- 🤖 Telegram bot: [@szhmi_zadachu_bot](https://t.me/szhmi_zadachu_bot)
- 📄 Landing page: <https://optimizator-demo.spru.run/>

Measured on 24 real tasks: **20–22 %** average token saving (20.2 % medium, 21.7 % high), no task got longer.
Before/after examples: [`examples/01-before-after.md`](examples/01-before-after.md) (Russian).

## What is inside

This repository holds only a thin client: it exposes a stdio transport and
forwards tool calls to the public MCP endpoint. No API keys, no corpus, no
models.

| File | What it is |
|---|---|
| `mcp_server.py` | stdio MCP server: a thin proxy to the public endpoint |
| `server.json` | Server manifest for the official MCP Registry |
| `configs/` | Ready-made configs for Claude Desktop, Cursor and VS Code |
| `examples/` | Real before/after examples |
| `requirements.txt` | Dependencies (`mcp>=2`, `httpx`) |
| `.env.example` | Environment variable sample (no keys) |

## Tools

| Tool | What it does |
|---|---|
| `spru_prepare` | Main entry: compressed task + facts + constraints + clarifying questions |
| `spru_squeeze` | Compression only: short command + fact-preservation check |
| `spru_coach` | "How to write the task" advice: what to drop, what to add |
| `spru_decompose` | Breaks a long wall of text into subtasks and acceptance criteria |

`spru_prepare` and `spru_squeeze` accept a `level` parameter: `none`, `low`,
`medium` (default), `high`.

## Install

### Option 0. One command (no GitHub)

```sh
curl -fsSL https://optimizator-demo.spru.run/install.sh | sh
```

The script downloads the archive, unpacks it into `~/.prompt-compressor/`, prints the
ready MCP config and checks the connection to the public MCP via `spru_squeeze` —
you see the real compressed text, the saving percentage and the list of lost facts.

Flags: `--check` (connection check only), `--client claude-code|claude-desktop|cursor|vscode|windsurf|continue`
(write the config into that client's config file, with a `*.bak` backup), `--dir PATH`,
`--no-config`.

Files: `https://optimizator-demo.spru.run/prompt-compressor.zip` and
`https://optimizator-demo.spru.run/install.sh`. Python 3 standard library only.
Installation is free — usage is paid (see "License and payment").

### Option 0.5. Via skills.sh or the GitHub repository

The repository is public: https://github.com/Stason1985/prompt-compressor

```sh
npx skills add Stason1985/prompt-compressor     # install the skill into a client
git clone https://github.com/Stason1985/prompt-compressor.git
```

The skill lives in `skills/prompt-compressor/SKILL.md` and the compression script
in `skills/prompt-compressor/scripts/compress.py`. Installation is free;
compression runs through the MCP `https://optimizator-mcp.spru.run/mcp`. The license
key is picked up automatically (environment variable or file) — see "License and payment".

### Option 1. Remote endpoint (nothing to install)

**Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "prompt-compressor": {
      "type": "http",
      "url": "https://optimizator-mcp.spru.run/mcp"
    }
  }
}
```

**Cursor** (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "prompt-compressor": {
      "url": "https://optimizator-mcp.spru.run/mcp"
    }
  }
}
```

**VS Code** (`.vscode/mcp.json`):

```json
{
  "servers": {
    "prompt-compressor": {
      "type": "http",
      "url": "https://optimizator-mcp.spru.run/mcp"
    }
  }
}
```

Ready-made files are in `configs/`.

### Option 2. Local proxy (when the client needs stdio)

```bash
pip install -r requirements.txt
python mcp_server.py
```

Client config:

```json
{
  "mcpServers": {
    "prompt-compressor": {
      "command": "python",
      "args": ["/path/to/repo/mcp_server.py"],
      "env": {
        "SPRU_OPTIMIZER_MCP_URL": "https://optimizator-mcp.spru.run/mcp"
      }
    }
  }
}
```

Environment variables:

| Variable | Purpose | Default |
|---|---|---|
| `SPRU_OPTIMIZER_MCP_URL` | public MCP endpoint | `https://optimizator-mcp.spru.run/mcp` |
| `SPRU_OPTIMIZER_MCP_TOKEN` | optional token if the server requires auth | empty |
| `SPRU_OPTIMIZER_LICENSE` | license key (priority over the file) | empty |
| `SPRU_OPTIMIZER_LICENSE_FILE` | path to the key file | `~/.prompt-compressor/license.json` |

## HTTP API

```bash
curl -sS https://optimizator-api.spru.run/squeeze \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: YOUR_KEY' \
  -d '{"task":"Make a hook ... and make it pretty, better, and ask if unclear","level":"high"}'
```

The license key comes from the Telegram bot. There are no keys in this repository
and there should never be any. The HTTP API accepts the key both as
`X-License-Key` and as `X-API-Key`.

The response contains `command`, `body`, `level`, `saving_pct`, `input_tokens`,
`output_tokens`, `entities`, `constraints`, `questions` and `safety`.

## Limits and honesty

- Compression is deterministic, rule-based with local dictionaries — no external
  LLMs are called inside.
- Prohibitions and facts come first: numbers, names, deadlines, links, files,
  phone numbers, domains and phrases like "do not publish" are preserved at every
  level. If a fact cannot survive compression, no compression happens and the
  response says so.
- The public MCP endpoint needs no key for the first 3 days (20 compressions per day,
  then it asks for a license). Rate limit: 60 requests per minute per IP.
- Compression runs on a remote endpoint: the task text is sent there over HTTPS.
  The text is not stored and not logged — the server keeps only the license key,
  the tool name and token counters. There is no offline mode in this version: if
  the endpoint is unreachable, the client says so instead of pretending it worked.
- Very short inputs (10–20 tokens) have nothing to compress; on fact-dense tasks
  the saving is smaller, 6–20 %. Measure on your own tasks first.

Published server manifests:

- `https://optimizator-mcp.spru.run/.well-known/mcp/server-card.json` — server card;
- `https://optimizator-mcp.spru.run/.well-known/ai-catalog.json` — catalog for
  aggregators (PulseMCP and similar);
- `server.json` in this repository — manifest for the official MCP Registry.

## Install via npm and PyPI

The packages `prompt-compressor-spru` (CLI) and `prompt-compressor-spru-mcp` (stdio proxy)
are published on npm; `--check` performs a real `spru_squeeze` call to the public MCP.

```sh
npx prompt-compressor-spru --check          # npm, CLI
npx -y prompt-compressor-spru-mcp           # stdio MCP proxy
pipx install prompt-compressor-spru         # PyPI
prompt-compressor --client claude-code
```

Flags: `--check`, `--client <claude-code|claude-desktop|cursor|vscode|windsurf|continue>`,
`--compress`, `--license <PC-XXXX-XXXX-XXXX>`, `--license-status`, `--license clear`,
`--version`, `--help`. No dependencies.

## License and payment

Installation is free — usage is paid. Buy the key in the Telegram bot
[@szhmi_zadachu_bot](https://t.me/szhmi_zadachu_bot) (command `/buy`); the bot
issues it in the `PC-XXXX-XXXX-XXXX` format.

| Plan | Price | What you get |
|---|---|---|
| Trial | free | 3 days, 20 compressions per day |
| Pack 100 | 100 ₽ | 100 compressions, 7 days |
| Pack 300 | 300 ₽ | 300 compressions, 30 days |

Payment is Telegram Stars inside the bot (works in any country); in Russia you can
also pay manually by SBP using the details the bot sends on request. There are no
annual or corporate plans.

The key is picked up automatically — you never pass it by hand:

```bash
# environment variable (takes priority)
export SPRU_OPTIMIZER_LICENSE=PC-XXXX-XXXX-XXXX

# or a file: ~/.prompt-compressor/license.json  (key "license_key")
# override the path with SPRU_OPTIMIZER_LICENSE_FILE
```

The client attaches the `X-License-Key` header to every API and MCP request
(for SSE MCP the key travels in `?license_key=`). When access runs out, you get a
human-readable message: what ended and where to buy.

You can store and inspect the key from the CLI:

```bash
npx prompt-compressor-spru --license PC-XXXX-XXXX-XXXX   # save (file, mode 0600)
npx prompt-compressor-spru --license-status                # plan, remaining, expiry
npx prompt-compressor-spru --license clear                 # remove the key
```

Config examples:

```json
// Claude Code — ~/.mcp.json
{
  "mcpServers": {
    "prompt-compressor": {
      "type": "http",
      "url": "https://optimizator-mcp.spru.run/mcp",
      "headers": { "X-License-Key": "${SPRU_OPTIMIZER_LICENSE}" }
    }
  }
}
```

```json
// Cursor — ~/.cursor/mcp.json
{
  "mcpServers": {
    "prompt-compressor": {
      "url": "https://optimizator-mcp.spru.run/mcp",
      "headers": { "X-License-Key": "${SPRU_OPTIMIZER_LICENSE}" }
    }
  }
}
```

```json
// VS Code — ~/.vscode/mcp.json
{
  "servers": {
    "prompt-compressor": {
      "type": "http",
      "url": "https://optimizator-mcp.spru.run/mcp",
      "headers": { "X-License-Key": "${SPRU_OPTIMIZER_LICENSE}" }
    }
  }
}
```

Details — on the landing page <https://optimizator-demo.spru.run/>.

## Code license

The client code is MIT (see [LICENSE](LICENSE)). The service itself is a paid
product: <https://optimizator-demo.spru.run/>.

© 2026 IP Shакun Stanislav Arkadyevich · INN 910308853108 · OGRNIP 318910200037575 · Yalta