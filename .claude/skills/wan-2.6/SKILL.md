---
name: wan-2.6
description: Alibaba Wan 2.6 video generation via OpenRouter. Top-ranked model for Romanian & Russian commercials because it is the only one on OpenRouter that accepts a pre-recorded audio track (passthrough `audio` key) and lip-syncs the subject to it — the professional path for RO/RU VO. Also supports multi-shot single-call output via `shot_type=multi`. Use for: RO/RU ads with dialogue, multi-shot spots (5–15 s), commercials where you supply your own VO. Slug on OpenRouter = `alibaba/wan-2.6`.
---

# wan-2.6 — Alibaba Wan 2.6 via OpenRouter

Prerequisite: load `video-core` first.

## Why this is Rank-#1 for our work

Wan 2.6 is the only model in the suite with three unique capabilities that matter for Moldovan agency briefs:

1. **`audio` lip-sync** — supply an MP3/WAV of a Romanian or Russian voice-over, and Wan locks the subject's lips to that audio. Phoneme-energy-aware, so RO/RU phonemes the model never saw still produce plausible mouth motion.
2. **Multi-shot single call** — set `shot_type: "multi"` + `enable_prompt_expansion: true` and Wan auto-storyboards a 5–15 s clip into multiple cuts internally.
3. **Audio-driven lip-sync at 1080p** — the only model in the suite that locks lips to your VO at full broadcast resolution.

## Core parameters (OpenRouter top-level)

```json
{
  "model": "alibaba/wan-2.6",
  "prompt": "…",
  "duration": 5 | 10 | 15,
  "resolution": "720p" | "1080p",
  "aspect_ratio": "16:9" | "9:16",
  "size": "1280x720" | "1920x1080" | "720x1280" | "1080x1920",
  "seed": <int>,
  "generate_audio": true | false,
  "input_references": [{"type": "image_url", "image_url": {"url": "…"}}, …],
  "frame_images": [{"frame_type": "first_frame", "image_url": {"url": "…"}}]
}
```

Aspect/size set: **only 16:9 and 9:16** are exposed via OpenRouter for Wan 2.6. Square / 4:3 / 3:4 require a different route.

## Wan-specific passthrough — ground truth from `vidgen models`

OpenRouter's `allowed_passthrough_parameters` for `alibaba/wan-2.6` (verified April 2026):

| Passthrough key            | Type    | Values                        | Purpose                                                                                                 |
|----------------------------|---------|-------------------------------|---------------------------------------------------------------------------------------------------------|
| `audio`                    | string  | public https URL              | **The killer feature** — audio file URL to drive lip-sync. Clip `duration` must be ≥ audio length.      |
| `negative_prompt`          | string  | free text                     | What to suppress.                                                                                       |
| `enable_prompt_expansion`  | bool    | true \| false                 | Internal prompt-expansion head — best bilingual bridge for RO/RU briefs.                                |
| `shot_type`                | string  | `single` \| `multi`           | `multi` auto-storyboards (best with `enable_prompt_expansion: true`).                                   |
| `size`                     | string  | `1280x720` etc.               | Alternative to top-level `size`.                                                                        |

Use via `vidgen` CLI — convenience flags auto-map to the correct passthrough keys:

```bash
vidgen submit --model alibaba/wan-2.6 \
  --audio-url ./vo_ro.mp3 \             # → audio
  --neg "text, logos" \                 # → negative_prompt
  --enhance-prompt true \               # → enable_prompt_expansion
  …

# raw passthrough escape hatch
vidgen submit --model alibaba/wan-2.6 \
  --pp alibaba:shot_type=multi \
  --pp alibaba:enable_prompt_expansion=true \
  …
```

**Not exposed via OpenRouter for Wan** (despite being in upstream DashScope docs):
- `video_urls` for r2v multi-video reference — use upstream DashScope or a different route
- `watermark` toggle — never watermarked on this route
- `audio` (the upstream name) — OpenRouter normalized it to `audio`; the CLI handles the mapping

## Five production-tested recipes

### 1. Romanian talking-head testimonial (the headline use case)

```bash
TALENT=$(vidgen upload brief/talent_v2.jpg)
elevenlabs tts --voice Diana --lang ro \
  --text "De la primul gust am știut. True Desé nu e doar o cafea — e o oprire în mijlocul zilei." \
  -o vo_testimonial.mp3
AUDIO=$(vidgen upload vo_testimonial.mp3)

JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "Medium close-up of the woman from the reference, warm direct gaze to camera, speaking with quiet confidence. Soft north-window light from camera-left, subtle catch-lights in the eyes. Background: out-of-focus Chișinău rooftop café at golden hour. 50 mm lens, eye-level, imperceptible handheld drift. Audio: provided externally. Style: Sony FX6, flat LUT with mild Kodak 2383 emulation." \
  --first "$TALENT" \
  --audio-url "$AUDIO" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --pp alibaba:enable_prompt_expansion=true \
  --pp alibaba:negative_prompt="text, captions, robotic posture, stiff mouth" \
  --tag campaign:truedese --tag spot:testimonial --tag lang:ro)

vidgen wait "$JOB" --download
```

### 2. Multi-shot product spot in a single call

```bash
JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "A Chișinău rooftop café at golden hour. A woman in her thirties wearing a cream linen blazer approaches the table, sits down, picks up a True Desé coffee cup, takes a slow sip, smiles softly, looks off toward the city skyline, then back to camera. Mellow bossa nova soundtrack at 90 BPM, subtle ambient café murmur." \
  --aspect-ratio 16:9 --resolution 1080p --duration 15 \
  --pp alibaba:shot_type=multi \
  --pp alibaba:enable_prompt_expansion=true \
  --seed 4242 \
  --tag campaign:truedese --tag spot:multishot)

vidgen wait "$JOB" --download
```



### 3. Multi-shot auto-storyboard (single call, multiple internal cuts)

```bash
JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "A Chișinău rooftop café at golden hour. A woman in her thirties wearing a cream linen blazer approaches the table, sits down, picks up a True Desé coffee cup, takes a slow sip, smiles softly, looks off toward the city skyline, then back to camera. Mellow bossa nova soundtrack at 90 BPM." \
  --aspect-ratio 16:9 --resolution 1080p --duration 15 \
  --pp alibaba:shot_type=multi \
  --enhance-prompt true \
  --seed 4242 \
  --tag campaign:truedese --tag spot:multishot)

vidgen wait "$JOB" --download
```

The `shot_type:multi + enable_prompt_expansion:true` combo lets Wan internally split the brief into a 3–4 shot sequence within the 15 s budget.

### 4. Dual-language (RO + RU) same-visual pair

Generate the visual once, re-generate with different audio:

```bash
# Seeded visual base — RO
JOB_RO=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "$PROMPT_SHARED" \
  --first "$TALENT" \
  --audio-url "$AUDIO_RO" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --seed 4242 \
  --tag lang:ro)

# Same seed + same visual prompt + RU audio → near-identical visuals
JOB_RU=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "$PROMPT_SHARED" \
  --first "$TALENT" \
  --audio-url "$AUDIO_RU" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --seed 4242 \
  --tag lang:ru)

vidgen wait "$JOB_RO" --download &
vidgen wait "$JOB_RU" --download &
wait
```

### 5. Audio-to-video (image + beat, no talking)

Drive a lip-sync-style mouth animation to a music track for a lyric-style cutdown:

```bash
MUSIC=$(vidgen upload music/track_30s.mp3)
HERO=$(vidgen upload brief/singer_v1.jpg)

JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "Close-up of a woman singing intensely to camera. Stage-lighting mood, backlit, rim light catching her hair. Audio: provided. Music-video aesthetic, slow-motion feel." \
  --first "$HERO" --audio-url "$MUSIC" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --tag spot:music)

vidgen wait "$JOB" --download
```

## Limitations and gotchas

1. **Duration must be ≥ `audio` length.** If the VO is 12 s, request `duration: 15`. If the VO exceeds the clip, trailing audio is cut and lip-sync drifts on the final second.
2. **Image refs must be ≤10 MB, dimensions 360–2000 px, JPEG/PNG/BMP/WEBP (no transparency).** Pre-resize large refs.
3. **Multi-shot (`shot_type:multi`) only activates with `enable_prompt_expansion:true`.** Setting one without the other silently collapses to single-shot.
4. **Romanian in the prompt is weaker than English.** Use `enable_prompt_expansion:true` for prompt-translation benefit, but write the brief in English for best adherence.
5. **No first+last frame interpolation.** Only first frame. For start→end arcs use Seedance or Veo.
6. **15 s is the max duration.** For longer spots, chain with frame-anchor continuity (see `video-core/references/CONSISTENCY.md`).
7. **Lip-sync accuracy breaks down on extreme close-up** (mouth fills more than 1/3 of the frame). Stay at medium close-up or wider for best results.

## Cost + latency (empirical, April 2026)

| Preset                     | ~Latency  | ~USD / clip |
|----------------------------|-----------|-------------|
| 5 s, 720p                  | 40–60 s   | $0.18–$0.30 |
| 10 s, 1080p                | 90–150 s  | $0.40–$0.65 |
| 15 s, 1080p, multi-shot    | 120–180 s | $0.55–$0.85 |
| 10 s, 1080p + `audio`  | 90–150 s  | $0.45–$0.70 |

Route production iteration through 720p, then re-render the lock at 1080p.

## Decision flowchart

```
Need RO/RU dialogue with lip-sync? ────────► Wan 2.6 + audio  (THIS SKILL)
Need 30 s+ length?              ────────► Veo 3.1 (scene extend)
Need maximum visual polish?     ────────► Veo 3.1
Need fast cheap iteration?      ────────► Seedance 1.5 Pro
Need one-off surreal hero frame?────────► Sora 2 Pro (⚠️ deprecated, use by Sep 2026)
```

## See also

- `video-core/references/LOCALIZATION_RO_RU.md` — language-specific strategies
- `video-core/references/REFERENCES.md` — the full `audio` recipe
- `video-core/references/CONSISTENCY.md` — frame-anchor stitching for cross-clip continuity
- `wan-2.6/references/DEEP_DIVE.md` — parameter-by-parameter annotations
