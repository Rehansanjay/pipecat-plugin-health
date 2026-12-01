"""Open pull requests that add a new plugin to livekit/agents, and how long each has waited.

    python -m health.lk_prs        # writes results/livekit-prs.json (needs GITHUB_TOKEN or GH_TOKEN)

A PR counts when it adds a new ``livekit-plugins/<name>/pyproject.toml``: that is what
adding a plugin means in that repository, and it is exact where a title search guesses.
Each PR records its age, whether GitHub can merge it right now, and who has reviewed it
(LiveKit's own team counted apart from everyone else, bots left out).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
GRAPHQL = "https://api.github.com/graphql"
NEW_PLUGIN = re.compile(r"^livekit-plugins/([^/]+)/pyproject\.toml$")
TEAM = {"MEMBER", "OWNER", "COLLABORATOR"}

# The repository's own PR list, not `search`: the Actions token is a GitHub App
# installation token, and search with one only covers the installation's own
# repositories, so the same query that finds 85 PRs locally found 0 in the nightly.
QUERY = """
query($cursor: String) {
  search: repository(owner: "livekit", name: "agents") {
    pullRequests(states: OPEN, first: 40, after: $cursor, orderBy: {field: CREATED_AT, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title url createdAt isDraft mergeable
        author { login }
        reviews(first: 100) { nodes { author { login __typename } authorAssociation } }
        files(first: 100) { nodes { path changeType } }
      }
    }
  }
}
"""


def _graphql(query: str, variables: dict) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN or GH_TOKEN is needed for the GraphQL API")
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        GRAPHQL,
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "plugin-health"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    if data.get("errors"):
        raise RuntimeError(data["errors"][0].get("message", "GraphQL error"))
    return data["data"]


def plugin_dir(files: list[dict]) -> str | None:
    """The plugin folder a PR creates, if it creates one."""
    for f in files:
        m = NEW_PLUGIN.match(f["path"])
        if m and f["changeType"] == "ADDED":
            return m[1]
    return None


def summarise(pr: dict, today: dt.date) -> dict | None:
    plugin = plugin_dir(pr["files"]["nodes"])
    if not plugin:
        return None
    author = (pr.get("author") or {}).get("login") or "ghost"
    team, others = set(), set()
    for r in pr["reviews"]["nodes"]:
        who = r.get("author") or {}
        login = who.get("login") or ""
        # Review bots (Devin, CodeRabbit, Copilot) are GitHub Apps: "Bot", not "User".
        if not login or login == author or who.get("__typename") == "Bot" or login.endswith("[bot]"):
            continue
        (team if r["authorAssociation"] in TEAM else others).add(login)
    created = dt.date.fromisoformat(pr["createdAt"][:10])
    return {
        "number": pr["number"],
        "title": pr["title"],
        "url": pr["url"],
        "author": author,
        "plugin": plugin,
        "created": created.isoformat(),
        "days": (today - created).days,
        "draft": pr["isDraft"],
        "mergeable": pr["mergeable"],  # MERGEABLE, CONFLICTING or UNKNOWN
        "team_reviewers": sorted(team),
        "other_reviewers": sorted(others),
    }


def fetch(today: dt.date | None = None) -> list[dict]:
    today = today or dt.datetime.now(dt.timezone.utc).date()
    out, cursor = [], None
    while True:
        page = _graphql(QUERY, {"cursor": cursor})["search"]["pullRequests"]
        for pr in page["nodes"]:
            if pr and (row := summarise(pr, today)):
                out.append(row)
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    return sorted(out, key=lambda r: -r["days"])


def main() -> None:
    rows = fetch()
    if any(r["mergeable"] == "UNKNOWN" for r in rows):
        # GitHub computes mergeability lazily: the first query asks for it, a second one
        # a little later reads the answer.
        time.sleep(20)
        rows = fetch()
    RESULTS.mkdir(exist_ok=True)
    result = {
        "checked_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pull_requests": rows,
    }
    (RESULTS / "livekit-prs.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    conflicting = sum(r["mergeable"] == "CONFLICTING" for r in rows)
    unreviewed = sum(not r["team_reviewers"] for r in rows)
    print(f"{len(rows)} open plugin PRs: {conflicting} conflicting, {unreviewed} with no review from LiveKit's team")


if __name__ == "__main__":
    main()
