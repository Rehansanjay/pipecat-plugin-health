import abc
import functools

import pytest

from health.probe import installed_modules, signature_mismatch, unfinished_classes


class FakeDist:
    def __init__(self, files):
        self.files = files


def test_regular_package():
    dist = FakeDist(["pipecat_anam/__init__.py", "pipecat_anam/transport.py", "pipecat_anam-0.1.0.dist-info/RECORD"])
    assert installed_modules(dist) == (["pipecat_anam"], ["pipecat_anam.transport"])


def test_namespace_package_without_init_is_rooted_at_the_package():
    # A failing optional module must not be mistaken for the plugin failing to import.
    dist = FakeDist(["pipecat_bey/transport.py", "pipecat_bey/utils.py"])
    assert installed_modules(dist) == (["pipecat_bey"], ["pipecat_bey.transport", "pipecat_bey.utils"])


def test_plugin_installed_into_pipecats_namespace_only_checks_its_own_files():
    dist = FakeDist(["pipecat/services/pinch/__init__.py", "pipecat/services/pinch/translate.py"])
    assert installed_modules(dist) == (["pipecat.services.pinch"], ["pipecat.services.pinch.translate"])


def test_tests_and_examples_are_skipped():
    dist = FakeDist(["finch.py", "tests/test_x.py", "finchpkg/__init__.py", "finchpkg/examples/demo.py"])
    assert installed_modules(dist) == (["finch", "finchpkg"], [])


class Base:
    async def run_tts(self, text: str, context_id: str): ...


def _traced(func):
    @functools.wraps(func)
    async def wrapper(self, *args, **kwargs):
        return await func(self, *args, **kwargs)

    return wrapper


class MissingArgument(Base):
    async def run_tts(self, text: str): ...


class TracedMissingArgument(Base):
    @_traced
    async def run_tts(self, text: str): ...


class ExtraRequired(Base):
    async def run_tts(self, text: str, context_id: str, voice: str): ...


class Renamed(Base):
    async def run_tts(self, prompt, ctx, *, voice=None): ...


class Variadic(Base):
    async def run_tts(self, *args, **kwargs): ...


class Optional(Base):
    async def run_tts(self, text: str, context_id: str | None = None): ...


class Inherits(Base):
    pass


@pytest.mark.parametrize("cls", [MissingArgument, TracedMissingArgument, ExtraRequired])
def test_method_pipecat_cannot_call_is_reported(cls):
    found = signature_mismatch(cls, Base, "run_tts")
    assert found["method"] == "run_tts"
    assert found["passed"] == ["text", "context_id"]


@pytest.mark.parametrize("cls", [Renamed, Variadic, Optional, Inherits])
def test_method_pipecat_can_call_is_not_reported(cls):
    assert signature_mismatch(cls, Base, "run_tts") is None


class _SharedTTSBase(abc.ABC):
    @abc.abstractmethod
    async def run_tts(self, text, context_id): ...


class FinishedTTS(_SharedTTSBase):
    async def run_tts(self, text, context_id): ...


class UnfinishedTTS(_SharedTTSBase):
    pass


def _names(classes):
    return [c["class"].rsplit(".", 1)[-1] for c in unfinished_classes(classes)]


def test_a_shared_base_that_a_service_completes_is_not_a_fault():
    # pipecat-zonos3 was reported broken for its _Zonos3TTSBase.
    assert _names({_SharedTTSBase, FinishedTTS}) == []


def test_a_service_missing_a_method_is_still_reported():
    assert _names({_SharedTTSBase, FinishedTTS, UnfinishedTTS}) == ["UnfinishedTTS"]


def test_a_base_that_nothing_completes_is_still_reported():
    assert _names({_SharedTTSBase, UnfinishedTTS}) == ["UnfinishedTTS", "_SharedTTSBase"]
    assert unfinished_classes({UnfinishedTTS})[0]["missing"] == ["run_tts"]
