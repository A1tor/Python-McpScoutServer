"""
Scout MCP — отдаёт Claude Desktop инструменты для сбора сырых данных
о новых MCP/AI-репозиториях. Анализ и публикацию делает сам Claude
(используя свою модель + уже подключённый telegram-mcp).
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Принудительный UTF-8 для stdout/stderr на Windows — иначе print() с кириллицей
# из github_scout роняет MCP-сервер при захвате stderr Claude Desktop'ом.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from mcp.server.fastmcp import FastMCP

import github_scout


RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

mcp = FastMCP("scout")


@mcp.tool()
def find_new_mcp_repos(days_back: int = 1, save: bool = True) -> dict:
    """
    Найти новые MCP/AI-репозитории на GitHub за последние N дней.

    Ищет по топикам: mcp, claude-mcp, model-context-protocol, mcp-server.
    Возвращает список репо с описанием, README-сниппетом, звёздами.
    Сам Claude должен оценить новизну (high/medium/low) и сформировать дайджест.

    Args:
        days_back: за сколько дней назад искать (default 1 = со вчера)
        save: сохранить ли сырые данные в results/scout_YYYY-MM-DD.json

    Returns:
        dict с ключами: date, count, repos (список словарей)
    """
    repos = github_scout.collect(days_back=days_back)
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    payload = {"date": date_str, "count": len(repos), "repos": repos}

    if save:
        path = RESULTS_DIR / f"scout_{date_str}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    return payload


@mcp.tool()
def load_previous_scout(date: str) -> dict:
    """
    Загрузить сохранённые результаты разведки за указанную дату.

    Args:
        date: дата в формате YYYY-MM-DD

    Returns:
        Сохранённый payload (тот же формат, что у find_new_mcp_repos)
    """
    path = RESULTS_DIR / f"scout_{date}.json"
    if not path.exists():
        return {"error": f"Файл {path.name} не найден"}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@mcp.tool()
def list_scout_history() -> list[str]:
    """Список дат, за которые есть сохранённая разведка."""
    return sorted(p.stem.replace("scout_", "") for p in RESULTS_DIR.glob("scout_*.json"))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
