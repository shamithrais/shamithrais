"""Update the Live Build Pulse table in README.md using public GitHub repository data."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "sureshraiiskcon-design")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = Path(__file__).resolve().parents[2] / "README.md"

EXCLUDED_REPOS = {
    USERNAME.lower(),
    "uwqekqwe",
    "cyberpunk-201119-ship-it",
    "cyberpunk-2077-helper-pack",
    "blackman-media-assets",
}

FALLBACK_DESCRIPTIONS = {
    "blackman-antigravity": "Automated AI Instagram Reel Engine for Blackman.in",
    "scenic-drive": "Interactive TypeScript web experiment",
    "vrushabh": "Vrushabh Kalashaala web application",
    "kcet-predictor": "Student rank & college cutoff explorer",
}

START_MARKER = "<!-- BUILD_PULSE:START -->"
END_MARKER = "<!-- BUILD_PULSE:END -->"


def fetch_public_repos(username: str) -> list[dict]:
    """Fetch public non-fork repositories sorted by most recent push."""
    url = f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-build-pulse",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    filtered = [
        repo
        for repo in data
        if not repo.get("fork")
        and not repo.get("archived")
        and repo.get("name", "").lower() not in EXCLUDED_REPOS
    ]
    return filtered[:4]


def render_section(repos: list[dict]) -> str:
    """Render the Markdown table for the top recently pushed repositories."""
    lines = [
        START_MARKER,
        "### `⚡` Live Build Pulse *(Auto-Updated via GitHub Actions)*",
        "",
        "| Repository | Primary Language | Latest Push | Summary |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for repo in repos:
        name = repo["name"]
        url = repo["html_url"]
        lang = repo.get("language") or "Multi"
        pushed = (repo.get("pushed_at") or repo.get("updated_at") or "")[:10]
        desc = (repo.get("description") or FALLBACK_DESCRIPTIONS.get(name.lower()) or "Active public build").strip()
        desc = desc.replace("|", "\\|")
        if len(desc) > 78:
            desc = desc[:75].rstrip() + "..."
        lines.append(f"| **[{name}]({url})** | `{lang}` | `{pushed}` | {desc} |")

    lines.extend(
        [
            "",
            "*Updated automatically via [`.github/workflows/update-build-pulse.yml`](.github/workflows/update-build-pulse.yml) using `GITHUB_TOKEN`.*",
            END_MARKER,
        ]
    )
    return "\n".join(lines)


def main() -> None:
    if not README_PATH.exists():
        raise FileNotFoundError(f"README not found at {README_PATH}")

    repos = fetch_public_repos(USERNAME)
    if not repos:
        print("No eligible public repositories found; skipping update.")
        return

    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(content):
        print("Build pulse markers not found in README.md; skipping update.")
        return

    updated = pattern.sub(render_section(repos), content, count=1)
    if updated != content:
        README_PATH.write_text(updated, encoding="utf-8")
        print("README.md updated with latest build pulse.")
    else:
        print("README.md is already up to date.")


if __name__ == "__main__":
    main()
