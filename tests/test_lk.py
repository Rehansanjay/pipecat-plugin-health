from health.lk_run import BROKEN, GATED, OK, PARTIAL, PINNED, UNINSTALLABLE, classify, install_failure
from health.lk_sources import canon, livekit_requirement

UV_PIN = """  × No solution found when resolving dependencies:
  ╰─▶ Because livekit-plugins-aliyun==1.8.13 depends on livekit-agents>=1.8.13,<1.9 and you require
      livekit-agents==1.9.0, we can conclude that your requirements and livekit-plugins-aliyun==1.8.13
      are incompatible.
      And because you require livekit-plugins-aliyun==1.8.13, we can conclude that your requirements
      are unsatisfiable.
"""


def _probe(**kw) -> dict:
    base = {"top_level_errors": [], "abstract_classes": [], "submodule_errors": [], "kinds": ["TTS"]}
    return {**base, **kw}


def test_a_livekit_version_range_is_a_pin_with_the_range_named():
    status, reason = install_failure(UV_PIN)
    assert status == PINNED
    assert reason == "requires livekit-agents>=1.8.13,<1.9"


def test_a_pin_with_extras_keeps_them():
    text = UV_PIN.replace("livekit-agents>=1.8.13,<1.9", "livekit-agents[codecs]==1.2.9")
    assert install_failure(text) == (PINNED, "requires livekit-agents[codecs]==1.2.9")


def test_an_unrelated_install_failure_is_uninstallable():
    status, _ = install_failure("error: Failed to build `pyaudio==0.2.14`\n  hint: portaudio.h not found")
    assert status == UNINSTALLABLE


def test_a_clean_probe_is_ok():
    assert classify(_probe()) == (OK, "")


def test_a_missing_dependency_on_import_is_broken(monkeypatch):
    monkeypatch.setattr("health.lk_run._on_pypi", lambda name: True)
    err = {"module": "livekit.plugins.aliyun", "type": "ModuleNotFoundError", "message": "No module named 'httpx'"}
    status, reason = classify(_probe(top_level_errors=[err]))
    assert status == BROKEN
    assert "httpx" in reason


def test_an_unpublished_vendor_sdk_is_gated(monkeypatch):
    monkeypatch.setattr("health.lk_run._on_pypi", lambda name: False)
    err = {"module": "livekit.plugins.x", "type": "ModuleNotFoundError", "message": "No module named 'x_sdk'"}
    assert classify(_probe(top_level_errors=[err]))[0] == GATED


def test_a_class_missing_a_new_abstract_method_is_broken():
    status, reason = classify(_probe(abstract_classes=[{"class": "livekit.plugins.x.TTS", "missing": ["stream"]}]))
    assert status == BROKEN
    assert reason.endswith("missing: stream")


def test_a_submodule_failing_on_livekit_is_partial_but_on_an_optional_package_is_not():
    on_livekit = {"module": "m.a", "type": "ImportError", "message": "cannot import name 'X' from 'livekit.agents.llm'"}
    optional = {"module": "m.b", "type": "ModuleNotFoundError", "message": "No module named 'langchain'"}
    assert classify(_probe(submodule_errors=[on_livekit]))[0] == PARTIAL
    assert classify(_probe(submodule_errors=[optional]))[0] == OK


def test_only_an_unconditional_livekit_agents_requirement_counts():
    assert livekit_requirement(["livekit-agents[codecs]>=1.8,<2", "httpx"]) == "livekit-agents[codecs]>=1.8,<2"
    assert livekit_requirement(["livekit_agents ~=1.8"]) == "livekit_agents ~=1.8"
    assert livekit_requirement(["livekit-agents>=1.0; extra == 'agents'"]) is None
    assert livekit_requirement(["livekit-agents-adapter"]) is None
    assert livekit_requirement(None) is None


def test_names_are_compared_after_normalising():
    assert canon("Livekit_Plugins.Voxist") == "livekit-plugins-voxist"
