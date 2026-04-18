# vidgen-skills — Claude Code skills for video generation via OpenRouter

Five skills that turn Claude Code into an agency-grade AI video pipeline targeting OpenRouter's unified `/api/v1/videos` endpoint. Built for Yoda.Digital's RO/RU commercial work.

## Bundle layout

```
skills/
├── video-core/                   ← Load FIRST. Always.
│   ├── SKILL.md
│   ├── bin/
│   │   ├── vidgen                ← bash entrypoint (add this dir to PATH)
│   │   ├── vidgen.py             ← OpenRouter-native CLI (Python 3.9+, stdlib only)
│   │   ├── upload                ← local file → 24h public URL helper
│   │   └── init-db               ← SQLite ledger initializer
│   └── references/
│       ├── MODEL_MATRIX.md           feature/cost/limits grid + ranking
│       ├── PROMPT_GRAMMAR.md         7-slot cinematic prompt syntax
│       ├── REFERENCES.md             input_references / frame_images / passthrough
│       ├── LOCALIZATION_RO_RU.md     Romanian + Russian dialogue strategies
│       ├── CONSISTENCY.md            cross-shot character/wardrobe/product playbook
│       ├── COMMERCIAL_PRESETS.md     6/15/30/60s ad templates + delivery specs
│       ├── CINEMATIC_PRESETS.md      15 film looks (anamorphic, golden-hour, noir, …)
│       └── SAFETY_AND_RIGHTS.md      person-gen, SynthID, EU AI Act, MD/GDPR
│
├── wan-2.6/                      ← Rank #1 — the only model with audio lip-sync (RO/RU killer)
├── veo-3.1/                      ← Rank #2 — premium visuals, scene-extend chaining
├── seedance-1.5-pro/             ← Rank #3 — fastest + cheapest, best camera vocabulary
└── sora-2-pro/                   ← Rank #4 — best physics; OpenAI API sunsets Sep 24, 2026
```

## Install

```bash
# 1. Extract the bundle into Claude Code's user-skills directory
mkdir -p ~/.claude/skills
unzip vidgen-skills.zip -d ~/.claude/

# 2. Make the CLI tools executable and discoverable
chmod +x ~/.claude/skills/video-core/bin/*
echo 'export PATH="$HOME/.claude/skills/video-core/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

# 3. Set your OpenRouter key
echo 'export OPENROUTER_API_KEY="sk-or-v1-…"' >> ~/.zshrc
echo 'export HTTP_REFERER="https://yoda.digital"' >> ~/.zshrc   # optional, leaderboard attribution
echo 'export X_TITLE="vidgen"' >> ~/.zshrc                       # optional
source ~/.zshrc

# 4. Initialize the SQLite ledger
init-db   # writes ~/.local/share/vidgen/jobs.db
```

Verify:
```bash
vidgen --help
vidgen models   # should list all OpenRouter video models with their passthrough params
```

## Loading order in Claude Code

When a video task arrives, load the skills bottom-up:

1. **Always first:** `view ~/.claude/skills/video-core/SKILL.md`
2. **Then exactly one model skill:**
   - RO/RU dialogue → `view ~/.claude/skills/wan-2.6/SKILL.md`
   - Premium English / scene-extend → `view ~/.claude/skills/veo-3.1/SKILL.md`
   - Fast iteration / cinematic camera moves → `view ~/.claude/skills/seedance-1.5-pro/SKILL.md`
   - Physics-heavy hero or surreal → `view ~/.claude/skills/sora-2-pro/SKILL.md`
3. **Pull references on demand:**
   - For RO/RU briefs → `view video-core/references/LOCALIZATION_RO_RU.md`
   - For multi-shot campaigns → `view video-core/references/CONSISTENCY.md`
   - For ad-format templates → `view video-core/references/COMMERCIAL_PRESETS.md`
   - For style choices → `view video-core/references/CINEMATIC_PRESETS.md`
   - For a parameter you're unsure about → `view <model>/references/DEEP_DIVE.md`

## Quick smoke test (~$0.20)

```bash
JOB=$(vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "A serene mountain landscape at sunset with clouds drifting by." \
  --aspect-ratio 16:9 --resolution 720p --duration 5)

vidgen wait "$JOB" --download
vidgen ls --limit 1
vidgen cost --since 1d
```

If you see an MP4 file path printed and a non-zero cost in the ledger, the install is good.

## Canonical agency workflow (15 s RO Reel, end-to-end)

```bash
# 1. assets
TALENT=$(vidgen upload brief/talent_v3.jpg)
PRODUCT=$(vidgen upload brief/bottle_hero.png)

# 2. RO VO (ElevenLabs multilingual v2)
elevenlabs tts --voice Diana --lang ro \
  --text "True Desé. Pentru orașul tău. Pentru gustul tău." -o vo_ro.mp3
AUDIO=$(vidgen upload vo_ro.mp3)

# 3. submit on Wan 2.6 with audio for native RO lip-sync
JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "Medium close-up of the woman from the reference, sitting at a Chișinău rooftop café at golden hour. She holds the bottle casually, smiles, looks back to camera. Soft warm light, 35mm look, subtle handheld. Audio provided externally." \
  --ref "$TALENT" --ref "$PRODUCT" \
  --audio-url "$AUDIO" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --pp alibaba:enable_prompt_expansion=true \
  --tag campaign:truedese --tag lang:ro --tag format:reel)

vidgen wait "$JOB" --download
echo "Final: $VIDGEN_HOME/outputs/${JOB}_0.mp4"
```

## Cost discipline

```bash
# weekly spend by model
vidgen cost --since 7d

# monthly spend by campaign
vidgen ls --tag campaign:truedese --since 30d --json | jq '[.[] | .cost_usd] | add'
```

Typical envelope for a small Yoda.Digital ad project:
- Iterate 10 variants on Seedance 720p: ~$2
- Lock 5 cuts on Wan 2.6 1080p with audio: ~$3
- One hero shot on Veo 3.1 1080p: ~$1.20
- **Total: under $7 in compute for a 30 s spot's plates.**

## Provider/model reference (current as of April 2026)

| OpenRouter slug              | Provider passthrough slug | Best for                                          |
|------------------------------|---------------------------|---------------------------------------------------|
| `alibaba/wan-2.6`            | `alibaba`                 | RO/RU lip-sync, character carry-over, multi-shot  |
| `google/veo-3.1`             | `google-vertex`           | Premium polish, scene extend, English dialogue    |
| `bytedance/seedance-1-5-pro` | `bytedance`               | Fast iteration, camera moves, before/after        |
| `openai/sora-2-pro`          | `openai`                  | Physics, surreal, long-take coherence             |

## Notes

- All four models work on OpenRouter today.
- Sora 2 Pro's upstream OpenAI API has a published sunset of September 24, 2026 — so for campaigns iterating past mid-2026, plan a migration. Anything landing before then is fine.
- Wan 2.6 `audio` is the single most important feature in this entire suite for our market — see `video-core/references/LOCALIZATION_RO_RU.md`.
- The `vidgen` CLI uses Python 3.9+ stdlib only — no pip dependencies.

## License + attribution

Yoda.Digital internal tooling. Skill files are markdown + bash + Python; copy, modify, redistribute within the agency.

For OpenRouter app-attribution leaderboard credit, set `HTTP_REFERER` and `X_TITLE` in your environment before running `vidgen`.
