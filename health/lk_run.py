"""Check every LiveKit Agents integration published outside livekit/agents.

    python -m health.lk_run                      # all of them, against the newest livekit-agents
    python -m health.lk_run --only livekit-plugins-voxist livekit-murf

Each integration gets a fresh virtualenv with the newest livekit-agents and its own
latest release, then lk_probe.py imports it and checks its classes. Results go to
results/livekit-latest.json, changes since the last run to results/livekit-latest-changes.md.

The verdicts are the Pipecat ones, read for LiveKit:
  ok            installs, imports, and every STT/TTS/LLM/VAD class can be created
  pinned        its release requires an older livekit-agents, so it can't be installed next
                to the newest; checked again with the pin lifted, to tell a tight version
                range ("compatible") from a real API break ("incompatible")
  broken        installs, but fails to import or a class misses a method livekit-agents requires
  partial       loads, but one of its modules fails because of livekit-agents
  gated         needs an SDK the vendor doesn't publish on PyPI
  uninstallable its release can't be installed at all, for a reason other than livekit-agents
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from health.lk_sources import Integration, discover, metadata
from health.run import _LOCAL_PATH, _get_json, _on_pypi, _run, _venv_python

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
PROBE = Path(__file__).resolve().parent / "lk_probe.py"
OUT_NAME = "livekit-latest"

OK, PARTIAL, BROKEN, PINNED, UNINSTALLABLE, GATED = "ok", "partial", "broken", "pinned", "uninstallable", "gated"
ORDER = {BROKEN: 0, PINNED: 1, UNINSTALLABLE: 2, PARTIAL: 3, GATED: 4, OK: 5}

_PIN = re.compile(r"depends? on (livekit-agents(?:\[[^\]]*\])?[<>=!~][^\s,]*(?:,\s?[<>=!~][^\s,]*)*)")


def latest_livekit() -> str:
    return _get_json("https://pypi.org/pypi/livekit-agents/json")["info"]["version"]


def install_failure(stderr: str) -> tuple[str, str]:
    """(status, one-line reason) for a failed ``uv pip install``."""
    text = stderr.strip()
    lines = [ln for ln in text.splitlines() if ln.strip()]
    reason = next((ln.strip() for ln in lines if "Because" in ln or "because" in ln), lines[-1] if lines else "")
    reason = re.sub(r"^[^A-Za-z]*", "", reason)
    reason = re.sub(r"^(?:(?:hint|cause|error):\s*)+", "", reason, flags=re.I)
    reason = _LOCAL_PATH.sub("<checkout>", reason)
    if "livekit-agents" in text and ("No solution found" in text or "unsatisfiable" in text):
        pins = _PIN.findall(text)
        if pins:
            return PINNED, "requires " + "; ".join(dict.fromkeys(p.rstrip(".") for p in pins))
        return PINNED, reason
    return UNINSTALLABLE, reason


def involves_livekit(error: dict) -> bool:
    """True when an import fails because of livekit itself, not a missing optional package."""
    return re.search(r"'livekit(?:\.[\w.]+)?'", error["message"]) is not None


def _gating_module(message: str) -> str | None:
    m = re.search(r"No module named '([A-Za-z_]\w*)'", message)
    if not m or m.group(1).startswith("livekit"):
        return None
    return m.group(1) if _on_pypi(m.group(1)) is False else None


def classify(probe: dict) -> tuple[str, str]:
    if probe["top_level_errors"]:
        e = probe["top_level_errors"][0]
        gating = _gating_module(e["message"])
        if gating:
            return GATED, f"needs {gating}, which is not published on PyPI"
        return BROKEN, f"import {e['module']}: {e['type']}: {e['message']}"
    if probe["abstract_classes"]:
        a = probe["abstract_classes"][0]
        return BROKEN, f"{a['class']} cannot be created, missing: {', '.join(a['missing'])}"
    livekit_errors = [e for e in probe["submodule_errors"] if involves_livekit(e)]
    if livekit_errors:
        e = livekit_errors[0]
        return PARTIAL, f"import {e['module']}: {e['type']}: {e['message']}"
    return OK, ""


def _probe(venv: Path, out: Path, project: str) -> dict:
    _run([str(_venv_python(venv)), str(PROBE), str(out), project], 300)
    return json.loads(out.read_text(encoding="utf-8"))


def _install_cmd(uv: str, venv: Path) -> list[str]:
    # CPU-only PyTorch: several plugins pull it in, and the GPU builds are gigabytes.
    return [uv, "pip", "install", "--torch-backend", "cpu", "--python", str(_venv_python(venv))]


def behind_the_pin(item: Integration, livekit_req: str, uv: str, python: str, venv: Path, out: Path) -> dict:
    """Would the code work on this livekit-agents if its version range allowed it?

    The same question the Pipecat check asks: a pin that only needs widening and a
    pin that hides a real break look identical from the failed install.
    """
    install = _install_cmd(uv, venv)
    overrides = venv / "livekit-override.txt"
    overrides.write_text(livekit_req + "\n", encoding="utf-8")
    spec = f"{item.name}=={item.version}"
    proc = _run([*install, "--overrides", str(overrides), livekit_req, spec], 900)
    if proc.returncode != 0:
        return {"pin": "unknown", "pin_reason": "would not install even with the livekit-agents pin lifted"}
    try:
        probe = _probe(venv, out, item.name)
    except (subprocess.TimeoutExpired, OSError, ValueError) as exc:
        return {"pin": "unknown", "pin_reason": f"probe produced no result: {exc}"}
    status, why = classify(probe)
    if status == OK:
        return {"pin": "compatible", "pin_reason": "imports and creates its classes; only the version range blocks it"}
    if status == BROKEN and (probe["abstract_classes"] or any(involves_livekit(e) for e in probe["top_level_errors"])):
        return {"pin": "incompatible", "pin_reason": why}
    return {"pin": "unknown", "pin_reason": f"could not tell: {why}"}


def check(item: Integration, livekit_req: str, uv: str, python: str, workdir: Path) -> dict:
    started = time.monotonic()
    venv = Path(tempfile.mkdtemp(prefix="lk-", dir=workdir))
    out = venv / "probe.json"
    entry: dict = item.to_dict()
    try:
        _run([uv, "venv", str(venv), "--python", python, "--quiet", "--allow-existing"], 300)
        proc = _run([*_install_cmd(uv, venv), livekit_req, f"{item.name}=={item.version}"], 900)
        if proc.returncode != 0:
            status, reason = install_failure(proc.stderr)
            entry.update(status=status, reason=reason)
            if status == PINNED:
                shutil.rmtree(venv, ignore_errors=True)
                _run([uv, "venv", str(venv), "--python", python, "--quiet", "--allow-existing"], 300)
                entry.update(behind_the_pin(item, livekit_req, uv, python, venv, out))
            return entry
        try:
            probe = _probe(venv, out, item.name)
        except subprocess.TimeoutExpired:
            entry.update(status=BROKEN, reason="importing it hung for 5 minutes")
            return entry
        except (OSError, ValueError) as exc:
            entry.update(status=BROKEN, reason=f"probe produced no result: {exc}")
            return entry
        entry["probe"] = probe
        entry["kinds"] = probe["kinds"]
        status, reason = classify(probe)
        entry.update(status=status, reason=reason)
        return entry
    except subprocess.TimeoutExpired:
        entry.update(status=UNINSTALLABLE, reason="install timed out")
        return entry
    finally:
        entry["seconds"] = round(time.monotonic() - started, 1)
        shutil.rmtree(venv, ignore_errors=True)


def changes(previous: dict | None, current: dict) -> list[str]:
    if not previous:
        return []
    before = {p["name"].lower(): p for p in previous.get("plugins", [])}
    lines = []
    for p in current["plugins"]:
        old = before.get(p["name"].lower())
        if old is None:
            lines.append(f"- **{p['name']}** is new on PyPI: {p['status']}")
        elif old["status"] != p["status"]:
            lines.append(
                f"- **{p['name']}**: {old['status']} → {p['status']}" + (f" ({p['reason']})" if p["reason"] else "")
            )
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--only", nargs="*", help="PyPI project names to check (default: all)")
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    uv = shutil.which("uv") or str(Path(sys.executable).parent / ("uv.exe" if sys.platform == "win32" else "uv"))
    if not Path(args.python).exists():
        # A version such as "3.12": let uv find (or fetch) that interpreter.
        found = _run([uv, "python", "find", args.python], 60)
        if found.returncode != 0:
            _run([uv, "python", "install", args.python], 600)
            found = _run([uv, "python", "find", args.python], 60)
        args.python = found.stdout.strip()
    version = latest_livekit()
    livekit_req = f"livekit-agents=={version}"
    if args.only:
        items = [i for i in (metadata(n) for n in args.only) if i]
    else:
        items = discover()
    print(f"livekit-agents {version}: checking {len(items)} integrations with {args.workers} workers")

    RESULTS.mkdir(exist_ok=True)
    workdir = Path(tempfile.mkdtemp(prefix="livekit-plugin-health-"))
    started = time.monotonic()
    entries = []
    try:
        with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(check, i, livekit_req, uv, args.python, workdir) for i in items]
            for fut in cf.as_completed(futures):
                e = fut.result()
                entries.append(e)
                print(f"  {e['status']:<13} {e['name']:<36} {e['seconds']:>6}s  {e['reason'][:100]}", flush=True)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    entries.sort(key=lambda e: (ORDER[e["status"]], e["name"].lower()))
    py_version = _run([args.python, "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"], 60)
    result = {
        "target": "latest",
        "livekit_agents": version,
        "checked_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "python": py_version.stdout.strip(),
        "seconds": round(time.monotonic() - started),
        "plugins": entries,
    }

    out = RESULTS / f"{OUT_NAME}.json"
    previous = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if args.only and previous is None:
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        diff = []
    elif args.only:
        if previous and previous["livekit_agents"] == version:
            fresh = {e["name"].lower() for e in entries}
            previous["plugins"] = [p for p in previous["plugins"] if p["name"].lower() not in fresh] + entries
            previous["plugins"].sort(key=lambda e: (ORDER[e["status"]], e["name"].lower()))
            out.write_text(json.dumps(previous, indent=2) + "\n", encoding="utf-8")
            print(f"updated {len(fresh)} rows in {out.name}")
        diff = []
    else:
        diff = changes(previous, result)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        (RESULTS / f"{OUT_NAME}-changes.md").write_text("\n".join(diff) + ("\n" if diff else ""), encoding="utf-8")

    counts = {s: sum(e["status"] == s for e in entries) for s in ORDER}
    print(f"done in {result['seconds']}s: " + ", ".join(f"{n} {s}" for s, n in counts.items() if n))
    for line in diff:
        print("CHANGE", line)


if __name__ == "__main__":
    main()
