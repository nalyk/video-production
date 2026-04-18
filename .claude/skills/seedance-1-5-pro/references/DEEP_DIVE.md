# DEEP_DIVE — Seedance 1.5 Pro parameter annotations

Authoritative source: ByteDance Seed model documentation + BytePlus product page + OpenRouter `/api/v1/videos/models`. Verified April 2026.

## Architecture

Seedance 1.5 Pro is a joint audio-video diffusion model with a dual-branch design — visual generation and audio synthesis run in parallel with cross-attention for tight A/V alignment (BytePlus claims millisecond-level sync, which our tests roughly support for ≤8s clips). 24 fps H.264 + AAC output.

Native dialogue languages per ByteDance Seed: **English, Mandarin, Cantonese, Sichuanese, Japanese, Korean, Spanish, Portuguese, Indonesian.** Romanian and Russian are NOT on the list; treat them as silent-only.

## Request body — every field

### `model`

```
"bytedance/seedance-1-5-pro"
```

### `prompt`

- Language: English or Chinese strongest. Spanish/Portuguese/Korean/Japanese also strong.
- Length: ≤2000 chars effective.
- Camera vocabulary is unusually well-tuned: literal lens / move keywords execute reliably.

### `duration`

- Valid values: **5, 10, 12** (seconds)
- 12 s is the cap; for longer use frame-anchor stitching

### `resolution`

- **480p, 720p, 1080p**
- 480p is exposed for cheap thumbnail / mood iteration
- No 4K

### `aspect_ratio`

- **16:9, 9:16, 1:1, 4:3, 3:4**

### `seed`

- uint32
- Reasonable determinism (same seed + same params → ~90% similar visuals)

### `generate_audio`

- bool, default `true`
- When `false`: silent video — recommended for RO/RU dub-in-post
- Audio coverage: dialogue if implied, ambient SFX, mood music

### `input_references`

- Up to **2 images** (vs. 3 on Wan/Veo)
- Same shape: `{"type": "image_url", "image_url": {"url": "…"}}`
- Both treated as subject/asset references

### `frame_images`

- Both `first_frame` and `last_frame` honored cleanly
- Best dual-frame interpolation in the suite

### `provider.options.bytedance.parameters`

| Key                | Type   | Notes                                                                                   |
|--------------------|--------|-----------------------------------------------------------------------------------------|
| `camera_fixed`     | bool   | `true` = locked-off camera. Overrides any camera motion in prompt. Use for product shots |
| `generate_audio`   | bool   | Some routes expose here; top-level usually preferred                                    |
| `negative_prompt`  | string | Suppression text                                                                        |
| `watermark`        | bool   | Off by default on the API; verify per route                                             |

## Camera vocabulary that actually executes

Seedance interprets these literally — write them in the prompt and they happen:

| Move                          | Prompt phrasing example                                              |
|-------------------------------|----------------------------------------------------------------------|
| Orbit                         | "the camera orbits 90 degrees clockwise around the subject"           |
| Dolly-in                      | "smooth dolly-in at 15% per second"                                   |
| Dolly-out                     | "slow dolly-out, the subject staying centered"                        |
| Crane up                      | "the camera cranes up from waist-level to eye-level over 5 seconds"   |
| Crane down                    | "from overhead the camera cranes down to subject's eye-level"         |
| Tilt up / down                | "the camera tilts up 30 degrees, revealing the building above"        |
| Pan                           | "horizontal pan from left to right at 10% per second"                 |
| Push-in                       | "subtle 5% push-in over the duration of the clip"                     |
| Pull-back                     | "the camera pulls back to reveal the wider environment"               |
| Whip pan                      | "a fast whip pan from subject to product"                             |
| Locked off                    | "static locked-off camera, no movement"                               |

Use `--pp bytedance:camera_fixed=true` instead of writing "static locked-off" if you want to absolutely guarantee no motion (overrides prompt).

## Response shape

Identical to the OpenRouter canonical. `usage.cost` is consistently the lowest of the three production-ready models.

## Known issues + workarounds

### Issue: Romanian / Russian dialogue is unintelligible

Not in the trained dialect list. Output sounds like phonemic noise.

**Workaround:** generate silent (`--generate-audio false`), dub in post. For tighter RO/RU lip-sync, route to Wan 2.6.

### Issue: Camera moves can over-execute

Asking for "fast dolly-in" sometimes produces motion sickness. Asking for "subtle dolly-in" or "5% push-in" gives cleaner results.

**Workaround:** quantify the move. "10% per second" is more reliable than "moderate speed."

### Issue: Audio dual-branch drift on 10–12 s English dialogue

A/V alignment can drift by ~50 ms over a 12 s English dialogue clip — visible as a slight lip-sync slip near the end.

**Workaround:** keep dialogue takes at 5–8 s. For longer monologues, stitch shorter clips.

### Issue: Cross-clip identity drift

Without seed-lock and refs, identity drifts between generations.

**Workaround:** keep `--seed` constant + `--ref` consistent. For multi-shot continuity, frame-anchor stitch.

### Issue: 2-ref limit

If you have 3 anchors (talent + product + environment), prioritize:
1. Talent → first frame anchor (`--first`)
2. Product → primary ref (`--ref`)
3. Environment → describe in prose

OR: route to Wan 2.6 / Veo 3.1 which accept 3 refs.

### Issue: Watermark presence

Verify with `vidgen models` whether the OpenRouter route has `watermark` togglable. For client deliverables, ensure it's OFF.

## Quick reference card

```bash
# fast iteration at 720p
vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "…" \
  --aspect-ratio 9:16 --resolution 720p --duration 5 \
  --seed 4242 --tag iteration:variant1

# cinematic camera move
vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "the camera orbits 180 degrees clockwise around the subject…" \
  --first ./hero.jpg \
  --aspect-ratio 16:9 --resolution 1080p --duration 10

# locked-off product shot
vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "macro tabletop shot of …" \
  --first ./product.jpg \
  --aspect-ratio 1:1 --resolution 1080p --duration 8 \
  --pp bytedance:camera_fixed=true \
  --neg "text on label, hands, reflections"

# before/after
vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "smooth transformation from BEFORE to AFTER over 8 seconds, no cuts." \
  --first ./before.jpg --last ./after.jpg \
  --aspect-ratio 9:16 --resolution 1080p --duration 8 \
  --pp bytedance:camera_fixed=true
```
