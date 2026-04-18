---
name: veo-3.1
description: Google Veo 3.1 video generation via OpenRouter. Rank-#2 model — best raw visual polish in the suite, up to 3 subject/asset reference images, native first+last frame interpolation, scene-extend chaining for 30-60s+ assemblies, native English dialogue with tight lip-sync, mandatory invisible SynthID watermark. Use for: premium product hero shots, brand films, English VO commercials, scenes that need to extend beyond a single clip's 8s ceiling, and any cut where "this looks expensive" matters more than RO/RU dialogue. Slug on OpenRouter = `google/veo-3.1`.
---

# veo-3.1 — Google Veo 3.1 via OpenRouter

Prerequisite: load `video-core` first.

## Why Rank-#2

Veo 3.1 produces the most visually polished output of the four models — cinematic lighting, accurate physics, tight English lip-sync, photographic skin and fabric rendering. The trade-offs vs. Wan 2.6 (Rank-#1):

- **No `audio` for custom-audio lip-sync.** Veo synthesizes audio natively (English-best, multilingual passable). For RO/RU dialogue use Wan or dub in post.
- **Clip length capped at 4/6/8 s.** Longer-form content requires scene-extend chaining.
- **Prompt language effectively English.** Other languages lose adherence noticeably.
- **3 asset reference images max.** No style references on 3.1 (use Veo 2 experimental or describe style in prose).
- **SynthID watermark in every frame** — invisible, mandatory, traceable by Google. Not a deal-breaker, but be aware your output is provenance-tagged.

When Veo wins outright: premium product hero, English-VO commercial, brand film with scene-extend continuity, anything where lighting realism is non-negotiable.

## Core parameters (OpenRouter top-level)

```json
{
  "model": "google/veo-3.1",
  "prompt": "…",
  "duration": 4 | 6 | 8,
  "resolution": "720p" | "1080p" | "4K",
  "aspect_ratio": "16:9" | "9:16",
  "size": "1280x720" | "1920x1080" | "720x1280" | "1080x1920" | "3840x2160" | "2160x3840",
  "seed": <int>,
  "generate_audio": true | false,
  "input_references": [{"type": "image_url", "image_url": {"url": "…"}}, …],
  "frame_images": [
    {"frame_type": "first_frame", "image_url": {"url": "…"}},
    {"frame_type": "last_frame",  "image_url": {"url": "…"}}
  ]
}
```

**4K is exposed** for Veo 3.1 on OpenRouter (3840×2160 / 2160×3840), at 1.5× the 1080p rate. Aspect set is **only 16:9 and 9:16** on this route — no 1:1.

## Veo-specific passthrough — ground truth from `vidgen models`

OpenRouter's `allowed_passthrough_parameters` for `google/veo-3.1` (verified April 2026):

| Passthrough key      | Type   | Values                                       | Purpose                                                                                                                              |
|----------------------|--------|----------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| `personGeneration`   | string | `allow` \| `allow_adult` \| `dont_allow`     | Person-generation policy gate. **Set this for any scene with people.** CLI: `--person-generation allow_adult`.                       |
| `aspectRatio`        | string | `16:9` \| `9:16`                             | Alternative to top-level `aspect_ratio`.                                                                                             |
| `negativePrompt`     | string | free text                                    | What to suppress (camelCase per Vertex). CLI: `--neg "…"`.                                                                           |
| `enhancePrompt`      | bool   | true \| false                                | Internal prompt rewriting for stronger conditioning. CLI: `--enhance-prompt true`.                                                   |
| `conditioningScale`  | float  | 0.0–1.0 (typical 0.5–0.9)                    | **Strength of `input_references` adherence.** Higher = stricter ref-following. Pass via `--pp google-vertex:conditioningScale=0.85`. |

CLI:
```bash
vidgen submit --model google/veo-3.1 \
  --person-generation allow_adult \
  --neg "blurry, jittery, oversaturated" \
  --pp google-vertex:enhancePrompt=true \
  …
```

## Five production recipes

### 1. Premium product hero with 3 asset references

```bash
PRODUCT=$(vidgen upload brief/bottle_hero.png)
SETTING=$(vidgen upload brief/marble_table_key.jpg)
PALETTE=$(vidgen upload brief/moodboard_warm.jpg)

JOB=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "Macro tabletop shot of the product from the first reference, sitting on the marble surface from the second reference. The colour palette matches the third reference. The camera orbits 30 degrees clockwise around the product over 8 seconds, ending in a hero composition with rim light catching the bottle's curve. 100mm macro, shallow depth of field, single diffused softbox camera-left, warm rim light behind. Style: shot on Arri Alexa Mini, Kodak 250D grain. Audio: subtle ambient room tone." \
  --ref "$PRODUCT" --ref "$SETTING" --ref "$PALETTE" \
  --aspect-ratio 1:1 --resolution 1080p --duration 8 \
  --person-generation dont_allow \
  --neg "text on label, brand logos, hands, reflections of studio equipment" \
  --tag campaign:truedese --tag spot:hero_product)

vidgen wait "$JOB" --download
```

### 2. First+last frame interpolation (story arc in one clip)

```bash
OPEN=$(vidgen upload brief/open_frame.jpg)
CLOSE=$(vidgen upload brief/close_frame.jpg)

JOB=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "The scene transitions naturally from the opening composition to the closing composition over 8 seconds. Smooth continuous camera move, golden hour light remaining consistent, subjects flowing through the change naturally." \
  --first "$OPEN" --last "$CLOSE" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult)

vidgen wait "$JOB" --download
```

Veo handles first+last interpolation more reliably than Wan or Sora.

### 3. Scene extend (chaining 4×8s = 32s spot)

```bash
# Clip 1
JOB1=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "$(cat prompts/act1.md)" \
  --ref "$TALENT" --ref "$PRODUCT" --ref "$ENV" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult --seed 4242 \
  --tag campaign:hero30 --tag act:1)
vidgen wait "$JOB1" --download

# Extract last frame
ffmpeg -y -i "$VIDGEN_HOME/outputs/${JOB1}_0.mp4" -sseof -0.04 -vframes 1 act1_last.jpg
ANCHOR=$(vidgen upload act1_last.jpg)

# Clip 2 — first frame = clip 1's last frame, prompt continues the action
JOB2=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "$(cat prompts/act2.md)" \
  --first "$ANCHOR" --ref "$TALENT" --ref "$PRODUCT" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult --seed 4242 \
  --tag campaign:hero30 --tag act:2)
vidgen wait "$JOB2" --download

# … repeat for acts 3 + 4, then concat in ffmpeg
```

For a smoother extend on Veo, the passthrough `--pp google-vertex:video_url=<prior_clip_url>` may be exposed; verify via `vidgen models`. When available, that path uses the actual prior video (not a single frame) for continuity and produces the cleanest seams.

### 4. Silent visuals + dubbed RO VO

The standard path when you want Veo's polish but need Romanian dialogue:

```bash
JOB=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "Medium close-up of a woman in her thirties with chestnut shoulder-length hair, sitting at a Chișinău rooftop café at golden hour. She speaks warmly to camera (mouth moves naturally as if speaking; do NOT add a synthesized voice — silent video). Soft north-window light, shallow depth of field, 50 mm lens." \
  --first talent.jpg \
  --aspect-ratio 9:16 --resolution 1080p --duration 8 \
  --person-generation allow_adult \
  --generate-audio false \
  --tag campaign:truedese)

vidgen wait "$JOB" --download

# Dub in post
ffmpeg -y -i "$VIDGEN_HOME/outputs/${JOB}_0.mp4" -i vo_ro.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -shortest \
  spot_ro.mp4
```

Lip-sync accuracy in this mode: 50–70%. Acceptable for medium shots; visible drift on extreme close-ups. For tight lip-sync, route to Wan 2.6 instead.

### 5. English dialogue with native Veo audio

```bash
JOB=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "Medium close-up of a man in his forties wearing a dark grey turtleneck, speaking directly to camera in an even confident tone: 'In a year of more, we wanted to make less. Less ingredients. Less noise. Less fuss.' Soft warm window light from camera-left. Shot on Sony FX9, 50mm." \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult \
  --tag campaign:enmarket --tag lang:en)

vidgen wait "$JOB" --download
```

Veo's English lip-sync is the best in the suite — natural mouth motion, accurate phoneme timing, plausible sub-vocal beats.

## Limitations and gotchas

1. **Clip length is hard-capped at 4/6/8 s.** Anything longer requires scene-extend chaining.
2. **`personGeneration` is a hard policy gate.** `dont_allow` will refuse any scene with a person; `allow` (with children) requires more permissive accounts. Use `allow_adult` as the default for commercial work.
3. **No style references on 3.1.** Pass style via prose: "shot on … with … grain, … colour palette." Style refs were a Veo 2 experimental feature; not in 3.1.
4. **English-first prompt understanding.** Romanian/Russian prompts work but score noticeably lower on adherence. Translate to English unless the prompt itself describes a non-English scene where vocabulary matters.
5. **SynthID watermark.** Invisible, mandatory, designed to survive re-encoding. Not removable. Disclose AI use in client deliverables (see `video-core/references/SAFETY_AND_RIGHTS.md`).
6. **Asset refs are NOT style refs.** A "moodboard" image used as a `ref` will pull subject content from it (which is rarely what you want). Use prose for style.
7. **Aspect support is narrow:** 16:9, 9:16, 1:1 only. No 4:3, no 21:9. For ultra-wide cinematic, route to Wan or Seedance.

## Cost + latency (empirical, April 2026)

| Preset                     | ~Latency  | ~USD / clip |
|----------------------------|-----------|-------------|
| 4 s, 720p                  | 45–75 s   | $0.30–$0.50 |
| 6 s, 1080p                 | 60–120 s  | $0.55–$0.95 |
| 8 s, 1080p                 | 90–180 s  | $0.80–$1.50 |
| 8 s, 1080p + 3 refs        | 120–200 s | $0.90–$1.60 |

Veo 3.1 is the most expensive of the three production-ready models (Wan/Veo/Seedance). For iteration, start on Seedance at 720p, then re-render the locked beat on Veo at 1080p.

## See also

- `video-core/references/CONSISTENCY.md` — scene-extend chaining recipe
- `video-core/references/SAFETY_AND_RIGHTS.md` — SynthID, AI Act disclosure, person-generation policy details
- `veo-3.1/references/DEEP_DIVE.md` — full parameter annotations
