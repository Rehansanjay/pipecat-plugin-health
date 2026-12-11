"""Render the LiveKit half of the status site from results/livekit-latest.json and livekit-prs.json.

    python -m health.lk_site          # after health.site, which builds the Pipecat half

Writes into site/livekit/:
    index.html            every outside LiveKit Agents plugin, plus the plugin PRs waiting on livekit/agents
    i/<slug>/index.html   one page per plugin, titled with what actually fails
    badge/<slug>.json     a shields.io endpoint for the plugin's README
and adds those pages to site/sitemap.xml.

Like the Pipecat pages, they state only what the nightly check measures, and say it neutrally:
a red row always comes with the reason, and a waiting PR is described, not judged.
"""

from __future__ import annotations

import json
import re
import statistics
import urllib.parse
from pathlib import Path

from health.site import (
    AUTHOR,
    AUTHOR_URL,
    BRAND,
    LABEL,
    MERGED,
    OUT,
    RESULTS,
    SITE_URL,
    _badge,
    _contact,
    _e,
    _head,
    _md_code,
    _offer,
    short_error,
    slugify,
)

LK_OUT = OUT / "livekit"
LK_URL = f"{SITE_URL}/livekit"
ORDER = {"broken": 0, "pinned": 1, "uninstallable": 2, "partial": 3, "gated": 4, "ok": 5}
BADGE = {
    "ok": ("works", "brightgreen"),
    "partial": ("partly works", "yellow"),
    "broken": ("doesn't load", "red"),
    "pinned": ("version pin", "orange"),
    "uninstallable": ("can't install", "red"),
    "gated": ("needs vendor SDK", "blue"),
}
MERGE_STATE = {
    "MERGEABLE": ("Ready to merge", "ok"),
    "CONFLICTING": ("Has conflicts", "warn"),
    "UNKNOWN": ("Not computed yet", "info"),
}


def _load(name: str) -> dict | None:
    path = RESULTS / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def explain(p: dict, version: str) -> str:
    status, reason = p["status"], p.get("reason") or ""
    if status == "pinned":
        base = f"Its latest release requires an older livekit-agents, so it can't be installed next to {version}."
        if p.get("pin") == "compatible":
            return base + " With the pin lifted, the code loads fine: only the version range needs widening."
        if p.get("pin") == "incompatible":
            return base + " With the pin lifted it still fails, so the code needs updating too."
        return base
    if status == "uninstallable":
        return "Its latest release can't be installed."
    if status == "gated":
        return "Needs an SDK the vendor distributes privately. Not a fault; the check can't go further without it."
    m = re.search(r"cannot import name '([^']+)' from '(livekit[\w.]*)'", reason)
    if m:
        what = "Doesn't load" if status == "broken" else "Part of it doesn't load"
        return f"{what}: it uses `{m[1]}`, which livekit-agents has since renamed or removed."
    if "missing:" in reason:
        return "Loads, but one of its classes misses a method livekit-agents now requires, so it fails when created."
    if "No module named" in reason:
        return "Doesn't load: a package it imports isn't declared in its dependencies."
    if status == "partial":
        return "The main package loads, but one of its modules fails."
    if status == "broken":
        return "Installs, but fails when loaded."
    return ""


def title_detail(p: dict) -> str:
    status, reason = p["status"], p.get("reason") or ""
    if status == "pinned":
        m = re.search(r"livekit-agents(?:\[[^\]]*\])?([<>=!~][^;]*)", reason)
        return f"requires livekit-agents{m[1].strip()}" if m else ""
    if status in ("broken", "partial"):
        return short_error(reason)
    return ""


def rows(latest: dict) -> list[dict]:
    version = latest["livekit_agents"]
    out = []
    for p in latest["plugins"]:
        kinds = p.get("kinds") or []
        out.append(
            {
                **p,
                "slug": slugify(p["name"]),
                "kinds_text": ", ".join(kinds),
                "explain": explain(p, version),
                "home": next(iter(p.get("links", {}).values()), None),
            }
        )
    out.sort(key=lambda r: (ORDER.get(r["status"], 9), r["name"].lower()))
    return out


def badge_json(r: dict, version: str) -> dict:
    message, color = BADGE.get(r["status"], (r["status"], "lightgrey"))
    return {"schemaVersion": 1, "label": f"livekit-agents {version}", "message": message, "color": color}


def badge_markdown(r: dict) -> str:
    endpoint = urllib.parse.quote(f"{LK_URL}/badge/{r['slug']}.json", safe="")
    return f"[![LiveKit Agents status](https://img.shields.io/endpoint?url={endpoint})]({LK_URL}/i/{r['slug']}/)"


def _footer() -> str:
    merged = " and ".join(f'<a href="{u}">{n}</a>' for n, u in MERGED.items())
    return (
        f'<footer><p>Maintained by <a href="{AUTHOR_URL}">{AUTHOR}</a> ({BRAND}), with fixes merged into {merged}. '
        "An independent project, not affiliated with LiveKit.</p></footer>"
    )


def _nav(prefix: str) -> str:
    return (
        f'<p class="muted"><a href="{prefix}">Pipecat integrations</a> &middot; '
        f'<a href="{prefix}livekit/">LiveKit Agents plugins</a></p>'
    )


def _row(r: dict, version: str) -> str:
    sub = " &middot; ".join(x for x in (_e(r["kinds_text"]), _e(r.get("summary") or "")) if x)
    why = f'<p class="why">{_md_code(r["explain"])}</p>' if r["explain"] else ""
    return f"""
      <tr data-name="{_e(r["name"].lower())} {_e(r["kinds_text"].lower())} {_e((r.get("summary") or "").lower())}" data-ok="{"1" if r["status"] == "ok" else "0"}">
        <td><a class="name" href="i/{_e(r["slug"])}/">{_e(r["name"])}</a><div class="cat">{sub}</div>{why}</td>
        <td class="next" data-label="livekit-agents {_e(version)}">{_badge(r["status"])}</td>
        <td class="next" data-label="Latest release">{_e(r["version"])}<div class="cat">{_e(r["released"])}</div></td>
      </tr>"""


def _pr_row(pr: dict) -> str:
    label, tone = MERGE_STATE.get(pr["mergeable"], (pr["mergeable"].title(), "info"))
    if pr["draft"]:
        label, tone = "Draft", "info"
    reviewed = "Yes" if pr["team_reviewers"] else "Not yet"
    return f"""
      <tr data-name="{_e(pr["plugin"].lower())} {_e(pr["title"].lower())} {_e(pr["author"].lower())}" data-ok="1">
        <td><a class="name" href="{_e(pr["url"])}">#{pr["number"]} {_e(pr["plugin"])}</a><div class="cat">{_e(pr["title"])} &middot; by {_e(pr["author"])}</div></td>
        <td class="next" data-label="Waiting">{pr["days"]} days</td>
        <td class="next" data-label="State"><span class="badge {tone}">{_e(label)}</span></td>
        <td class="next" data-label="Reviewed by LiveKit">{reviewed}</td>
      </tr>"""


def _prs_section(prs: dict | None) -> str:
    if not prs or not prs["pull_requests"]:
        return ""
    items = prs["pull_requests"]
    total = len(items)
    conflicting = sum(p["mergeable"] == "CONFLICTING" for p in items)
    unreviewed = sum(not p["team_reviewers"] for p in items)
    median = round(statistics.median(p["days"] for p in items))
    body = "".join(_pr_row(p) for p in items)
    return f"""
  <h2 id="waiting">Plugins waiting to get into LiveKit Agents</h2>
  <p class="lede">Open pull requests that add a new plugin to <a href="https://github.com/livekit/agents">livekit/agents</a>, oldest first. Checked {_e(prs["checked_at"][:10])}.</p>
  <div class="stats">
    <div class="stat"><b>{total}</b><span>open plugin PRs</span></div>
    <div class="stat"><b>{median} days</b><span>median time open</span></div>
    <div class="stat"><b>{conflicting}</b><span>with merge conflicts</span></div>
    <div class="stat"><b>{unreviewed}</b><span>not yet reviewed by LiveKit's team</span></div>
  </div>
  <p>Most of these conflicts are in <code>uv.lock</code>, where one line (<code>provides-extras</code>) holds the names of all the extras, so two PRs that each add a name collide. Each LiveKit release also raises almost every version in the <code>livekit-agents</code> extras list. On 2 December 2026, 65 of 86 plugin PRs conflicted with <code>main</code>: 62 in <code>uv.lock</code> and 46 in the extras list, many in both. To fix it, merge <code>main</code>. In a <code>pyproject.toml</code> conflict, keep <code>main</code>'s lines and add back only your own, at <code>main</code>'s version in the extras list. Then run <code>git checkout upstream/main -- uv.lock &amp;&amp; uv lock</code>, where <code>upstream</code> is livekit/agents.</p>
  <table>
    <thead><tr><th>Pull request</th><th>Waiting</th><th>State</th><th>Reviewed by LiveKit</th></tr></thead>
    <tbody>{body}
    </tbody>
  </table>"""


def render(latest: dict, prs: dict | None, rs: list[dict]) -> str:
    version = latest["livekit_agents"]
    date = latest["checked_at"][:10]
    total = len(rs)
    working = sum(r["status"] == "ok" for r in rs)
    attention = total - working
    title = f"LiveKit Agents plugin status: which plugins work with livekit-agents {version}"
    description = (
        f"Checked every night: {total} LiveKit Agents plugins published outside the livekit/agents repository, "
        f"installed with livekit-agents {version}. {working} work, {attention} need attention. "
        "Plus every plugin PR waiting to be merged."
    )
    body = "".join(_row(r, version) for r in rs)
    contact = _contact()
    return f"""{_head(title, description, LK_URL + "/")}
<body>
<main>
  {_nav("../")}
  <h1>LiveKit Agents plugin status</h1>
  <p class="lede">LiveKit tests the plugins kept in its own repository. Everything else lives on PyPI with no one checking it. Every night, each LiveKit Agents plugin published outside <code>livekit/agents</code> is installed with the newest livekit-agents, loaded, and its STT, TTS, LLM and VAD classes are created. Last run {_e(date)}, livekit-agents {_e(version)}.</p>

  <div class="stats">
    <div class="stat"><b>{total}</b><span>plugins checked</span></div>
    <div class="stat"><b>{working}</b><span>work on {_e(version)}</span></div>
    <div class="stat"><b>{attention}</b><span>need attention</span></div>
  </div>

  <p class="muted"><a href="#waiting">Jump to the plugin PRs waiting on livekit/agents &darr;</a></p>

  <div class="tools">
    <input type="search" id="q" placeholder="Find a provider, e.g. Murf, TTS, avatar" aria-label="Filter plugins">
    <label class="toggle"><input type="checkbox" id="bad"> Only those needing attention</label>
  </div>

  <table>
    <thead><tr><th>Plugin</th><th>livekit-agents {_e(version)}</th><th>Latest release</th></tr></thead>
    <tbody id="rows">{body}
    </tbody>
  </table>
  {_prs_section(prs)}

  <h2>What this checks, and what it doesn't</h2>
  <p>The list comes from PyPI: every project that depends on <code>livekit-agents</code>, minus LiveKit's own packages. Each plugin's latest release is installed with the newest livekit-agents, every module it ships is imported, and every STT, TTS, LLM, realtime and VAD class it defines is checked for the methods livekit-agents requires. A release that pins an older livekit-agents is tried again with the pin lifted, to tell a version range that only needs widening from code that really broke. No API keys are used, so "Works" means it loads and its classes can be created, not that it was tested on a live call. The code and raw results are <a href="https://github.com/Rehansanjay/pipecat-plugin-health">on GitHub</a>.</p>

  <div class="cards">
    <div class="card">
      <h3>Is your plugin on this list?</h3>
      <p>I'm Rehan, and I work as {BRAND}. I fix and maintain LiveKit and Pipecat plugins: bring a broken one up to date, keep a waiting PR mergeable, and keep it working as each release lands.</p>
      {_offer()}
      {contact}
    </div>
  </div>

  {_footer()}
</main>
<script>
const q = document.getElementById('q'), bad = document.getElementById('bad');
function filter() {{
  const t = q.value.trim().toLowerCase();
  for (const tr of document.querySelectorAll('#rows tr')) {{
    const hit = !t || tr.dataset.name.includes(t);
    tr.hidden = !hit || (bad.checked && tr.dataset.ok === '1');
  }}
}}
q.addEventListener('input', filter); bad.addEventListener('change', filter);
</script>
</body>
</html>
"""


def render_plugin(r: dict, latest: dict, prs: dict | None) -> str:
    version = latest["livekit_agents"]
    date = latest["checked_at"][:10]
    label = LABEL.get(r["status"], (r["status"], "info"))[0]
    label = label[0].lower() + label[1:]
    if r["status"] == "ok":
        title = f"{r['name']} on livekit-agents {version}: works"
        description = (
            f"{r['name']} installs, loads and creates its classes with livekit-agents {version}. Checked every night."
        )
    else:
        detail = title_detail(r)
        title = f"{r['name']} on livekit-agents {version}: {label}" + (f" ({detail})" if detail else "")
        description = (
            f"{r['explain'] or label} Checked {date} against livekit-agents {version}; the full error and what to do."
        )

    parts = [f"<p>{_md_code(r['explain'])}</p>" if r["explain"] else ""]
    if r["status"] != "ok" and r.get("reason"):
        parts.append(f"<h2>Error from the check</h2><pre><code>{_e(r['reason'])}</code></pre>")
    if r.get("pin_reason"):
        parts.append(f"<h2>With the version pin lifted</h2><pre><code>{_e(r['pin_reason'])}</code></pre>")
    waiting = [p for p in (prs or {}).get("pull_requests", []) if slugify(p["plugin"]) == r["slug"]]
    if waiting:
        links = "".join(f'<li><a href="{_e(p["url"])}">#{p["number"]}</a>, open {p["days"]} days</li>' for p in waiting)
        parts.append(f"<h2>Waiting to be merged into livekit/agents</h2><ul>{links}</ul>")

    summary = (r.get("summary") or "").strip()
    if summary:
        summary = (summary if summary.endswith((".", "!", "?")) else summary + ".") + " "
    if "probe" in r:
        provides = r["kinds_text"] or "no STT, TTS, LLM or VAD classes"
    else:
        provides = "not known: it couldn't be installed, so it wasn't loaded"
    links = [f'<a href="https://pypi.org/project/{_e(r["name"])}/">PyPI</a>']
    links += [f'<a href="{_e(u)}">{_e(k)}</a>' for k, u in list((r.get("links") or {}).items())[:3]]
    badge_img = (
        f"https://img.shields.io/endpoint?url={urllib.parse.quote(LK_URL + '/badge/' + r['slug'] + '.json', safe='')}"
    )

    return f"""{_head(title, description, f"{LK_URL}/i/{r['slug']}/")}
<body>
<main>
  <a class="crumb" href="../../">&larr; All LiveKit Agents plugins</a>
  <h1>{_e(r["name"])} and livekit-agents {_e(version)}</h1>
  <p class="lede">{_e(summary)}Checked {_e(date)}.</p>

  <div class="facts">
    <div class="fact"><span>livekit-agents {_e(version)}</span>{_badge(r["status"])}</div>
    <div class="fact"><span>Latest release</span>{_e(r["version"])}, {_e(r["released"])}</div>
    <div class="fact"><span>Declares</span><code>{_e(r["requirement"])}</code></div>
    <div class="fact"><span>Provides</span>{_e(provides)}</div>
  </div>

  {"".join(parts)}
  <p>{" &middot; ".join(links)}</p>

  <h2>Status badge for your README</h2>
  <p><img src="{_e(badge_img)}" alt="LiveKit Agents status for {_e(r["name"])}"></p>
  <p>It updates every night with this check. Paste this into the README:</p>
  <pre><code>{_e(badge_markdown(r))}</code></pre>

  <div class="cards">
    <div class="card">
      <h3>Maintain {_e(r["name"])}?</h3>
      <p>I'm Rehan, and I work as {BRAND}. I fix and maintain LiveKit and Pipecat plugins: bring one up to date, keep its PR mergeable, and keep it working as each release lands.</p>
      {_offer()}
      {_contact()}
    </div>
  </div>

  {_footer()}
</main>
</body>
</html>
"""


def _add_to_sitemap(urls: list[str], date: str) -> None:
    path = OUT / "sitemap.xml"
    text = (
        path.read_text(encoding="utf-8")
        if path.exists()
        else (
            '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>\n'
        )
    )
    text = re.sub(r"<url><loc>[^<]*/livekit/[^<]*</loc>.*?</url>", "", text)  # rebuilds stay idempotent
    entries = "".join(f"<url><loc>{_e(u)}</loc><lastmod>{date}</lastmod></url>" for u in urls)
    path.write_text(text.replace("</urlset>", entries + "</urlset>"), encoding="utf-8")


def build(latest: dict, prs: dict | None, out: Path = LK_OUT) -> list[dict]:
    rs = rows(latest)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(render(latest, prs, rs), encoding="utf-8")
    (out / "badge").mkdir(exist_ok=True)
    for r in rs:
        page = out / "i" / r["slug"]
        page.mkdir(parents=True, exist_ok=True)
        (page / "index.html").write_text(render_plugin(r, latest, prs), encoding="utf-8")
        (out / "badge" / f"{r['slug']}.json").write_text(
            json.dumps(badge_json(r, latest["livekit_agents"])), encoding="utf-8"
        )
    if out == LK_OUT:
        _add_to_sitemap([f"{LK_URL}/"] + [f"{LK_URL}/i/{r['slug']}/" for r in rs], latest["checked_at"][:10])
    return rs


def main() -> None:
    latest = _load("livekit-latest")
    if not latest:
        raise SystemExit("results/livekit-latest.json missing: run python -m health.lk_run first")
    rs = build(latest, _load("livekit-prs"))
    print(f"{LK_OUT} written: index, {len(rs)} plugin pages, {len(rs)} badges")


if __name__ == "__main__":
    main()
