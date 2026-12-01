"""Find the LiveKit Agents integrations published outside the livekit/agents repository.

LiveKit has no list of community plugins: a vendor publishes ``livekit-plugins-<name>``
(or ``<name>-livekit``) on PyPI and that is the only record. So the list is built from
PyPI itself:

1. Every project on PyPI whose name contains "livekit" (PyPI's simple index, one request).
2. Minus LiveKit's own packages: the core libraries, and every plugin that lives in
   livekit/agents' ``livekit-plugins/`` folder (those are released together with
   livekit-agents and tested in its CI).
3. Kept only when the package actually depends on ``livekit-agents`` (not just in an
   extra): a name alone says nothing, and a dozen "livekit-*" projects are unrelated
   clients, servers or placeholders.
"""

from __future__ import annotations

import concurrent.futures as cf
import json
import re
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field

from health.sources import github_api

SIMPLE_INDEX = "https://pypi.org/simple/"
# The libraries LiveKit itself publishes; never "integrations".
CORE = {
    "livekit",
    "livekit-agents",
    "livekit-api",
    "livekit-protocol",
    "livekit-rtc",
    "livekit-server-sdk",
    "livekit-blingfire",
    "livekit-durable",
}
_LIVEKIT_AGENTS = re.compile(r"^livekit[-_.]agents(?=[\s\[<>=!~;(]|$)", re.I)


def canon(name: str) -> str:
    """PEP 503 normalisation: Livekit_Plugins.X and livekit-plugins-x compare equal."""
    return re.sub(r"[-_.]+", "-", name).lower()


@dataclass
class Integration:
    name: str
    version: str
    summary: str
    requirement: str  # the livekit-agents requirement the release declares
    released: str  # date of the newest upload, YYYY-MM-DD
    links: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def _get_json(url: str, accept: str | None = None):
    headers = {"User-Agent": "plugin-health (+https://github.com/Rehansanjay/pipecat-plugin-health)"}
    if accept:
        headers["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as resp:
        return json.load(resp)


def pypi_names() -> list[str]:
    """Every PyPI project whose name mentions livekit."""
    index = _get_json(SIMPLE_INDEX, accept="application/vnd.pypi.simple.v1+json")
    return sorted({p["name"] for p in index["projects"] if "livekit" in p["name"].lower()})


def official_plugins() -> set[str]:
    """Package names of the plugins kept inside livekit/agents."""
    entries = github_api("https://api.github.com/repos/livekit/agents/contents/livekit-plugins?per_page=200")
    return {canon(e["name"]) for e in entries if e.get("type") == "dir"}


def livekit_requirement(requires_dist: list[str] | None) -> str | None:
    """The unconditional livekit-agents requirement, or None when there isn't one."""
    for req in requires_dist or []:
        if _LIVEKIT_AGENTS.match(req.strip()) and "extra ==" not in req and 'extra=="' not in req:
            return req.split(";")[0].strip()
    return None


def _links(info: dict) -> dict[str, str]:
    links = {k: v for k, v in (info.get("project_urls") or {}).items() if isinstance(v, str) and v.startswith("http")}
    if info.get("home_page", "") and str(info["home_page"]).startswith("http"):
        links.setdefault("Homepage", info["home_page"])
    return links


def metadata(name: str) -> Integration | None:
    """The newest release of a project, if it is a LiveKit Agents integration."""
    try:
        data = _get_json(f"https://pypi.org/pypi/{name}/json")
    except (urllib.error.URLError, OSError, ValueError):
        return None
    info = data["info"]
    requirement = livekit_requirement(info.get("requires_dist"))
    if not requirement:
        return None
    releases = data.get("releases", {}).values()
    uploads = [f["upload_time"][:10] for files in releases for f in files if not f.get("yanked")]
    if not uploads:
        return None
    return Integration(
        name=info["name"],
        version=info["version"],
        summary=(info.get("summary") or "").strip()[:200],
        requirement=requirement,
        released=max(uploads),
        links=_links(info),
    )


def discover(workers: int = 16) -> list[Integration]:
    skip = CORE | official_plugins()
    names = [n for n in pypi_names() if canon(n) not in skip]
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        found = [i for i in pool.map(metadata, names) if i]
    return sorted(found, key=lambda i: canon(i.name))
