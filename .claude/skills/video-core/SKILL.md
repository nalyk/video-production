---
name: video-core
description: Foundation for ALL video generation work via OpenRouter. Load this BEFORE any model-specific skill (wan-2.6, veo-3.1, seedance-1.5-pro, sora-2-pro). Provides the OpenRouter-native `vidgen` CLI (submit/poll/download/ledger/cost), local-file auto-upload, provider passthrough handling, prompt grammar, RO/RU localization, consistency playbook, and commercial/cinematic presets. Use whenever the user asks to generate, render, animate, produce, or iterate on video clips, ads, commercials, cinematics, product shots, social cutdowns, or storyboards. Triggers on "video", "clip", "spot", "ad", "commercial", "scene", "veo", "sora", "wan", "seedance", "i2v", "t2v", "r2v", "flf2v", "storyboard", "lip-sync".
---

# video-core — OpenRouter video-gen foundation

## When to load

**First.** Always. For any video-generation request, load this before the model-specific skill. Then view at most one of: `wan-2.6`, `veo-3.1`, `seedance-1.5-pro`, `sora-2-pro`.

## Provider

**OpenRouter** exclusively. Endpoint: `POST https://openrouter.ai/api/v1/videos`. Auth: `Authorization: Bearer $OPENROUTER_API_KEY`. All four model families are exposed through the same unified endpoint; the body shape is identical; per-model quirks ride on the `provider.options.<slug>.parameters` passthrough.

Base URL is overridable via `OPENROUTER_BASE_URL` for enterprise gateways, but the default is fine for 99% of use.

## Ranking — which model, in order, for ad work

| Rank | Model slug                   | Best for                                                  | Gotcha                                                                         |
|-----:|------------------------------|-----------------------------------------------------------|--------------------------------------------------------------------------------|
| **1**| `alibaba/wan-2.6`            | RO/RU commercials, your own VO via `audio`, refs      | Romanian not on the trained list; rely on audio-driven lip-sync, not model TTS |
| **2**| `google/veo-3.1`             | Premium visual polish, up to 3 subject refs, scene extend | Prompt lang effectively EN; 4/6/8 s clips (stitch for 30 s spots)              |
| **3**| `bytedance/seedance-1-5-pro` | Fast iteration, camera language, native A/V dual-branch   | RO/RU not on the official dialect list; treat dialogue as silent + dub in post |
| **4**| `openai/sora-2-pro`          | One-off hero shots until the Sora API sunsets             | **DEPRECATED — shuts down Sep 24, 2026.** Do NOT build new pipelines on it.    |

See `references/MODEL_MATRIX.md` for the full feature grid.

## What this skill provides

| Path                                           | Purpose                                                                   |
|------------------------------------------------|---------------------------------------------------------------------------|
| `bin/vidgen`                                   | Bash entrypoint                                                           |
| `bin/vidgen.py`                                | OpenRouter-native CLI + library (Python 3.9+, stdlib only)                |
| `bin/upload`                                   | `file -> 24h public URL` via litterbox/0x0/tmpfiles fallback              |
| `bin/init-db`                                  | initialize SQLite job ledger                                              |
| `references/MODEL_MATRIX.md`                   | full feature grid, inputs, costs, rankings                                |
| `references/PROMPT_GRAMMAR.md`                 | 7-slot cinematic prompt syntax, worked example, per-model nuances         |
| `references/REFERENCES.md`                     | how to pass refs on OpenRouter (`input_references`, `frame_images`, pp)   |
| `references/LOCALIZATION_RO_RU.md`             | Romanian & Russian dialogue strategies, VO pipeline, transliteration      |
| `references/CONSISTENCY.md`                    | character/wardrobe/style consistency playbook per model                   |
| `references/COMMERCIAL_PRESETS.md`             | ready-to-fill 6s/15s/30s ad templates, hooks, CTAs                        |
| `references/CINEMATIC_PRESETS.md`              | anamorphic, golden-hour, noir, claymation, etc.                           |
| `references/SAFETY_AND_RIGHTS.md`              | person-generation rules, SynthID, EU AI Act disclosure, Sora sunset plan  |
| `examples/`                                    | worked bash recipes                                                       |

## Setup (one-time)

```bash
export OPENROUTER_API_KEY="sk-or-v1-…"
export HTTP_REFERER="https://yoda.digital"   # optional, for OpenRouter leaderboard attribution
export X_TITLE="vidgen"                      # optional
# vidgen picks up these defaults, but you can override:
# export VIDGEN_HOME="$HOME/.local/share/vidgen"
# export VIDGEN_DB="$VIDGEN_HOME/jobs.db"
# export OPENROUTER_BASE_URL="https://openrouter.ai/api/v1"

~/.claude/skills/video-core/bin/init-db
export PATH="$HOME/.claude/skills/video-core/bin:$PATH"   # add to .zshrc / .bashrc
```

## Canonical workflow

```bash
# 0. list available video models (checks allowed passthrough params per model)
vidgen models

# 1. (optional) upload a local reference — returns a 24h public URL, cached by sha1
REF=$(vidgen upload ./brief/talent_headshot.jpg)
AUDIO=$(vidgen upload ./vo/ro_spot_v3.mp3)

# 2. submit — the CLI maps flags to the OpenRouter schema
JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "$(cat brief/scene1.prompt.md)" \
  --ref "$REF" \
  --audio-url "$AUDIO" \
  --aspect-ratio 16:9 --resolution 1080p --duration 10 \
  --seed 4242 \
  --tag campaign:trueDese --tag hero001)

# 3. poll until completion, auto-download MP4 to $VIDGEN_HOME/outputs
vidgen wait "$JOB" --download

# 4. inspect ledger
vidgen ls --tag campaign:trueDese --status completed
vidgen cost --since 7d
```

## OpenRouter request body — canonical shape

Every model takes the same top-level fields; model-specific controls go under `provider.options.<slug>.parameters`.

```json
{
  "model": "alibaba/wan-2.6",
  "prompt": "…",
  "duration": 10,
  "resolution": "1080p",
  "aspect_ratio": "16:9",
  "size": "1920x1080",
  "seed": 4242,
  "generate_audio": true,
  "input_references": [
    { "type": "image_url", "image_url": { "url": "https://…/ref1.jpg" } }
  ],
  "frame_images": [
    { "frame_type": "first_frame", "image_url": { "url": "https://…/first.jpg" } },
    { "frame_type": "last_frame",  "image_url": { "url": "https://…/last.jpg"  } }
  ],
  "provider": {
    "options": {
      "alibaba": {
        "parameters": {
          "audio": "https://…/vo.mp3",
          "negative_prompt": "text, watermarks",
          "shot_type": "multi",
          "enable_prompt_expansion": true
        }
      }
    }
  }
}
```

**Response (submit):** `{ "id": "…", "polling_url": "…", "status": "pending", "generation_id": "gen-…" }`

**Response (poll completed):** `{ …, "status": "completed", "unsigned_urls": ["https://openrouter.ai/api/v1/videos/{id}/content?index=0"], "usage": { "cost": 0.2592, "is_byok": false } }`

**Download:** `GET <unsigned_url>` with the same `Authorization: Bearer` header. The CLI handles this; the URL alone will not work without auth.

## Provider slug auto-detection

`vidgen` maps model prefixes to the OpenRouter provider slug used in `provider.options.<slug>`:

| Model prefix    | Auto provider slug | Notes                                                   |
|-----------------|--------------------|---------------------------------------------------------|
| `google/…`      | `google-vertex`    | Veo 3.1 personGeneration, negativePrompt, style hints   |
| `openai/…`      | `openai`           | Sora input_reference; deprecated as of Mar 24, 2026     |
| `alibaba/…`     | `alibaba`          | Wan 2.6 audio, shot_type, enable_prompt_expansion            |
| `bytedance/…`   | `bytedance`        | Seedance camera_fixed, generate_audio nuances           |

`vidgen models` returns the authoritative `allowed_passthrough_parameters` list per model. **Always check there first** before assuming a parameter name. If auto-slug is wrong, override with `--pp <slug>:key=val`.

## Hard rules

1. **Sora 2 Pro API sunsets September 24, 2026.** Use it only for one-shot hero frames. Never build a repeatable pipeline or client deliverable cycle on it.
2. **Never send URLs with secrets/query-tokens** through `input_references` — they're logged by OpenRouter for abuse review. Use the `vidgen upload` helper which writes to public temp hosts.
3. **Aspect + size must be consistent** with your reference image. For Sora 2 Pro the `size` MUST match the reference image's WxH exactly; for Veo/Wan/Seedance aspect is enough but extreme mismatches cause cropping or letterboxing.
4. **`unsigned_urls` require the same Bearer header** as the API calls. The plain URL in a browser will 401. Download via `vidgen download <id>` or `vidgen wait <id> --download`.
5. **Urls are short-lived** — download immediately. Ledger keeps the local path, so re-using an old job just re-reads the MP4 from `$VIDGEN_HOME/outputs/`.
6. **RO/RU dialogue** — do not trust the model's TTS. Record VO separately and drive lip-sync via Wan 2.6 `audio` (the only model of the four with this feature). See `references/LOCALIZATION_RO_RU.md`.
7. **Budget envelope** — the `usage.cost` from OpenRouter is USD, post-routing. Query weekly with `vidgen cost --since 7d`.

## Pointers

Next, `view` the SKILL.md of the model you picked. For the typical Moldovan agency ad brief, that's `wan-2.6` first.
