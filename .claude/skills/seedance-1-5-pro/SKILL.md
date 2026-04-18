---
name: seedance-1.5-pro
description: ByteDance Seedance 1.5 Pro video generation via OpenRouter. Rank-#3 — fastest and cheapest production-ready model in the suite, richest camera vocabulary (orbit, dolly, crane, tilt all execute literally), native first+last frame interpolation, joint audio-video dual-branch architecture for tight A/V sync. Multilingual dialogue covers EN/ZH/JA/KO/ES/PT/ID + Cantonese/Sichuanese — Romanian and Russian NOT on the official list, so use for silent visuals + dub in post for RO/RU work. Use for: cheap mass A/B testing, cinematic camera moves, before/after transformations, b-roll, English-or-Spanish dialogue spots. Slug on OpenRouter = `bytedance/seedance-1-5-pro`.
---

# seedance-1.5-pro — ByteDance Seedance 1.5 Pro via OpenRouter

Prerequisite: load `video-core` first.

## Why Rank-#3 (and where it actually wins)

Seedance is the workhorse of the suite. It loses to Wan on RO/RU dialogue (no `audio`, no native RO/RU on dialect list) and loses to Veo on visual polish ceiling, but it wins outright on:

1. **Speed** — 30–60 s for a 5 s 1080p clip; ~2x faster than Wan, 3x faster than Veo. Critical when iterating prompts.
2. **Cost** — cheapest of the three ($0.18–$0.45 per clip). Use for mass A/B of framings and palettes, then re-render the lock on Wan or Veo.
3. **Camera vocabulary** — write camera moves literally ("orbit 90 degrees clockwise at 0.3 rev/s", "dolly-in at 15% per second", "crane up with 45° tilt") and Seedance executes them more reliably than the others.
4. **First+last frame interpolation** — both anchors are cleanly honored, making it the best choice for before/after style transformations.
5. **Joint audio-video dual-branch** — millisecond-level A/V alignment for English/Spanish/Mandarin dialogue.

## Core parameters (OpenRouter top-level)

```json
{
  "model": "bytedance/seedance-1-5-pro",
  "prompt": "…",
  "duration": 5 | 10 | 12,
  "resolution": "480p" | "720p" | "1080p",
  "aspect_ratio": "1:1" | "3:4" | "4:3" | "9:16" | "16:9" | "9:21" | "21:9",
  "size": "any of the supported pixel sizes",
  "seed": <int>,
  "generate_audio": true | false,
  "input_references": [{"type": "image_url", "image_url": {"url": "…"}}, …],
  "frame_images": [
    {"frame_type": "first_frame", "image_url": {"url": "…"}},
    {"frame_type": "last_frame",  "image_url": {"url": "…"}}
  ]
}
```

**Seedance has the most flexible aspect/size grid in the suite** — 7 aspect ratios, 21 supported pixel sizes, 480p/720p/1080p. Use it for any non-standard delivery (21:9 cinematic, 9:21 ultra-tall mobile, 3:4 print-style social).

## Seedance-specific passthrough — ground truth from `vidgen models`

OpenRouter's `allowed_passthrough_parameters` for `bytedance/seedance-1-5-pro` (verified April 2026) is intentionally narrow:

| Passthrough key   | Type | Values             | Purpose                                                            |
|-------------------|------|--------------------|--------------------------------------------------------------------|
| `watermark`       | bool | true \| false      | ByteDance watermark — confirm `false` for client deliverables.     |
| `req_key`         | string | upstream req tag | Internal request-tracking tag forwarded to ByteDance; rarely useful client-side. |

**That's it.** Notably absent from the OpenRouter route:

- ❌ **No `camera_fixed`** — the upstream ByteDance "lock the camera" knob is not exposed. To enforce a still composition you must put it in the prompt (e.g. "static locked-off camera, no movement, no zoom, no pan, no tilt") and accept that occasional micro-drift will still happen.
- ❌ **No `negative_prompt`** — there's no passthrough negative slot. Express negatives inline at the end of the prompt: `"… Avoid: text, captions, distorted hands."`
- ❌ **No `generate_audio` passthrough** — use the top-level `generate_audio` field instead.

## Five production recipes

### 1. Cinematic camera move (the killer use case)

```bash
HERO=$(vidgen upload brief/hero_subject.jpg)

JOB=$(vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "Wide shot of a sleek sports car parked on a coastal cliff at sunset. Over 10 seconds, the camera orbits 180 degrees clockwise around the car at car-roof height, ending on the driver-side rear quarter panel. Smooth continuous motion, no cuts. Golden hour warm sunlight, deep amber sky, ocean horizon in the background. Style: shot on Arri Alexa Mini, anamorphic 2.39:1 letterboxed within 16:9, Kodak 250D grain. Audio: subtle cinematic score, ocean waves, wind." \
  --first "$HERO" \
  --aspect-ratio 16:9 --resolution 1080p --duration 10 \
  --tag campaign:carbrand --tag spot:hero_orbit)

vidgen wait "$JOB" --download
```

### 2. Before/after transformation (dual-frame anchor)

```bash
BEFORE=$(vidgen upload brief/room_before.jpg)
AFTER=$(vidgen upload brief/room_after.jpg)

JOB=$(vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "Locked-off interior shot. Over 8 seconds the room transforms smoothly from the BEFORE state to the AFTER state. Furniture rearranges, walls re-paint, lighting shifts from cool morning to warm afternoon. Camera does not move; all motion is in the scene. Style: clean documentary realism. Negative: cuts, flicker, text." \
  --first "$BEFORE" --last "$AFTER" \
  --aspect-ratio 9:16 --resolution 1080p --duration 8 \
  --tag campaign:realestate)

vidgen wait "$JOB" --download
```

Because OpenRouter does not expose a `camera_fixed` passthrough for Seedance, the locked-off framing relies entirely on the prompt — repeat the constraint twice ("static locked-off camera, no movement" + at the end "Camera does not move; all motion is in the scene.") for best adherence.

### 3. Cheap iteration (mass A/B for prompt locking)

Generate 8 variants in parallel at 720p before committing the lock to Wan/Veo at 1080p:

```bash
PROMPT_BASE="A woman in her thirties walks through a sunlit Chișinău park in autumn. Mellow handheld camera, 35 mm. Style: Sony FX3 documentary look."

for i in 1 2 3 4 5 6 7 8; do
  vidgen submit \
    --model bytedance/seedance-1-5-pro \
    --prompt "$PROMPT_BASE Variant $i seed." \
    --aspect-ratio 9:16 --resolution 720p --duration 5 \
    --seed $((4242 + i * 1000)) \
    --tag iteration:variant$i --tag campaign:truedese &
done
wait

# Review all 8, pick winner, re-render at 1080p on Wan or Veo
```

Each clip ~$0.20 → 8 variants for ~$1.60.

### 4. Multilingual dialogue (EN, ZH, JA, KO, ES, PT, ID, Cantonese, Sichuanese)

```bash
JOB=$(vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "Medium close-up of a woman in her thirties speaking Spanish to camera with warm energy: 'Cada mañana, una taza diferente. Cada mañana, la misma calidad.' Soft window light, shallow DOF, 50mm. Style: Sony FX6, flat LUT." \
  --aspect-ratio 9:16 --resolution 1080p --duration 10 \
  --tag campaign:spaincoffee --tag lang:es)

vidgen wait "$JOB" --download
```

For RO/RU, generate silent and dub — see Recipe #5.

### 5. Silent generation for RO/RU dub-in-post

```bash
JOB=$(vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "Medium close-up of a woman in her thirties speaking warmly to camera (mouth moves as if speaking; do NOT generate audio track). Soft window light, shallow DOF, 50mm. Style: Sony FX6 flat LUT." \
  --aspect-ratio 9:16 --resolution 1080p --duration 10 \
  --generate-audio false \
  --tag campaign:truedese --tag dub:ro)

vidgen wait "$JOB" --download

# dub
ffmpeg -y -i "$VIDGEN_HOME/outputs/${JOB}_0.mp4" -i vo_ro.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -shortest \
  spot_ro.mp4
```

For tighter RO lip-sync, route to Wan 2.6 with `audio` instead.

## Limitations and gotchas

1. **No Romanian / Russian on the official dialect list.** Generated dialogue in those languages produces phonemic mush. Always go silent + dub for RO/RU.
2. **No multi-video reference (r2v).** Wan only.
3. **No `audio` for custom-audio lip-sync.** Wan only.
4. **Maximum 2 image references.** Wan and Veo support 3.
5. **12 s clip ceiling.** For longer assemblies, frame-anchor stitch.
6. **No camera-lock passthrough on this route.** To enforce a still frame, repeat the constraint in the prompt ("static locked-off camera, no movement"). Slight drift is still possible — accept it or stabilize in post.
7. **Audio dual-branch can introduce ~50 ms lip-sync drift on long takes (10–12 s)** in EN dialogue. Mitigate by keeping dialogue clips at 5–8 s.

## Cost + latency (empirical, April 2026)

| Preset                     | ~Latency  | ~USD / clip |
|----------------------------|-----------|-------------|
| 5 s, 720p                  | 30–45 s   | $0.18–$0.30 |
| 5 s, 1080p                 | 45–60 s   | $0.25–$0.40 |
| 10 s, 1080p                | 60–90 s   | $0.35–$0.55 |
| 10 s, 1080p + 2 refs       | 75–110 s  | $0.40–$0.65 |

Cheapest of the three production-ready models.

## Decision flowchart

```
Need RO/RU lip-synced dialogue?  ────► route to Wan 2.6 (not this skill)
Need maximum visual ceiling?     ────► route to Veo 3.1 (not this skill)
Need cinematic camera move?      ────► Seedance (THIS SKILL)
Need before/after transform?     ────► Seedance (THIS SKILL)
Need cheap mass iteration?       ────► Seedance at 720p (THIS SKILL)
Need EN/ES/PT dialogue?          ────► Seedance OR Veo 3.1
```

## See also

- `video-core/references/CONSISTENCY.md` — dual-frame anchor stitching
- `video-core/references/COMMERCIAL_PRESETS.md` — before/after preset
- `seedance-1.5-pro/references/DEEP_DIVE.md` — full parameter annotations
