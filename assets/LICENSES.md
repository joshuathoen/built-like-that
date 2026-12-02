- asphalt_02 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/asphalt_02
- bark_brown_02 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/bark_brown_02
- bitumen (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/bitumen
- brick_wall_001 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/brick_wall_001
- concrete_pavement (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/concrete_pavement
- grass_ground (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/grass_ground
- grey_roof_01 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/grey_roof_01
- grooved_concrete_driveway (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/grooved_concrete_driveway
- kloofendal_48d_partly_cloudy_puresky (hdri, 2k): Poly Haven, CC0 1.0, https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky
- leafy_grass (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/leafy_grass
- qwantani_afternoon_puresky (hdri, 2k): Poly Haven, CC0 1.0, https://polyhaven.com/a/qwantani_afternoon_puresky
- roof_07 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/roof_07
- roof_09 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/roof_09
- roof_3 (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/roof_3
- sparse_grass (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/sparse_grass
- weathered_planks (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/weathered_planks
- withered_grass (tex, 1k): Poly Haven, CC0 1.0, https://polyhaven.com/a/withered_grass

## 3D models (Quaternius, CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/)
| Asset | Source | License | Used for |
|---|---|---|---|
| Ultimate Nature Pack (Jun 2019): CommonTree_*, BirchTree_*, Bush_*, BushBerries_*, CommonTree_Dead_*, Flowers | https://quaternius.com/packs/ultimatenature.html | CC0 1.0 | all trees and shrubs (`assets/models/quaternius/nature/`) |
| Ultimate Animated Animals (Jul 2021): Deer.glb (doe) and Stag.glb, rig + animations | https://quaternius.com/packs/ultimateanimatedanimals.html, files via Poly Pizza mirror https://poly.pizza/m/T6Cs7tmMHJ (Deer) and https://poly.pizza/m/tQdzbZ1Cmw (Stag), both marked "Public Domain (CC0)" | CC0 1.0 | episode "deer": main character = Stag (buck), recoloured to a white-tailed deer, original Stag_Horns removed and replaced by self-built whitetail antlers (`set/scenes/deer_v4.py`); Deer used in v3 tests (`assets/models/quaternius/animals/`) |
| Ultimate Animated Animals (Jul 2021): Horse.glb (rig + 13 animations) | https://quaternius.com/packs/ultimateanimatedanimals.html, file via Poly Pizza mirror https://poly.pizza/m/qvTrSG9pZF (Google Drive of the pack returned "quota exceeded" on 2026-11-10) | CC0 1.0 | x-ray test animal, pillar 2 (`assets/models/quaternius/animals/`) |
| Ultimate Modular Men (Feb 2022): Humans_Master.blend (11 outfits, 24 animations) | https://quaternius.com/packs/ultimatemodularcharacters.html | CC0 1.0 | recurring characters YOU (Casual2) and NEIGHBOR (Beach), later lawyer (Suit) (`assets/models/quaternius/Humans_Master.blend`) |

## Self-built models (no third-party license)
| Asset | Source | Note |
|---|---|---|
| Fire truck (pumper), combine harvester | `set/vehicles.py`, built procedurally in Blender for this project | No CC0 fire truck/combine in the Quaternius packs; Kenney blocks automated downloads; Poly Pizza needs an API key. Generic design, no logos or brand livery. |

## Local TTS engines (VoiceStudio 0.5.7, checked 2026-11-07 via Model Manager / model cards)
Only engines whose weights allow commercial use may be used for episodes.

| Model (VoiceStudio repo id) | Licence (model card) | Commercial use | Status here |
|---|---|---|---|
| mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit (upstream Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) | Apache-2.0 (https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit, rev 5c390979e4b93af5f2932f90742ca99c7dd04687; VoiceStudio registry 2026-10-09.draft1: apache-2.0) | yes | **installed 2026-11-07, in use**: VoiceStudio engine `mlx-audio`, model key `qwen3-tts` (active TTS engine since 2026-11-07). Narrator voices = VoiceStudio profiles "WhatIf Narrator A/B/C" (`tools/vs_voice.py`). Output audio goes into episodes. |
| mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit (upstream Qwen/Qwen3-TTS-12Hz-1.7B-Base) | Apache-2.0 (https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit, rev e7dd0585652209fa0d7783659aad4e8a324de11c). VoiceStudio registry has no record; licence accepted by the owner in VoiceStudio 2026-11-07 19:56 UTC | yes | **installed 2026-11-07, in use: series narrator** (voice clone, profile "WhatIf Narrator B clone", reference `assets/voices/WhatIf_Narrator_B_clone_ref.wav`, itself generated with the Apache-2.0 VoiceDesign model). Output audio goes into episodes. |
| openbmb/VoxCPM2 / mlx-community/VoxCPM2-8bit | Apache-2.0 (https://huggingface.co/openbmb/VoxCPM2, rev 32279ef) | yes | not installed (voxcpm package missing) |
| k2-fsa/OmniVoice | CC-BY-NC (weights) + Higgs Audio 2 / Llama 3 tokenizer terms | **no** - not to be used | weights not installed; engine code present but never called (`tools/vs_voice.py` pins engine=mlx-audio and refuses otherwise) |
| audio-cpp/audio.cpp-gguf (Breeze-TTS-2) | research / non-commercial weights | **no** | not installed |
| NLLB (translation) | CC-BY-NC | **no** - not to be used | not installed |
| mlx-community/whisper-large-v3-turbo (ASR) | NOASSERTION in VoiceStudio registry; upstream OpenAI Whisper weights MIT (https://huggingface.co/openai/whisper-large-v3-turbo). Licence accepted by the owner in VoiceStudio 2026-11-07 13:23 UTC (fingerprint v2:b9a8ad36…) | n/a - nothing of it ends up in a video | **installed, used only for word timings** of our own TTS takes (caption/cut timing). Run through VoiceStudio's runtime (`mlx_whisper`, offline) by `tools/vs_voice.py`, because VoiceStudio's /transcribe returns word timings only with whisper-large-v3-mlx (not installed). |

## Sound effects (lawn_v1, 2026-11-07). Sources: Wikimedia Commons, CC0 / public domain only (no ElevenLabs, no music under the voice)
Files in `assets/sfx/src/`, metadata (page, author, sha1) in `assets/sfx/src/SOURCES.json`. Mixed by `tools/sfx_mix.py`.

| File | Licence | Author (Commons) | Page | Used for |
|---|---|---|---|---|
| Chainsaw_10.ogg | Public domain | ezwa | https://commons.wikimedia.org/wiki/File:Chainsaw_10.ogg | chainsaw (6.3 s) |
| Chainsaw_11.ogg | Public domain | ezwa | https://commons.wikimedia.org/wiki/File:Chainsaw_11.ogg | not used (downloaded, kept as alternative) |
| Siren.ogg | Public domain | mastermesh | https://commons.wikimedia.org/wiki/File:Siren.ogg | fire truck siren (short) |
| Lawnmover_diesel.ogg | Public domain | stephan | https://commons.wikimedia.org/wiki/File:Lawnmover_diesel.ogg | mower runs and dies (slowed tail) |
| Detroit62.ogg | CC0 | Sixthstar (talk) | https://commons.wikimedia.org/wiki/File:Detroit62.ogg | combine engine |
| Snapping_twig.ogg | Public domain | stephan | https://commons.wikimedia.org/wiki/File:Snapping_twig.ogg | tree crack, fence break |
| Bones_breaking_wood_fire_ice_crackling.ogg | Public domain | stephan | https://commons.wikimedia.org/wiki/File:Bones_breaking_wood_fire_ice_crackling.ogg | splinters after impact |
| Splinter_of_wood_falls_on_ground.ogg | Public domain | stephan | https://commons.wikimedia.org/wiki/File:Splinter_of_wood_falls_on_ground.ogg | fence break |
| Dull_thud.ogg | Public domain | gregoryweir | https://commons.wikimedia.org/wiki/File:Dull_thud.ogg | tree hits garage (layered with synth boom) |
| Telephone.ogg | Public domain | Dsw4. | https://commons.wikimedia.org/wiki/File:Telephone.ogg | phone rings (x2) |
| Tools_Ratchet.ogg | CC0 | CapsLok | https://commons.wikimedia.org/wiki/File:Tools_Ratchet.ogg | gas meter spinning |
| Cash_register.ogg | Public domain | Me | https://commons.wikimedia.org/wiki/File:Cash_register.ogg | ticket booth |
| Clapping_hurray.ogg | Public domain | starlite | https://commons.wikimedia.org/wiki/File:Clapping_hurray.ogg | stadium cheer |
| Applause_i.ogg | Public domain | thore | https://commons.wikimedia.org/wiki/File:Applause_i.ogg | stadium cheer |
| The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_05_-_Three_Little_Drummers_from_the_George_Washington_Show.ogg | CC0 | The United States Army Old Guard Fife and Drum Corps | https://commons.wikimedia.org/wiki/File:The_United_States_Army_Old_Guard_Fife_and_Drum_Corps_-_05_-_Three_Little_Drummers_from_the_George_Washington_Show.ogg | marching band drums (end) |
| Ohhh_ahhh.ogg | Public domain | starlite | https://commons.wikimedia.org/wiki/File:Ohhh_ahhh.ogg | not used (downloaded, kept as alternative) |
| (synthesised in `tools/sfx_mix.py`) water jet + pump, mulch whoosh, low impact boom | self-made, no third-party rights | - | - | fire truck jet, mulch, garage impact |

## Sound effects added for lawn_v2 (2026-11-09)
Same rules: Wikimedia Commons CC0 / public domain only, or generated here. Metadata (page, author, sha1) in `assets/sfx/src/SOURCES.json`.

| File | Licence | Author (Commons) | Page | Used for |
|---|---|---|---|---|
| Douzen_kids_on_playground.ogg | Public domain | stephan | https://commons.wikimedia.org/wiki/File:Douzen_kids_on_playground.ogg | kids playing football (December) |
| Deodorant_spray_short.ogg | Public domain | ezwa | https://commons.wikimedia.org/wiki/File:Deodorant_spray_short.ogg | 9 short spray bursts as the yard lines appear |
| Detroit62.ogg (reused) | CC0 | Sixthstar (talk) | see above | school bus engine |
| Tools_Ratchet.ogg (reused) | CC0 | CapsLok | see above | second gas meter spin |
| Cash_register.ogg (reused) | Public domain | Me | see above | coins at the $5 booth, admission |

### Self-made effects (synthesised in `tools/sfx_mix.py`, no samples, no third-party rights)
Commons had no usable CC0/PD recording for these, so they are generated from filtered noise and simple waveforms with numpy/scipy:

| Effect | How it is made | Used for |
|---|---|---|
| bus air brake | band-passed noise burst (1.8-7 kHz) with exponential decay + low hiss | school bus stops |
| ice slide | band-passed noise (2.5-9 kHz + 150-600 Hz) with a slow tremolo | player sliding on the frozen field |
| line cart | low rolling rumble (60-400 Hz, 9 Hz wobble) + high spray hiss | line-marker cart |
| welding | 100 Hz square buzz with random amplitude + dense high crackle | welding sparks on the goalposts |
| hammering | 10 synthetic knocks (decaying 380-460 Hz sine + click noise), 0.22 s apart | building the bleachers |
| water jet + pump, mulch whoosh, low impact boom (from lawn_v1) | filtered noise / sine sweeps | fire truck, mulch, garage impact |

