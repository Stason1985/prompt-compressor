# prompt-compressor

**Problem.** Your agent reads 40 files and the context window balloons by message 10.
Every later turn pays for the same context again.

**Fix.** Compress the prompt before sending it. The skill turns a verbose, vague task into one
short, complete instruction — numbers, names, file paths, links, constraints and prohibitions
are kept. Measured on 24 real tasks: **20–22 %** average token saving, no task got longer.

**Install.**

```bash
npx skills add Stason1985/prompt-compressor
```

or as an npm package (nothing to install in your project):

```bash
npx prompt-compressor-spru --help
```

**How it works, honestly.** The client is local, but the compression itself runs on a remote
endpoint I operate — your prompt text is sent to it over HTTPS. You do **not** need an LLM API key
of your own. The prompt text is not stored or logged: the server keeps only the license key, the
tool name and token counts. There is no offline fallback in this version — if the endpoint is down,
the skill reports it instead of silently doing nothing.

**Trial.** Free to try: install and use it **without a key** — 3 days, 20 compressions per day,
gated per client on the server (reinstalling does not reset it). A paid license (one key, no
subscription) is issued manually on request.

**Price.** Not published yet — the paid license is issued manually on request, and checkout
is not open. No price is quoted here until it can actually be paid.

**Demo.** <https://optimizator-demo.spru.run/> — before/after examples are in
[`examples/01-before-after.md`](examples/01-before-after.md).

Repository: <https://github.com/Stason1985/prompt-compressor>
