"""Sync a daily summary of all owned GitHub repositories into README.md and logs/."""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README_PATH = ROOT / "README.md"
LOGS_DIR = ROOT / "logs"

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
USERNAME = os.environ.get("GITHUB_OWNER", "xt67")
START_MARKER = "<!-- repos:start -->"
END_MARKER = "<!-- repos:end -->"


def github_get(url: str, token: str | None) -> list[dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "xt67-daily-repo-summary",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_owned_repos() -> list[dict]:
    pat = os.environ.get("GH_PAT", "").strip()
    token = pat or os.environ.get("GITHUB_TOKEN", "").strip() or None

    repos: list[dict] = []
    page = 1
    while True:
        if pat:
            url = (
                "https://api.github.com/user/repos"
                f"?affiliation=owner&sort=updated&per_page=100&page={page}"
            )
        else:
            url = (
                f"https://api.github.com/users/{USERNAME}/repos"
                f"?type=owner&sort=updated&per_page=100&page={page}"
            )
        batch = github_get(url, token)
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    owned = [r for r in repos if not r.get("fork") and not r.get("archived")]
    owned.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    return owned


def render_section(repos: list[dict], timestamp_ist: str) -> str:
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    lines = [
        START_MARKER,
        f"## All Repositories ({len(repos)} active · {total_stars} ★)",
        "",
        f"_Last synced: {timestamp_ist}_",
        "",
        "| Repository | Language | Stars | Last Push |",
        "| --- | --- | ---: | --- |",
    ]
    for r in repos:
        name = r["name"]
        url = r["html_url"]
        lang = r.get("language") or "—"
        stars = int(r.get("stargazers_count", 0))
        pushed = (r.get("pushed_at") or "")[:10] or "—"
        lines.append(f"| [{name}]({url}) | {lang} | {stars} | {pushed} |")
    lines.append(END_MARKER)
    return "\n".join(lines)


def update_readme(section: str) -> None:
    current = README_PATH.read_text(encoding="utf-8")
    if START_MARKER in current and END_MARKER in current:
        before, _, rest = current.partition(START_MARKER)
        _, _, after = rest.partition(END_MARKER)
        updated = before + section + after
    else:
        block = (
            "\n\n<details>\n"
            "<summary>Browse all repositories</summary>\n\n"
            f"{section}\n\n"
            "</details>\n"
        )
        updated = current.rstrip() + block
    if updated != current:
        README_PATH.write_text(updated, encoding="utf-8")


def update_monthly_log(repos: list[dict], now_ist: dt.datetime) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    month_file = LOGS_DIR / f"{now_ist.strftime('%Y-%m')}.md"
    if not month_file.exists():
        month_file.write_text(
            f"# Repository Activity Log — {now_ist.strftime('%B %Y')}\n\n"
            "| Date | Synced At (IST) | Active Owned Repos | Latest Updated |\n"
            "| --- | --- | ---: | --- |\n",
            encoding="utf-8",
        )

    date_str = now_ist.strftime("%Y-%m-%d")
    time_str = now_ist.strftime("%Y-%m-%d %H:%M IST")
    latest = repos[0]["name"] if repos else "—"
    row = f"| {date_str} | {time_str} | {len(repos)} | {latest} |"

    lines = month_file.read_text(encoding="utf-8").splitlines()
    replaced = False
    for idx, line in enumerate(lines):
        if line.startswith(f"| {date_str} |"):
            lines[idx] = row
            replaced = True
            break
    if not replaced:
        lines.append(row)
    month_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    now_ist = dt.datetime.now(IST)
    timestamp_ist = now_ist.strftime("%Y-%m-%d %H:%M IST")
    repos = fetch_owned_repos()
    section = render_section(repos, timestamp_ist)
    update_readme(section)
    update_monthly_log(repos, now_ist)
    print(f"Synced {len(repos)} active owned repositories at {timestamp_ist}.")


if __name__ == "__main__":
    main()
