"""
GitHub Scout — ищет новые MCP-репозитории на GitHub за последние N дней.
Использует GitHub Search API (без токена: 10 req/min, с токеном: 30 req/min).
"""

import os
import time
import base64
import requests
from datetime import datetime, timedelta, timezone


# Опционально: GitHub token (без — 10 req/min, с токеном — 30 req/min)
# Положи его в env переменную GITHUB_TOKEN при настройке MCP-сервера.
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

SEARCH_QUERIES = [
    "topic:mcp",
    "topic:claude-mcp",
    "topic:model-context-protocol",
    "topic:mcp-server",
]

HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"


def _get_readme_snippet(owner: str, repo: str) -> str:
    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            content = r.json().get("content", "")
            decoded = base64.b64decode(content).decode("utf-8", errors="ignore")
            lines = [l.strip() for l in decoded.splitlines() if l.strip() and not l.startswith("#")]
            return " ".join(lines)[:500]
    except Exception:
        pass
    return ""


def _search_repos(query: str, since_date: str) -> list[dict]:
    full_query = f"{query} created:>{since_date}"
    url = "https://api.github.com/search/repositories"
    params = {"q": full_query, "sort": "stars", "order": "desc", "per_page": 30}
    results = []
    try:
        r = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if r.status_code == 403:
            print("  [!] Rate limit hit, sleeping 60s...")
            time.sleep(60)
            r = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if r.status_code != 200:
            print(f"  [!] GitHub API error {r.status_code}: {r.text[:200]}")
            return []
        for item in r.json().get("items", []):
            owner = item["owner"]["login"]
            repo = item["name"]
            results.append({
                "repo_url": item["html_url"],
                "name": item["full_name"],
                "description": item.get("description") or "",
                "readme_snippet": _get_readme_snippet(owner, repo),
                "stars": item.get("stargazers_count", 0),
                "created_at": item.get("created_at", ""),
                "topics": item.get("topics", []),
            })
            time.sleep(0.5)
    except Exception as e:
        print(f"  [!] Error searching GitHub: {e}")
    return results


def collect(days_back: int = 1) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")
    print(f"[GitHub Scout] Ищу репо созданные после {since}...")

    seen: set[str] = set()
    all_repos: list[dict] = []

    for query in SEARCH_QUERIES:
        print(f"  → {query}")
        for repo in _search_repos(query, since):
            if repo["repo_url"] not in seen:
                seen.add(repo["repo_url"])
                all_repos.append(repo)
        time.sleep(2 if GITHUB_TOKEN else 7)

    print(f"[GitHub Scout] Найдено {len(all_repos)} уникальных репо")
    return all_repos


if __name__ == "__main__":
    import json
    print(json.dumps(collect(days_back=1), ensure_ascii=False, indent=2))
