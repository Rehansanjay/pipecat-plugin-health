"""Render README.md from results/latest.json and results/main.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

ICON = {
    "ok": "✅ works",
    "partial": "🟡 partial",
    "broken": "❌ broken",
    "pinned": "📌 needs older pipecat",
    "uninstallable": "⛔ can't install",
    "gated": "🔒 needs a licensed SDK",
    "unreleased": "📦 fixed, not released",
}

ABOUT = """\
# Pipecat plugin health

Every night this repo installs each **community-maintained plugin** listed in
[Pipecat's supported services](https://docs.pipecat.ai/api-reference/server/services/supported-services)
into a fresh environment, together with:

- the **latest pipecat-ai release** on PyPI, which is what a new user gets today, and
- **pipecat-ai `main`**, which is what users will get in the next release. A plugin
  that breaks here can be fixed before the release ships.

It then imports the plugin and checks that every Pipecat service class it defines
can still be created, and that the methods Pipecat calls on it accept the arguments
Pipecat passes. When the published version fails, the plugin's **own source**
is installed from its repository and probed again: a maintainer can fix a plugin
without cutting a release, and calling that broken blames them for work they have
already done — and hides the one thing that would help their users, which is a
release. No API keys are used, so this catches install, import and
API-shape breakage (renamed or removed Pipecat names, new abstract methods, changed
method arguments, version pins), not problems talking to a provider's servers.

The plugin list is read from the docs on every run, so new plugins are picked up
automatically.

**Status pages:** [Pipecat plugins](https://rehansanjay.github.io/pipecat-plugin-health/)
and [LiveKit plugins](https://rehansanjay.github.io/pipecat-plugin-health/livekit/): one page
per plugin, with its history and a README badge.
"""

LEGEND = """\
## What the statuses mean

| Status | Meaning |
|---|---|
| ✅ works | Installs with that Pipecat version, imports, and all its services can be created and called by Pipecat |
| 🟡 partial | The main package imports, but one of its submodules fails to import |
| ❌ broken | Installs, but importing it fails, or one of its services can't be created |
| 📌 needs older pipecat | The newest release rules out that Pipecat version: it won't install, or an older one does |
| ⛔ can't install | The published install command fails (e.g. the package isn't on PyPI) |
| 🔒 needs a licensed SDK | Needs a vendor SDK distributed by licence, not published. Not a fault |
| 📦 fixed, not released | The release fails, but the plugin's own source works. It needs a release, not a patch |
"""

FOOTER = """\
## Run it yourself

```bash
pip install uv
python -m health.run --target latest              # all plugins vs the latest release
python -m health.run --target main --only Gnani   # one plugin vs pipecat main
python -m health.report                           # rebuild this README
```

## Maintainers

If your plugin shows as broken, the **Why** column has the first error. The full
probe output, including every failing submodule, is in
[`results/latest.json`](results/latest.json) and [`results/main.json`](results/main.json).
Status changes are also filed as issues in this repo.

This is an independent project, not affiliated with Daily or the Pipecat team.
"""


def _reports() -> str:
    """List everything in reports/, newest first.

    Discovered rather than hard-coded: a write-up is a file you drop in the
    directory, and nothing else needs editing for it to be linked.
    """
    files = sorted((ROOT / "reports").glob("*.md"), reverse=True)
    if not files:
        return ""
    lines = ["## Write-ups", ""]
    for path in files:
        title = path.stem
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break
        lines.append(f"- [{title}](reports/{path.name})")
    return "\n".join(lines) + "\n"


def _load(target: str) -> dict | None:
    path = RESULTS / f"{target}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _summary(run: dict) -> str:
    counts: dict[str, int] = {}
    for p in run["plugins"]:
        counts[p["status"]] = counts.get(p["status"], 0) + 1
    parts = [f"{counts[s]} {ICON[s].split(' ', 1)[1]}" for s in ICON if counts.get(s)]
    return f"**pipecat-ai {run['pipecat']}** ({run['checked_at'][:10]}): " + ", ".join(parts)


def render() -> str:
    latest, main = _load("latest"), _load("main")
    runs = [r for r in (latest, main) if r]
    if not runs:
        return ABOUT
    names: list[tuple[str, str]] = []
    by_run = []
    for run in runs:
        index = {}
        for p in run["plugins"]:
            key = (p["name"], p["install"])
            index[key] = p
            if key not in names:
                names.append(key)
        by_run.append(index)

    order = {"broken": 0, "pinned": 1, "uninstallable": 2, "partial": 3, "unreleased": 4, "gated": 5, "ok": 6}

    def worst(key):
        return min(order[idx[key]["status"]] for idx in by_run if key in idx)

    names.sort(key=lambda k: (worst(k), k[0].lower()))

    header = "| Plugin | Category | " + " | ".join(f"pipecat {r['pipecat']}" for r in runs) + " | Why |"
    rule = "|---|---|" + "---|" * len(runs) + "---|"
    rows = []
    for key in names:
        entries = [idx.get(key) for idx in by_run]
        first = next(e for e in entries if e)
        why = next((e["reason"] for e in entries if e and e["reason"]), "")
        # A pin stops the resolve; it does not say the code is broken. Where we
        # have forced the plugin in anyway and run the probe, say which it was,
        # because "loosen your pin" and "your plugin is broken" are different
        # things to tell a maintainer.
        pin = next((e.get("pin") for e in entries if e and e.get("pin")), None)
        if pin == "compatible":
            why += " — but it imports and constructs on this pipecat; only the pin blocks it"
        elif pin == "incompatible":
            why += " — and it still fails with the pin overridden, so the pin is hiding a real break"
        # Two plugins ship a working module with no pyproject.toml at all, so
        # the published "uv add" line can never work. That is a packaging
        # request, not a bug report, and it belongs in the Why column rather
        # than buried in the JSON.
        if any(e and e.get("source") == "unpackaged" for e in entries):
            why += " — its repository has no pyproject.toml or setup.py, so the published install command cannot work"
        cells = [ICON[e["status"]] if e else "" for e in entries]
        rows.append(
            f"| [{_cell(first['name'])}]({first['docs']}) | {_cell(', '.join(first['categories']))} | "
            + " | ".join(cells)
            + f" | {_cell(why)[:160]} |"
        )

    status = "## Status\n\n" + "\n".join(f"- {_summary(r)}" for r in runs)
    table = "\n".join([header, rule, *rows])
    return "\n".join([ABOUT, status, "", table, "", LEGEND, _reports(), FOOTER])


if __name__ == "__main__":
    (ROOT / "README.md").write_text(render(), encoding="utf-8")
    print("README.md written")
