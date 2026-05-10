# Scout — MCP Ecosystem Reconnaissance

**Scout** is an **MCP server** that automatically discovers new Model Context Protocol (MCP) and AI-agent repositories from GitHub, analyzes them, and publishes digests to Telegram.

Unlike traditional approaches, Scout **does NOT require an Anthropic API key**. Instead, it integrates with Claude Desktop: Scout collects raw data from GitHub, and Claude itself (running in your desktop) analyzes the repositories and publishes findings to Telegram via the already-connected `telegram-mcp` server.

---

## Architecture

```
GitHub Search API
       ↓
   github_scout.py (collects raw repo data)
       ↓
   scout-mcp (MCP server)
       ↓
   Claude Desktop
  /  (analyzes & classifies)  \
 ↓                             ↓
telegram-mcp               Your decisions
(send to Telegram)         (customize prompt)
```

**No API keys. No duplicate sessions. Just MCP.**

---

## What Scout Does

1. **Collects** — searches GitHub for new repos tagged with `topic:mcp`, `topic:claude-mcp`, `topic:model-context-protocol`, `topic:mcp-server`
2. **Saves** — stores raw data as JSON in `results/scout_YYYY-MM-DD.json`
3. **Exposes tools** — three MCP tools for Claude Desktop to call:
   - `find_new_mcp_repos(days_back=1)` — discover new repos
   - `load_previous_scout(date)` — load historical data
   - `list_scout_history()` — see all saved dates
4. **Stays out of analysis** — Claude Desktop does the novelty-rating and publishing

---

## Installation (Step-by-Step for Beginners)

### Prerequisites

- **Windows, macOS, or Linux** (tested on Windows)
- **Python 3.13+** (or 3.11+, should work)
- **uv** — ultra-fast Python package manager
  - Installation: https://docs.astral.sh/uv/getting-started/installation/
  - Quick test: run `uv --version` in terminal
- **Claude Desktop** with `telegram-mcp` already connected
  - See your `claude_desktop_config.json` — should have a `telegram-mcp` server block

### Step 1: Clone or Navigate to Scout Directory

```bash
cd C:\Users\{YourUsername}\OneDrive\Desktop\claude\scout
# or wherever you cloned/extracted Scout
```

### Step 2: Create `.env` File (Optional, for GitHub Token)

Scout works without it, but faster with a GitHub token:

```bash
copy .env.example .env
notepad .env
```

Inside `.env`:
```env
# Optional: GitHub Personal Access Token
# Without: 10 API requests/min (takes ~5 min to scan)
# With:    30 API requests/min (takes ~2 min)
# 
# To get a token:
# 1. Go to github.com/settings/tokens
# 2. Click "Generate new token (classic)"
# 3. Check "public_repo" (read-only is fine)
# 4. Copy the token and paste below:

GITHUB_TOKEN=github_pat_11ABCXYZ...
```

**Don't have a token?** Leave it empty. Scout still works, just slower.

### Step 3: Add Scout to Claude Desktop Config

Edit `claude_desktop_config.json`:

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`  
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Linux:** `~/.config/Claude/claude_desktop_config.json`

Add the `scout` server block next to your existing `telegram-mcp`:

```json
{
  "mcpServers": {
    "telegram-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        "C:/Users/YourUsername/OneDrive/Desktop/telegram-mcp-main/",
        "run",
        "main.py",
        "--roots",
        "C:/Users/YourUsername/Downloads"
      ]
    },
    "scout": {
      "command": "uv",
      "args": [
        "--directory",
        "C:/Users/YourUsername/OneDrive/Desktop/claude/scout",
        "run",
        "scout_mcp.py"
      ],
      "env": {
        "GITHUB_TOKEN": ""
      }
    }
  }
}
```

**Replace paths:**
- `C:/Users/YourUsername/` with your actual Windows username
- If scout is on a different path, update accordingly

### Step 4: Restart Claude Desktop

- Close Claude Desktop completely
- Open it again
- Go to **Settings → Developer**
- You should see both `telegram-mcp: running` and `scout: running`

**If scout shows "failed":**
- Check the console logs (Settings → Developer → View Logs)
- Common issue: `uv` not in PATH — try reinstalling `uv`
- Path typo — double-check the `--directory` argument

### Step 5: Find Your Telegram Topic ID (One-Time Setup)

When Viktor creates the "Разведка" topic in your group chat, you need to get its `message_thread_id`:

In Claude Desktop, ask:
```
Show me the topics in chat 3837769392
```

Claude will call `telegram-mcp.list_topics()` and return a list. Find "Разведка" and note its `id` value.

---

## Usage

### Basic Daily Reconnaissance

In any Claude Desktop chat, just ask:

```
Запусти разведку MCP за вчера. 
Оцени каждое репо по новизне (🔥high / 📦medium / 📎low). 
HIGH-находки отправь отдельными сообщениями в топик «Разведка» чата 3837769392, 
потом общий дайджест.
```

Or in English:
```
Run MCP reconnaissance for yesterday. 
Rate each repo by novelty (🔥high / 📦medium / 📎low). 
Send HIGH findings as separate messages to "Разведка" topic in chat 3837769392, 
then the summary digest.
```

Claude will:
1. Call `scout.find_new_mcp_repos(days_back=1)`
2. Read descriptions and README snippets
3. Classify novelty
4. Use `telegram-mcp.send_message()` / `telegram-mcp.reply_to_message()` to publish

### Advanced Prompts

**Last 3 days:**
```
Run reconnaissance for the last 3 days (days_back=3)
```

**Load historical data and re-analyze:**
```
Load 2026-05-08 scout data and compare novelty with today's (2026-05-10)
```

**Manual inspection without publishing:**
```
Show me the high-novelty repos from yesterday, but don't publish to Telegram yet
```

---

## File Structure

```
scout/
├── scout_mcp.py              ← MCP server (exposes 3 tools)
├── github_scout.py           ← GitHub Search API client
├── pyproject.toml            ← uv project config
├── uv.lock                   ← dependency lock file (auto-generated)
├── .env.example              ← template for optional config
├── README.md                 ← this file
└── results/                  ← archive of JSON findings
    ├── scout_2026-05-10.json
    ├── scout_2026-05-09.json
    └── ...
```

---

## Dependencies

Scout depends on exactly **2 packages** (via `uv`):

| Package | Purpose |
|---------|---------|
| `mcp[cli]>=1.27.1` | MCP server framework from Anthropic |
| `requests>=2.33.1` | HTTP client for GitHub API |
| **telegram-mcp** | ⚠️ Must be already installed in Claude Desktop |

**No Anthropic API key needed.** Analysis happens in Claude Desktop itself.

### Optional

- `GITHUB_TOKEN` env var — speeds up GitHub API (30 req/min vs 10)
  - Without it, Scout is just slower, not broken

---

## Troubleshooting

### "scout: failed" in Claude Desktop Settings

**Problem:** Scout MCP server didn't start.

**Solutions:**
1. **Check Python 3.13:** `python --version`
   - If older, you may need Python 3.13+
2. **Rebuild venv:** 
   ```bash
   cd scout
   rm -rf .venv
   uv sync
   ```
3. **Check uv is installed:** `uv --version`
4. **Path typo in config:** Verify `--directory` points to correct scout folder
5. **View logs:** Settings → Developer → View Logs, look for `scout` entries

### "GitHub API error 403: API rate limit exceeded"

**Solution:** You hit the 10-request/min rate limit (no token).

Options:
- Wait 60 seconds (Scout pauses automatically)
- Add `GITHUB_TOKEN` to your `.env` (speeds to 30 req/min)

### "Found: 0 repos"

**Normal on weekends.** Try `--days 3` or `--days 7`:
```
Run reconnaissance for the last 7 days
```

### Scout tool not appearing in Claude Desktop

**Checklist:**
- [ ] `scout_mcp.py` exists in the directory
- [ ] `--directory` path is correct (no typos)
- [ ] Claude Desktop was restarted after adding config
- [ ] `uv` is installed: `uv --version`
- [ ] No port conflicts (unlikely, but possible)

---

## Development

### Local Testing (Without Claude Desktop)

```bash
# Collect repos and save to JSON
uv run python -c "
import sys; sys.stdout.reconfigure(encoding='utf-8')
import github_scout, json
from datetime import datetime, timezone
from pathlib import Path

repos = github_scout.collect(days_back=1)
date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
out = Path('results') / f'scout_{date}.json'
out.parent.mkdir(exist_ok=True)
with open(out, 'w', encoding='utf-8') as f:
    json.dump({'date': date, 'count': len(repos), 'repos': repos}, f, ensure_ascii=False, indent=2)
print(f'Saved {len(repos)} repos to {out}')
"
```

### Dry Run (Print, Don't Publish)

In Claude Desktop:
```
Load scout data from results/scout_2026-05-10.json and show me the HIGH repos, 
but don't publish anything to Telegram
```

---

## Design Philosophy

**Scout is purposefully simple:**

- ✅ One job: collect GitHub data
- ✅ No LLM calls (Claude Desktop handles that)
- ✅ No auth tokens (GitHub public API)
- ✅ No Telegram bot token (uses existing telegram-mcp)
- ✅ Just 2 dependencies (`mcp` + `requests`)

This makes it **fast, transparent, and easy to modify**.

---

## Extending Scout

### Add More Topics to Monitor

Edit `github_scout.py`:

```python
SEARCH_QUERIES = [
    "topic:mcp",
    "topic:claude-mcp",
    "topic:model-context-protocol",
    "topic:mcp-server",
    # Add more:
    "topic:ai-agents",
    "topic:llm-tools",
]
```

### Add a New Tool to the MCP Server

In `scout_mcp.py`:

```python
@mcp.tool()
def my_new_tool(param: str) -> dict:
    """Tool description for Claude."""
    return {"result": f"Did something with {param}"}
```

Claude Desktop will auto-discover it next restart.

### Change How Data is Classified

Claude's analysis is **in the prompt you give it**, not in Scout code. To change novelty classification, just use a different prompt in Claude Desktop:

```
Classify repos as:
- 🔥 game-changing (fundamentally new idea)
- 📦 solid (useful, proven category)
- 📎 niche (one-off, narrow use case)
```

---

## FAQ

**Q: Do I need to pay for Anthropic API?**  
A: No. Claude Desktop is a subscription (if you use it), but Scout analysis uses your local Claude, not API calls.

**Q: Can Scout work without telegram-mcp?**  
A: Yes, it'll just collect data. But sending to Telegram requires telegram-mcp. You can save results and manually review `results/scout_YYYY-MM-DD.json`.

**Q: How often should I run it?**  
A: Daily is ideal (morning = 24h of new repos). Weekly also works. One-off is fine for testing.

**Q: Can I automate the daily run?**  
A: Not directly with Claude Desktop (it's not a service). Options:
- Manual daily: takes 5 minutes in Claude
- Task Scheduler (Windows) + `uv run ...` script = no Claude Desktop needed

**Q: Why uv instead of pip/poetry?**  
A: Speed, lockfile, no virtual env boilerplate, and it works great with Claude.

---

## License & Credits

Scout is open source. telegram-mcp is a separate project (see its repo for details).

Built for the MCP ecosystem. Contributions welcome.

---

## Quick Reference

| Command | What It Does |
|---------|---|
| `uv run scout_mcp.py` | Start MCP server (Claude Desktop does this) |
| `uv add <package>` | Add a dependency |
| `uv sync` | Sync dependencies (after editing `pyproject.toml`) |
| `rm -rf .venv && uv sync` | Hard reset venv |

---

**Questions?** Check the [Scout GitHub Discussions](#) or open an issue.  
**Found a cool repo?** Fork Scout and customize the analysis! 🚀
