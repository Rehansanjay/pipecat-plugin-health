"""Runs inside an integration's own virtualenv and reports whether it loads with LiveKit Agents.

Usage: python lk_probe.py <output.json> <project name>

The same two checks as probe.py, for LiveKit:

1. Import: every top-level package the integration installs, then each submodule.
2. Abstract classes: every STT, TTS, LLM, realtime model, VAD or stream class it
   defines must implement all the abstract methods its livekit-agents base declares.
   When livekit-agents adds one, the plugin breaks the moment it is created.

Standard library only (plus livekit-agents), and the result file is always written.
Run by path, so probe.py next to it is importable for the shared helpers.
"""

from __future__ import annotations

import importlib
import importlib.metadata as md
import inspect
import json
import re
import sys
import warnings

from probe import _canon, _error, installed_modules

# (module, class, label): the bases a plugin implements. Missing ones are skipped, so
# the probe still runs on older and newer livekit-agents.
BASES = [
    ("livekit.agents.stt", "STT", "STT"),
    ("livekit.agents.stt", "SpeechStream", "STT"),
    ("livekit.agents.tts", "TTS", "TTS"),
    ("livekit.agents.tts", "ChunkedStream", "TTS"),
    ("livekit.agents.tts", "SynthesizeStream", "TTS"),
    ("livekit.agents.llm", "LLM", "LLM"),
    ("livekit.agents.llm", "LLMStream", "LLM"),
    ("livekit.agents.llm", "RealtimeModel", "Realtime"),
    ("livekit.agents.llm", "RealtimeSession", "Realtime"),
    ("livekit.agents.vad", "VAD", "VAD"),
    ("livekit.agents.vad", "VADStream", "VAD"),
]


def _bases() -> list[tuple[type, str]]:
    found = []
    for module, name, label in BASES:
        try:
            cls = getattr(importlib.import_module(module), name)
        except Exception:  # noqa: BLE001
            continue
        if inspect.isclass(cls):
            found.append((cls, label))
    return found


def main(out_path: str, project: str) -> None:
    warnings.filterwarnings("ignore")
    result: dict = {
        "livekit_agents": None,
        "distribution": None,
        "packages": [],
        "top_level_errors": [],
        "submodule_errors": [],
        "kinds": [],
        "classes": [],
        "abstract_classes": [],
    }
    try:
        result["livekit_agents"] = md.version("livekit-agents")
        dist = next((d for d in md.distributions() if _canon(d.metadata["Name"] or "") == _canon(project)), None)
        if dist is None:
            raise RuntimeError(f"{project} is not installed")
        result["distribution"] = f"{dist.metadata['Name']}=={dist.version}"

        roots, submodules = installed_modules(dist, host="livekit")
        result["packages"] = roots
        modules, imported_roots = [], []
        for name in roots:
            try:
                modules.append(importlib.import_module(name))
                imported_roots.append(name)
            except BaseException as exc:  # noqa: BLE001 - a plugin can raise anything on import
                result["top_level_errors"].append(_error(name, exc))
        for name in submodules:
            if not any(name.startswith(root + ".") for root in imported_roots):
                continue
            try:
                modules.append(importlib.import_module(name))
            except BaseException as exc:  # noqa: BLE001
                result["submodule_errors"].append(_error(name, exc))

        bases = _bases()
        kinds, seen = set(), set()
        for mod in modules:
            for obj in vars(mod).values():
                if not (inspect.isclass(obj) and obj.__module__ == mod.__name__) or obj in seen:
                    continue
                labels = [label for base, label in bases if issubclass(obj, base) and obj is not base]
                if not labels:
                    continue
                seen.add(obj)
                qual = f"{obj.__module__}.{obj.__qualname__}"
                result["classes"].append(qual)
                kinds.update(labels)
                # Classes named Base*/Abstract* (or private) are meant to be subclassed.
                if inspect.isabstract(obj) and not re.match(r"_*(Base|Abstract)", obj.__name__):
                    result["abstract_classes"].append({"class": qual, "missing": sorted(obj.__abstractmethods__)})
        result["kinds"] = sorted(kinds)
    except BaseException as exc:  # noqa: BLE001
        result["top_level_errors"].append(_error("<probe>", exc))

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
