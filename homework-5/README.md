---
author: pavlo_sv
created: 2026-08-04
---

# 🔌 Homework 5: Configure MCP Servers (GitHub, Filesystem, Jira, Custom)

> **Student Name**: pavlo_sv
> **Date Submitted**: 2026-08-04
> **AI Tools Used**: Claude Code (Sonnet 5)

---

## 📋 Project Overview

This homework configures Claude Code to talk to four Model Context Protocol
(MCP) servers and demonstrates a real, working interaction with each one:

| # | Server | Type | Transport | What it does here |
|---|--------|------|-----------|--------------------|
| 1 | **GitHub** | official (`ghcr.io/github/github-mcp-server`) | stdio via Docker | Lists pull requests on `PavloS-dev/gen-ai-software-engineering` |
| 2 | **Filesystem** | official (`@modelcontextprotocol/server-filesystem`) | stdio via npx | Lists/reads files inside this `homework-5/` folder |
| 3 | **Jira** (Atlassian) | official remote MCP (`mcp.atlassian.com`) | HTTP (OAuth) | Fetches the 5 most recent bug tickets from Jira project `AI20` |
| 4 | **Custom** (`custom-mcp-server/`) | hand-built with FastMCP | stdio via a local Python venv | Serves `lorem-ipsum.md` as a Resource and a `read` Tool |

All four are declared in [`.mcp.json`](./.mcp.json) and were exercised live
from this machine — see [`HOWTORUN.md`](./HOWTORUN.md) for exact commands and
[`docs/screenshots/`](./docs/screenshots/) for evidence.

---

## 🧩 Resources vs. Tools (custom server)

- **Resources** are URIs Claude (or any MCP client) can *read from*, the same
  way it would read a file or call a GET endpoint — no side effects, just
  data. Here, `resource://lorem-ipsum` and `resource://lorem-ipsum/{word_count}`
  return a word-limited slice of `lorem-ipsum.md`.
- **Tools** are actions Claude can *call* to perform an operation, with
  arguments it chooses at call time. Here, the `read` tool takes an optional
  `word_count` argument (default `30`) and returns the same content the
  resource does, but as a callable action rather than a static/templated URI.

See [`custom-mcp-server/server.py`](./custom-mcp-server/server.py) for the
implementation.

---

## 🤖 How AI Was Used

I worked with Claude Code end-to-end on this homework:

- Scoped the four MCP integrations and confirmed which real credentials/tools
  were already available in this environment (`gh` CLI auth for GitHub,
  an existing Atlassian OAuth connection for Jira, Docker + Python 3.11 for
  the GitHub and custom servers).
- Generated the FastMCP server (`server.py`), the `lorem-ipsum.md` source
  text, and `requirements.txt`.
- Registered all four servers via `claude mcp add -s project ...` and hand-
  edited the resulting `.mcp.json` for portability (relative paths for the
  custom server, `${GITHUB_PERSONAL_ACCESS_TOKEN}` env-var expansion so no
  secret is committed).
- Verified every server end-to-end with real, live calls (real PRs, real
  Jira tickets, real file listing, real resource/tool output) before writing
  this documentation.

---

<div align="center">

*This project was completed as part of the AI-Assisted Development course.*

</div>
