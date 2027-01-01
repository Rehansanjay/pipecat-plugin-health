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

## Status

- **pipecat-ai 1.19.0** (2027-01-01): 109 works, 9 broken, 9 needs older pipecat, 3 can't install, 1 needs a licensed SDK
- **pipecat-ai main@efd3772d3** (2027-01-01): 109 works, 9 broken, 9 needs older pipecat, 3 can't install, 1 needs a licensed SDK

| Plugin | Category | pipecat 1.19.0 | pipecat main@efd3772d3 | Why |
|---|---|---|---|---|
| [AwaazAI](https://docs.pipecat.ai/api-reference/server/services/serializers/awaazai) | Serializers | ❌ broken | ❌ broken | import pipecat_awaazai: ImportError: cannot import name 'StartInterruptionFrame' from 'pipecat.frames.frames' |
| [FIRE RED VAD](https://docs.pipecat.ai/api-reference/server/services/vad/fire-vad) | VAD | ❌ broken | ❌ broken | import pipecat_firered_vad: ModuleNotFoundError: FireRedVAD is not installed. |
| [Replicate](https://docs.pipecat.ai/api-reference/server/services/image-generation/replicate) | Image Generation | ❌ broken | ❌ broken | import pipecat_replicate: ImportError: cannot import name '_NotGiven' from 'pipecat.services.settings' |
| [Rumik AI](https://docs.pipecat.ai/api-reference/server/services/tts/rumik) | Text-to-Speech | ❌ broken | ❌ broken | import pipecat_rumik: ImportError: cannot import name '_NotGiven' from 'pipecat.services.settings' |
| [SonexLabs](https://docs.pipecat.ai/api-reference/server/services/tts/sonex) | Text-to-Speech | ❌ broken | ❌ broken | import pipecat_sonex: ImportError: cannot import name '_NotGiven' from 'pipecat.services.settings' |
| [Supertonic](https://docs.pipecat.ai/api-reference/server/services/tts/supertonic) | Text-to-Speech | ❌ broken | ❌ broken | import pipecat_supertonic: ImportError: cannot import name '_NotGiven' from 'pipecat.services.settings' |
| [Typecast](https://docs.pipecat.ai/api-reference/server/services/tts/typecast) | Text-to-Speech | ❌ broken | ❌ broken | pipecat_typecast.tts.TypecastTTSService.run_tts(text) fails when pipecat calls it with (text, context_id) |
| [Uplift AI](https://docs.pipecat.ai/api-reference/server/services/tts/upliftai) | Text-to-Speech | ❌ broken | ❌ broken | pipecat_upliftai.tts.UpliftHttpTTSService.run_tts(text) fails when pipecat calls it with (text, context_id) |
| [Voice.ai](https://docs.pipecat.ai/api-reference/server/services/tts/voiceai) | Text-to-Speech | ❌ broken | ❌ broken | pipecat_voice_ai.tts.VoiceAiTTSService.run_tts(text) fails when pipecat calls it with (text, context_id) |
| [Asterisk](https://docs.pipecat.ai/api-reference/server/services/serializers/asterisk) | Serializers | 📌 needs older pipecat | 📌 needs older pipecat | 0.1.6 pins pipecat-ai>=1.1.0,<1.19; installing it gives the older 0.1.4 instead — but it imports and constructs on this pipecat; only the pin blocks it |
| [Beyond Presence](https://docs.pipecat.ai/api-reference/server/services/transport/beyond-presence) | Transports | 📌 needs older pipecat | 📌 needs older pipecat | 0.0.4 pins pipecat-ai[daily]==0.0.97; installing it gives the older 0.0.1 instead |
| [Boson Higgs Realtime](https://docs.pipecat.ai/api-reference/server/services/s2s/boson) | Realtime LLM, Text-to-Speech | 📌 needs older pipecat | 📌 needs older pipecat | 0.3.1 pins pipecat-ai>=1.4.0,<1.19; installing it gives the older 0.1.3 instead — but it imports and constructs on this pipecat; only the pin blocks it |
| [Giggy](https://docs.pipecat.ai/api-reference/server/services/stt/giggy) | Speech-to-Text | 📌 needs older pipecat | 📌 needs older pipecat | pins pipecat-ai[silero]==1.12.0; pipecat-ai==1.12.0; pipecat-ai==1.12.0. — but it imports and constructs on this pipecat; only the pin blocks it |
| [Giggy](https://docs.pipecat.ai/api-reference/server/services/tts/giggy) | Text-to-Speech | 📌 needs older pipecat | 📌 needs older pipecat | pins pipecat-ai[silero]==1.12.0; pipecat-ai==1.12.0; pipecat-ai==1.12.0. — but it imports and constructs on this pipecat; only the pin blocks it |
| [Maya](https://docs.pipecat.ai/api-reference/server/services/tts/maya) | Text-to-Speech | 📌 needs older pipecat | 📌 needs older pipecat | pins pipecat-ai==1.8.1; pipecat-ai==1.8.1. — but it imports and constructs on this pipecat; only the pin blocks it |
| [Memcode](https://docs.pipecat.ai/api-reference/server/services/memory/memcode) | Memory | 📌 needs older pipecat | 📌 needs older pipecat | pins pipecat-ai>=1.10,<1.11 — but it imports and constructs on this pipecat; only the pin blocks it |
| [Oruk](https://docs.pipecat.ai/api-reference/server/services/stt/oruk) | Speech-to-Text | 📌 needs older pipecat | 📌 needs older pipecat | pins pipecat-ai>=1.8.1,<1.9 — but it imports and constructs on this pipecat; only the pin blocks it |
| [Wavix](https://docs.pipecat.ai/api-reference/server/services/serializers/wavix) | Serializers | 📌 needs older pipecat | 📌 needs older pipecat | pins pipecat-ai[deepgram]==0.0.105; pipecat-ai==0.0.105.; pipecat-ai[deepgram]==1.17.0 — but it imports and constructs on this pipecat; only the pin blocks it |
| [Hakim](https://docs.pipecat.ai/api-reference/server/services/stt/hakim) | Speech-to-Text, Text-to-Speech | ⛔ can't install | ⛔ can't install | `<checkout> does not appear to be a Python project, as neither `pyproject.toml` nor `setup.py` are present in the directory — its repository has no pyproject.to |
| [Simplismart](https://docs.pipecat.ai/api-reference/server/services/llm/simplismart) | Large Language Models, Speech-to-Text, Text-to-Speech | ⛔ can't install | ⛔ can't install | Because pipecat-simplismart was not found in the package registry and you require pipecat-simplismart, we can conclude that your requirements are unsatisfiable. |
| [Uplift AI](https://docs.pipecat.ai/api-reference/server/services/stt/upliftai) | Speech-to-Text | ⛔ can't install | ⛔ can't install | `<checkout> does not appear to be a Python project, as neither `pyproject.toml` nor `setup.py` are present in the directory — its repository has no pyproject.to |
| [Hecttor](https://docs.pipecat.ai/api-reference/server/services/audio-filters/hecttor) | Audio Filters | 🔒 needs a licensed SDK | 🔒 needs a licensed SDK | needs hecttor_sdk, which is not published on PyPI |
| [.wave](https://docs.pipecat.ai/api-reference/server/services/stt/dotwave) | Speech-to-Text | ✅ works | ✅ works |  |
| [Acefone](https://docs.pipecat.ai/api-reference/server/services/serializers/acefone) | Serializers | ✅ works | ✅ works |  |
| [AGI One Realtime](https://docs.pipecat.ai/api-reference/server/services/s2s/agione-realtime) | Realtime LLM | ✅ works | ✅ works |  |
| [Agnost AI](https://docs.pipecat.ai/pipecat/evals/platforms/agnost) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [AirCaps AI](https://docs.pipecat.ai/api-reference/server/services/stt/aircaps) | Speech-to-Text | ✅ works | ✅ works |  |
| [Akapulu Labs](https://docs.pipecat.ai/api-reference/server/services/video/akapulu) | Video | ✅ works | ✅ works |  |
| [Alkove](https://docs.pipecat.ai/api-reference/server/services/audio-filters/alkove) | Audio Filters, Turn Detection, VAD | ✅ works | ✅ works |  |
| [Anam](https://docs.pipecat.ai/api-reference/server/services/video/anam) | Video | ✅ works | ✅ works |  |
| [Anannas AI](https://docs.pipecat.ai/api-reference/server/services/llm/anannas) | Large Language Models | ✅ works | ✅ works |  |
| [Aniwaffle](https://docs.pipecat.ai/api-reference/server/services/tts/aniwaffle) | Text-to-Speech | ✅ works | ✅ works |  |
| [Arctan](https://docs.pipecat.ai/api-reference/server/services/audio-filters/arctan) | Audio Filters | ✅ works | ✅ works |  |
| [Arize](https://docs.pipecat.ai/pipecat/evals/platforms/arize) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [Audrey (p99lab)](https://docs.pipecat.ai/api-reference/server/services/stt/p99lab) | Speech-to-Text | ✅ works | ✅ works |  |
| [Automatio](https://docs.pipecat.ai/api-reference/server/services/knowledge-retrieval/automatio) | Knowledge Retrieval | ✅ works | ✅ works |  |
| [Bandwidth](https://docs.pipecat.ai/api-reference/server/services/serializers/bandwidth) | Serializers | ✅ works | ✅ works |  |
| [bitHuman](https://docs.pipecat.ai/api-reference/server/services/video/bithuman) | Video | ✅ works | ✅ works |  |
| [Bodhan](https://docs.pipecat.ai/api-reference/server/services/stt/bodhan) | Speech-to-Text | ✅ works | ✅ works |  |
| [Bodhan](https://docs.pipecat.ai/api-reference/server/services/tts/bodhan) | Text-to-Speech | ✅ works | ✅ works |  |
| [Chariot](https://docs.pipecat.ai/api-reference/server/services/stt/chariot) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [ChatFX Avatar](https://docs.pipecat.ai/api-reference/server/services/video/chatfx) | Video | ✅ works | ✅ works |  |
| [ConvoZen](https://docs.pipecat.ai/api-reference/server/services/stt/convozen) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [deAPI](https://docs.pipecat.ai/api-reference/server/services/llm/deapi) | Large Language Models, Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Deepdub](https://docs.pipecat.ai/api-reference/server/services/stt/deepdub) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [didlogic](https://docs.pipecat.ai/api-reference/server/services/serializers/didlogic) | Serializers | ✅ works | ✅ works |  |
| [DuplexJev Turn Analyzer](https://docs.pipecat.ai/api-reference/server/extensions/pipecat-duplexjev) | Extensions | ✅ works | ✅ works |  |
| [DuplexTurn](https://docs.pipecat.ai/api-reference/server/extensions/duplexturn) | Extensions | ✅ works | ✅ works |  |
| [EmotiSense](https://docs.pipecat.ai/api-reference/server/services/vision/emotisense) | Vision | ✅ works | ✅ works |  |
| [Euphon VAD-R](https://docs.pipecat.ai/api-reference/server/utilities/turn-detection/euphon-vad-r) | Turn Detection, VAD | ✅ works | ✅ works |  |
| [Familiar-1](https://docs.pipecat.ai/api-reference/server/services/s2s/familiar) | Realtime LLM | ✅ works | ✅ works |  |
| [Finchvox](https://docs.pipecat.ai/api-reference/server/services/analytics/finchvox) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [floe-guard](https://docs.pipecat.ai/api-reference/server/services/analytics/floe) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [FonadaLabs](https://docs.pipecat.ai/api-reference/server/services/stt/fonadalabs) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [FreeSWITCH](https://docs.pipecat.ai/api-reference/server/services/serializers/freeswitch) | Serializers | ✅ works | ✅ works |  |
| [Future AGI](https://docs.pipecat.ai/api-reference/server/services/analytics/future-agi) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [Gandr](https://docs.pipecat.ai/api-reference/server/services/tts/gandr) | Text-to-Speech | ✅ works | ✅ works |  |
| [GMI Cloud](https://docs.pipecat.ai/api-reference/server/services/image-generation/gmicloud) | Image Generation | ✅ works | ✅ works |  |
| [GMI Cloud](https://docs.pipecat.ai/api-reference/server/services/llm/gmicloud) | Large Language Models | ✅ works | ✅ works |  |
| [GMI Cloud](https://docs.pipecat.ai/api-reference/server/services/stt/gmicloud) | Speech-to-Text | ✅ works | ✅ works |  |
| [GMI Cloud](https://docs.pipecat.ai/api-reference/server/services/tts/gmicloud) | Text-to-Speech | ✅ works | ✅ works |  |
| [GMI Cloud](https://docs.pipecat.ai/api-reference/server/services/translation/gmicloud) | Translation | ✅ works | ✅ works |  |
| [GMI Cloud](https://docs.pipecat.ai/api-reference/server/services/vision/gmicloud) | Vision | ✅ works | ✅ works |  |
| [Gnani](https://docs.pipecat.ai/api-reference/server/services/stt/gnani) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [GreenPT](https://docs.pipecat.ai/api-reference/server/services/llm/greenpt) | Large Language Models | ✅ works | ✅ works |  |
| [Harny](https://docs.pipecat.ai/api-reference/server/services/memory/harny) | Memory | ✅ works | ✅ works |  |
| [hotato](https://docs.pipecat.ai/pipecat/evals/platforms/hotato) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [Kalpa](https://docs.pipecat.ai/api-reference/server/services/tts/kalpa) | Text-to-Speech | ✅ works | ✅ works |  |
| [Klyvo](https://docs.pipecat.ai/api-reference/server/services/video/klyvo) | Video | ✅ works | ✅ works |  |
| [Lokutor](https://docs.pipecat.ai/api-reference/server/services/stt/lokutor) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Marimba](https://docs.pipecat.ai/api-reference/server/utilities/turn-detection/marimba-turn) | Turn Detection | ✅ works | ✅ works |  |
| [MCP](https://docs.pipecat.ai/api-reference/server/services/transport/mcp) | Transports | ✅ works | ✅ works |  |
| [MemorySync](https://docs.pipecat.ai/api-reference/server/services/memory/memorysync) | Memory | ✅ works | ✅ works |  |
| [MeshLite](https://docs.pipecat.ai/api-reference/server/services/video/meshlite) | Video | ✅ works | ✅ works |  |
| [Mirai](https://docs.pipecat.ai/api-reference/server/services/tts/mirai) | Text-to-Speech | ✅ works | ✅ works |  |
| [MLflow](https://docs.pipecat.ai/api-reference/server/services/analytics/mlflow) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [Moss](https://docs.pipecat.ai/api-reference/server/services/knowledge-retrieval/moss) | Knowledge Retrieval | ✅ works | ✅ works |  |
| [Murf AI](https://docs.pipecat.ai/api-reference/server/services/tts/murf) | Text-to-Speech | ✅ works | ✅ works |  |
| [Noveum Trace](https://docs.pipecat.ai/api-reference/server/services/analytics/noveum-trace) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [Ojin](https://docs.pipecat.ai/api-reference/server/services/video/ojin) | Video | ✅ works | ✅ works |  |
| [Oogam](https://docs.pipecat.ai/api-reference/server/services/stt/oogam) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [OpenInference](https://docs.pipecat.ai/api-reference/server/services/analytics/openinference) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [Ormem](https://docs.pipecat.ai/api-reference/server/services/memory/ormem) | Memory | ✅ works | ✅ works |  |
| [packethush](https://docs.pipecat.ai/api-reference/server/services/audio-filters/packethush) | Audio Filters | ✅ works | ✅ works |  |
| [Par](https://docs.pipecat.ai/api-reference/server/services/memory/par) | Memory | ✅ works | ✅ works |  |
| [Pinch](https://docs.pipecat.ai/api-reference/server/services/translation/pinch) | Translation | ✅ works | ✅ works |  |
| [Pipecat Backchannel](https://docs.pipecat.ai/api-reference/server/extensions/pipecat-backchannel) | Extensions | ✅ works | ✅ works |  |
| [Pipecat Guardrails](https://docs.pipecat.ai/api-reference/server/extensions/pipecat-guardrails) | Extensions | ✅ works | ✅ works |  |
| [Pipecat TTS Cache](https://docs.pipecat.ai/api-reference/server/services/tts/tts-cache) | Text-to-Speech | ✅ works | ✅ works |  |
| [pipecat-effects](https://docs.pipecat.ai/api-reference/server/services/audio-filters/pipecat-effects) | Audio Filters | ✅ works | ✅ works |  |
| [PolyAI Dialog-RSN-1](https://docs.pipecat.ai/api-reference/server/services/s2s/polyai) | Realtime LLM | ✅ works | ✅ works | no separate package: uses pipecat-ai's built-in services |
| [Pronunciada](https://docs.pipecat.ai/api-reference/server/extensions/pipecat-pronunciada) | Extensions | ✅ works | ✅ works |  |
| [Protoface](https://docs.pipecat.ai/api-reference/server/services/video/protoface) | Video | ✅ works | ✅ works |  |
| [PyAI Hear](https://docs.pipecat.ai/api-reference/server/services/stt/pyai) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Quickdial](https://docs.pipecat.ai/api-reference/server/services/stt/quickdial) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Rabel Bell](https://docs.pipecat.ai/api-reference/server/extensions/pipecat-rabel) | Extensions | ✅ works | ✅ works |  |
| [ReadAloud](https://docs.pipecat.ai/api-reference/server/services/tts/readaloud) | Text-to-Speech | ✅ works | ✅ works |  |
| [Respeecher](https://docs.pipecat.ai/api-reference/server/services/tts/respeecher) | Text-to-Speech | ✅ works | ✅ works |  |
| [Ringg AI](https://docs.pipecat.ai/api-reference/server/services/stt/ringg) | Speech-to-Text | ✅ works | ✅ works |  |
| [Roark](https://docs.pipecat.ai/api-reference/server/services/analytics/roark) | Analytics & Monitoring | ✅ works | ✅ works |  |
| [RTZR](https://docs.pipecat.ai/api-reference/server/services/stt/rtzr) | Speech-to-Text | ✅ works | ✅ works |  |
| [Saidwire](https://docs.pipecat.ai/api-reference/server/services/stt/saidwire) | Speech-to-Text | ✅ works | ✅ works |  |
| [Selvia AI](https://docs.pipecat.ai/api-reference/server/services/video/selviaai) | Video | ✅ works | ✅ works |  |
| [SILMA AI](https://docs.pipecat.ai/api-reference/server/services/tts/silma) | Text-to-Speech | ✅ works | ✅ works |  |
| [SIPhon](https://docs.pipecat.ai/api-reference/server/services/serializers/siphon) | Serializers | ✅ works | ✅ works |  |
| [SLNG](https://docs.pipecat.ai/api-reference/server/services/stt/slng) | Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [SmolVLM](https://docs.pipecat.ai/api-reference/server/services/vision/smolvlm) | Vision | ✅ works | ✅ works |  |
| [SpatialReal](https://docs.pipecat.ai/api-reference/server/services/video/spatialreal) | Video | ✅ works | ✅ works |  |
| [Sprag](https://docs.pipecat.ai/api-reference/server/services/llm/sprag) | Large Language Models, Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Stork Live](https://docs.pipecat.ai/api-reference/server/services/video/stork) | Video | ✅ works | ✅ works |  |
| [Suprsonic](https://docs.pipecat.ai/api-reference/server/services/knowledge-retrieval/suprsonic) | Knowledge Retrieval, Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Synap](https://docs.pipecat.ai/api-reference/server/services/memory/synap) | Memory | ✅ works | ✅ works |  |
| [Talksign](https://docs.pipecat.ai/api-reference/server/services/video/talksign) | Video | ✅ works | ✅ works |  |
| [Telegram](https://docs.pipecat.ai/api-reference/server/services/transport/telegram) | Transports | ✅ works | ✅ works |  |
| [TEN VAD](https://docs.pipecat.ai/api-reference/server/services/vad/ten-vad) | VAD | ✅ works | ✅ works |  |
| [ThunderPhone](https://docs.pipecat.ai/api-reference/server/services/s2s/thunderphone) | Realtime LLM | ✅ works | ✅ works |  |
| [Trelis](https://docs.pipecat.ai/api-reference/server/services/s2s/trelis) | Realtime LLM, Speech-to-Text, Text-to-Speech | ✅ works | ✅ works |  |
| [Turn Blend](https://docs.pipecat.ai/api-reference/server/extensions/pipecat-turn-blend) | Extensions | ✅ works | ✅ works |  |
| [turn-1-mini](https://docs.pipecat.ai/api-reference/server/utilities/turn-detection/turn-1-mini) | Turn Detection | ✅ works | ✅ works |  |
| [uRun Voice Agent](https://docs.pipecat.ai/api-reference/server/services/s2s/urun) | Realtime LLM | ✅ works | ✅ works |  |
| [Vakyam AI](https://docs.pipecat.ai/api-reference/server/services/tts/vakyam) | Text-to-Speech | ✅ works | ✅ works |  |
| [Vartaloop](https://docs.pipecat.ai/api-reference/server/services/tts/vartaloop) | Text-to-Speech | ✅ works | ✅ works |  |
| [Vobiz](https://docs.pipecat.ai/api-reference/server/services/serializers/vobiz) | Serializers | ✅ works | ✅ works |  |
| [Vocal Cues](https://docs.pipecat.ai/api-reference/server/services/vad/vocal-cues-vad-analyzer) | VAD | ✅ works | ✅ works |  |
| [Voicefinder](https://docs.pipecat.ai/api-reference/server/services/tts/voicefinder) | Text-to-Speech | ✅ works | ✅ works |  |
| [Voiceitt](https://docs.pipecat.ai/api-reference/server/services/stt/voiceitt) | Speech-to-Text | ✅ works | ✅ works |  |
| [Voicemaker](https://docs.pipecat.ai/api-reference/server/services/tts/voicemaker) | Text-to-Speech | ✅ works | ✅ works |  |
| [VoxLock](https://docs.pipecat.ai/api-reference/server/services/audio-filters/voxlock) | Audio Filters | ✅ works | ✅ works |  |
| [WikiVectors](https://docs.pipecat.ai/api-reference/server/services/knowledge-retrieval/wikivectors) | Knowledge Retrieval | ✅ works | ✅ works |  |
| [XTTS-vLLM](https://docs.pipecat.ai/api-reference/server/services/tts/xtts-vllm) | Text-to-Speech | ✅ works | ✅ works |  |
| [ZONOS3](https://docs.pipecat.ai/api-reference/server/services/tts/zonos3) | Text-to-Speech | ✅ works | ✅ works |  |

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

## Write-ups

- [The released wheel is not the truth](reports/2026-10-18-the-released-wheel-is-not-the-truth.md)
- [I sent the fixes. Three weeks later, none of them have merged.](reports/2026-10-10-what-happened-to-the-fixes.md)
- [I installed all 56 Pipecat community plugins. 18 of them don't work.](reports/2026-09-24-fifty-six-plugins.md)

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
