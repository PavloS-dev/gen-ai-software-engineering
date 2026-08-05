---
author: pavlo_sv
created: 2026-08-04
---

# ▶️ How to Run — Homework 5 (MCP Servers)

All four servers are declared in [`.mcp.json`](./.mcp.json). This file walks
through installing dependencies, starting the custom server, wiring up the
MCP configuration in Claude Code, and testing each server — including the
custom `read` tool.

---

## 0. Prerequisites

| Tool | Used for | Check |
|------|----------|-------|
| Claude Code CLI | MCP client | `claude --version` |
| Node.js / `npx` | Filesystem MCP server | `npx -v` |
| Docker | GitHub MCP server | `docker --version` |
| Python 3.10+ | Custom FastMCP server | `python3.11 --version` (or any 3.10+) |
| `gh` CLI, authenticated | GitHub token | `gh auth status` |

---

## 1. Custom MCP server (`custom-mcp-server/`) — install & run

```bash
cd custom-mcp-server
python3.11 -m venv .venv
./.venv/bin/pip install -r requirements.txt   # installs fastmcp
```

Run it directly to confirm it starts (stdio transport, so it will sit
waiting for a client — `Ctrl+C` to stop):

```bash
./.venv/bin/python3 server.py
```

`requirements.txt` pins `fastmcp>=2.0.0`; the installed version can be
confirmed with `./.venv/bin/pip show fastmcp`.

### What it exposes

- **Resource** `resource://lorem-ipsum` — first 30 words of `lorem-ipsum.md`.
- **Resource template** `resource://lorem-ipsum/{word_count}` — first
  `word_count` words of `lorem-ipsum.md`.
- **Tool** `read(word_count: int = 30)` — same content as the resource, as a
  callable action Claude can invoke with an explicit argument.

---

## 2. Connect the MCP configuration

`.mcp.json` (project-scoped, committed to the repo) declares all four
servers:

```jsonc
{
  "mcpServers": {
    "github":     { /* stdio, via Docker, needs GITHUB_PERSONAL_ACCESS_TOKEN */ },
    "filesystem": { /* stdio, via npx, points at this homework-5 folder */ },
    "atlassian":  { /* http, OAuth to mcp.atlassian.com (Jira) */ },
    "custom":     { /* stdio, runs custom-mcp-server/server.py */ }
  }
}
```

Before launching Claude Code from this folder:

1. **GitHub token** — export a token with `repo` scope (a `gh`-issued token
   works fine, no need to mint a new PAT):
   ```bash
   export GITHUB_PERSONAL_ACCESS_TOKEN=$(gh auth token)
   ```
   The config references `${GITHUB_PERSONAL_ACCESS_TOKEN}` rather than a
   literal token, so nothing secret is committed to the repo.

2. **Filesystem path** — `.mcp.json`'s `filesystem` entry points at an
   absolute path on the original machine. If you clone this repo elsewhere,
   update that one path to your local `homework-5` folder (or re-run
   `claude mcp add -s project filesystem -- npx -y
   @modelcontextprotocol/server-filesystem "$(pwd)"` from inside
   `homework-5/`).

3. **Jira/Atlassian** — the `atlassian` entry points at the official remote
   MCP server (`https://mcp.atlassian.com/v1/mcp`). The first time Claude
   Code connects, it opens a browser OAuth flow against your Atlassian
   account; after that it's connected for subsequent sessions.

4. **Custom server** — no extra setup beyond step 1's venv; the config runs
   `custom-mcp-server/.venv/bin/python3 custom-mcp-server/server.py`
   relative to `homework-5/`.

Then, from inside `homework-5/`:

```bash
claude
```

On first run, Claude Code will ask you to approve each newly-declared
project-scoped MCP server — approve all four. Confirm they're all healthy:

```bash
claude mcp list
```

Expected output has all four servers marked `✔ Connected` (or connected once
approved/authenticated).

---

## 3. Use / test each server

Ask Claude (inside the `claude` session, from `homework-5/`) things like:

- **GitHub**: *"Using the github MCP server, list open pull requests on
  PavloS-dev/gen-ai-software-engineering."*
- **Filesystem**: *"Using the filesystem MCP server, list the files in this
  directory and show me the first lines of TASKS.md."*
- **Jira**: *"Using the atlassian MCP server, give me the tickets of the
  last 5 bugs on project AI20."*
- **Custom `read` tool**: *"Call the custom MCP server's `read` tool with
  word_count=12, then call it again with the default."*

Each of these was run and captured as evidence in
[`docs/screenshots/`](./docs/screenshots/):

| File | Server | Interaction |
|------|--------|--------------|
| `github-mcp-result.png` | GitHub | List PRs on the fork |
| `filesystem-mcp-result.png` | Filesystem | List/read files in `homework-5/` |
| `jira-or-notion-mcp-result.png` | Jira (Atlassian) | Last 5 bugs in project `AI20` |
| `custom-mcp-read-tool-result.png` | Custom | `read` tool, default and `word_count=12` |

---

## 4. Verification checklist

- ✅ `fastmcp` is an explicit dependency — [`custom-mcp-server/requirements.txt`](./custom-mcp-server/requirements.txt).
- ✅ Starting command works — `./.venv/bin/python3 server.py` runs the FastMCP
  server without error.
- ✅ `.mcp.json` is valid JSON and points at the custom server via a path
  relative to `homework-5/`.
- ✅ Resource and `read` tool both verified to return exactly `word_count`
  words from `lorem-ipsum.md` (default 30), via a direct `fastmcp` client
  call and via a live Claude Code MCP session.
