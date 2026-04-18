---
name: sora-2-pro
description: OpenAI Sora 2 Pro video generation via OpenRouter. Fully working production model — best-in-class physics simulation, scene coherence over 16–20s, surreal cinematography, reusable non-human "Characters" feature for cross-generation consistency. Note: OpenAI has set an upstream API sunset of September 24, 2026, so pipelines that need to keep iterating past mid-2026 should plan a migration to Veo 3.1 / Wan 2.6 — but for any work landing before then, Sora 2 Pro is fine and often the best choice for hero cinematics. Hard limits: rejects human-face uploads by default, requires reference image to exactly match output `size`. Slug on OpenRouter = `openai/sora-2-pro`.
---

# sora-2-pro — OpenAI Sora 2 Pro via OpenRouter

Prerequisite: load `video-core` first.

## Status (April 2026)

Fully operational on OpenRouter. Sora 2 Pro is the strongest model in the suite for physics-heavy hero cinematics (fluid, cloth, shatter, collide), surreal/stylized scenes that still need to feel grounded, and long single-take coherence (12–20 s).

**One forward-looking note:** OpenAI's deprecations page lists `/v1/videos` and the `sora-2*` model family for shutdown on **September 24, 2026** (announced Mar 24, 2026). For Yoda.Digital, the practical implication is narrow: any campaign that needs to keep re-iterating Sora content past mid-2026 should plan a migration to Veo 3.1 (closest visual ceiling) or Wan 2.6 (for character + voice carry-over). Anything landing before then is fine.

## Where Sora wins outright

1. **Physics simulation** — fluid dynamics, cloth, deformable objects, multi-object collisions render more plausibly here than on the other three models.
2. **Long-take coherence** — 16–20 s single-take continuity is best in class.
3. **Surreal / dream cinematography** — heavy stylization that still reads as physically grounded.
4. **Reusable non-human Characters** — register a character asset server-side, reuse across many generations with strong consistency. Mascots, robots, abstract creatures.

For a hero "money shot" cinematic, Sora is often the correct routing call.

## Core parameters (OpenRouter top-level)

```json
{
  "model": "openai/sora-2-pro",
  "prompt": "…",
  "duration": 4 | 8 | 12,  // up to 16/20 in some routes
  "size": "1280x720" | "1920x1080" | "720x1280" | "1080x1920",  // REQUIRED if input_references present
  "seed": <int>,
  "generate_audio": true | false,
  "input_references": [{"type": "image_url", "image_url": {"url": "…"}}, …]
}
```

**Aspect/size grid:** only 16:9 and 9:16 are exposed (1280×720, 1920×1080, 720×1280, 1080×1920). No square / portrait-square / 4K through this route.

**Note:** `aspect_ratio` is generally NOT honored for Sora — use `size` directly.

## Sora-specific passthrough — ground truth from `vidgen models`

OpenRouter's `allowed_passthrough_parameters` for `openai/sora-2-pro` (verified April 2026):

| Passthrough key | Type   | Values                                | Purpose                                                                                 |
|-----------------|--------|---------------------------------------|-----------------------------------------------------------------------------------------|
| `quality`       | string | `standard` \| `hd` (typical)          | Quality tier — `hd` increases sample steps + cost. Use for hero shots, not iteration.   |
| `style`         | string | upstream Sora style preset name       | A high-level style hint passed to the OpenAI back-end. Free-form; verify allowed values via OpenAI's Sora docs. |

**Notably absent:** no `input_reference` passthrough (the OR top-level `input_references` field is the canonical path), no `remix_video_id` (the upstream Sora "edits" flow is not exposed via OpenRouter — for variations, re-submit with a fresh prompt + the same ref).

## Three production recipes

### 1. Hero physics shot

```bash
# Pre-resize the reference to match Sora's output size EXACTLY
magick brief/hero_object.png -resize 1920x1080^ -gravity center -extent 1920x1080 hero_1920.png
HERO=$(vidgen upload hero_1920.png)

JOB=$(vidgen submit \
  --model openai/sora-2-pro \
  --prompt "A crystal sphere drops onto a marble floor in slow motion. The sphere shatters into a thousand fragments that scatter across the polished surface, light refracting through each fragment, casting prismatic colors on the walls. 12 seconds of continuous slow-motion at 1/4 speed. Single warm key light from camera-right, deep ambient shadows. Style: shot on Arri Alexa 65, 100mm macro, hyperreal physics. Audio: deep resonant impact, glass tinkling reverb." \
  --ref "$HERO" \
  --size 1920x1080 --duration 12 \
  --tag spot:hero_physics)

vidgen wait "$JOB" --download
```

### 2. Non-human character with cross-shot continuity

Sora's "Characters" feature works for non-human characters (mascots, robots, abstract creatures). Once registered server-side, the same character appears consistently across generations.

```bash
# Generate once with a strong descriptive prompt to "set" the character
JOB1=$(vidgen submit \
  --model openai/sora-2-pro \
  --prompt "A friendly cobalt-blue robot mascot with rounded edges and large expressive yellow eyes, walking through a sunlit meadow. The robot waves at the camera." \
  --size 1280x720 --duration 8 \
  --tag char:bluebot)
vidgen wait "$JOB1" --download

# Subsequent shots reuse the same robot description verbatim
JOB2=$(vidgen submit \
  --model openai/sora-2-pro \
  --prompt "The same friendly cobalt-blue robot mascot with rounded edges and large expressive yellow eyes, now sitting at a wooden picnic table holding a coffee cup. Soft morning light." \
  --size 1280x720 --duration 8 \
  --seed 4242 \
  --tag char:bluebot)
vidgen wait "$JOB2" --download
```

For tighter character lock, use Sora's Characters feature directly via the OpenAI API; OpenRouter does not currently expose the character-registration endpoint.

### 3. Surreal / dream cinematography

```bash
JOB=$(vidgen submit \
  --model openai/sora-2-pro \
  --prompt "A vast chamber filled with floating books pages slowly drifting through warm golden air. Dust particles catch the light from a single high arched window. The camera moves slowly forward through the pages, occasionally brushing them aside. Style: Tarkovsky-influenced, deep amber palette, soft haze, contemplative pacing, no people. Audio: sparse piano notes, distant resonant hum." \
  --size 1920x1080 --duration 12 \
  --tag spot:dreamscape)

vidgen wait "$JOB" --download
```

## Hard limits

1. **NO HUMAN FACES IN INPUT REFERENCES.** Sora rejects any reference image containing a recognizable human face by default. Real-people access requires special enablement that is no longer broadly available.
2. **`size` MUST match the reference image WxH exactly.** A 1024×1024 ref with `size: "1280x720"` → request fails. Pre-resize with `magick … -resize WxH^ -gravity center -extent WxH ref.png` before upload.
3. **`aspect_ratio` is ignored.** Use `size` only for Sora.
4. **Seed determinism is weak.** Same seed + same params produces only loosely similar results. Don't rely on seed-lock for cross-clip continuity.
5. **No `audio` for custom-audio lip-sync.** Generate silent + dub, or route to Wan.
6. **Public-figure refusal.** Naming a real person triggers refusal. Don't try to work around it.
7. **API sunset is Sep 24, 2026 (upstream OpenAI).** Fine for current work; for campaigns iterating past mid-2026, plan a migration.

## Cost + latency (empirical, April 2026)

| Preset              | ~Latency  | ~USD / clip |
|---------------------|-----------|-------------|
| 8 s, 1280x720       | 90–150 s  | $0.80–$1.50 |
| 12 s, 1920x1080     | 150–240 s | $1.80–$3.00 |

Most expensive of the four models. Justifiable only for the Sora-specific strengths above.

## Migration checklist (to be done BEFORE September 24, 2026)

For every Sora generation in your archive:
1. `vidgen ls --model openai/sora-2-pro --json > sora_inventory.json`
2. Re-download to `$VIDGEN_HOME/outputs/` (most should already be local) — `vidgen download <id>` on each
3. For active campaigns, re-render the equivalent shots on Veo 3.1 with as-similar prompts, store as v2 in the campaign archive
4. Update any client-facing pipelines, automations, or stored prompts to reference `google/veo-3.1` instead of `openai/sora-2-pro`
5. Tag the migration in the ledger: `--tag migrated-from-sora:<old_id>`

## Decision flowchart

```
Is the delivery date past September 1, 2026?  ────► NEVER use Sora 2 Pro
Need RO/RU lip-synced dialogue?               ────► Wan 2.6
Need maximum visual polish?                   ────► Veo 3.1
Need cheap iteration?                         ────► Seedance 1.5 Pro
Need a one-off surreal physics money shot?    ────► Sora 2 Pro (THIS SKILL, briefly)
Need non-human character continuity?          ────► Sora 2 Pro OR Wan 2.6 r2v
```

## See also

- `video-core/references/SAFETY_AND_RIGHTS.md` — full deprecation timeline + migration guidance
- `sora-2-pro/references/DEEP_DIVE.md` — parameter annotations
