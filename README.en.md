# Prompt Compressor

An MCP server and client that compresses a vague task description into one short
command — **without losing** numbers, names, file paths, links, constraints or
prohibitions.

- 🌐 Public MCP endpoint: `https://optimizator-mcp.spru.run/mcp`
  (SSE: `https://optimizator-mcp.spru.run/sse`)
- 🔌 HTTP API: `https://optimizator-api.spru.run/` (header `X-API-Key`)
- 🤖 Telegram bot: [@szhmi_zadachu_bot](https://t.me/szhmi_zadachu_bot)
- 📄 Landing page: <https://optimizator.spru.site/>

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

### Option 0. One command (no GitHub, no keys)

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
`https://optimizator-demo.spru.run/install.sh`. Python 3 standard library only, no key needed.

### Option 0.5. Via skills.sh or the GitHub repository

The repository is public: https://github.com/Stason1985/prompt-compressor

```sh
npx skills add Stason1985/prompt-compressor     # install the skill into a client
git clone https://github.com/Stason1985/prompt-compressor.git
```

The skill lives in `skills/prompt-compressor/SKILL.md` and the compression script
in `skills/prompt-compressor/scripts/compress.py`. No sign-up and no payment:
compression runs through the public MCP `https://optimizator-mcp.spru.run/mcp`.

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

## HTTP API

```bash
curl -sS https://optimizator-api.spru.run/squeeze \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: YOUR_KEY' \
  -d '{"task":"Make a hook ... and make it pretty, better, and ask if unclear","level":"high"}'
```

The API key comes with a subscription. There are no keys in this repository and
there should never be any.

The response contains `command`, `body`, `level`, `saving_pct`, `input_tokens`,
`output_tokens`, `entities`, `constraints`, `questions` and `safety`.

## Limits and honesty

- Compression is deterministic, rule-based with local dictionaries — no external
  LLMs are called inside.
- Prohibitions and facts come first: numbers, names, deadlines, links, files,
  phone numbers, domains and phrases like "do not publish" are preserved at every
  level. If a fact cannot survive compression, no compression happens and the
  response says so.
- The public MCP endpoint is anonymous, limited to 60 requests per minute per IP.
- Very short inputs (10–20 tokens) have nothing to compress; on fact-dense tasks
  the saving is smaller, 6–20 %. Measure on your own tasks first.

Published server manifests:

- `https://optimizator-mcp.spru.run/.well-known/mcp/server-card.json` — server card;
- `https://optimizator-mcp.spru.run/.well-known/ai-catalog.json` — catalog for
  aggregators (PulseMCP and similar);
- `server.json` in this repository — manifest for the official MCP Registry.

## Install via npm and PyPI

Auto-install channels for AI agents are built and verified: the `prompt-compressor-spru`
packages were packed, installed and their `--check` (a real `spru_squeeze` call to the public
MCP) was run in a clean environment. Publishing to the registries waits for the owner's
credentials, so the commands start working once the packages are released:

```sh
npx prompt-compressor-spru --check          # npm
pipx install prompt-compressor-spru         # PyPI
prompt-compressor --client claude-code
```

Flags: `--check`, `--client <claude-code|claude-desktop|cursor|vscode|windsurf|continue>`,
`--compress`, `--version`, `--help`. No keys, no dependencies.

## Pricing and trial

- 3 free days: 20 processings per day (full access to compression).
- One-time 100 RUB: a package of 100 compressions.
- 300 RUB per month: 300 compressions for 30 days (the retail cap).
- 100 RUB: weekly pack of 100 compressions, no subscription.

Details and payments — via the Telegram bot [@szhmi_zadachu_bot](https://t.me/szhmi_zadachu_bot)
and the landing page <https://optimizator.spru.site/>.

## License

The client code is MIT (see [LICENSE](LICENSE)). The service itself is a paid
product: <https://optimizator.spru.site/>.

© 2026 IP Shакun Stanislav Arkadyevich · INN 910308853108 · OGRNIP 318910200037575 · Yalta
