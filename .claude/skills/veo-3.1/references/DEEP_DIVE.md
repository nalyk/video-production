# DEEP_DIVE — Veo 3.1 parameter annotations

Authoritative source: Google Vertex AI Veo 3.1 docs + OpenRouter `/api/v1/videos/models`. Verified April 2026.

## Architecture quick-reference

Veo 3.1 is a diffusion-transformer with a paired audio-synthesis head. Output is 24 fps H.264 + AAC. Asset references are encoded into a separate guidance pathway and weighted into the diffusion process across the entire clip duration.

The model invisibly stamps every output with **SynthID** (Google DeepMind's cryptographic watermark) — robust against re-encoding, frame extraction, and minor edits. Detectable via Google's classifier. Not removable.

## Request body — every field

### `model`

```
"google/veo-3.1"
```

OpenRouter slug. Other variants (`google/veo-3-fast`, `google/veo-2-experimental`) exist but have different capabilities — Veo 2 experimental is the only one that supports style references.

### `prompt`

- Language: **English** strongly preferred. Romanian/Russian prompts lose ~20–30% adherence.
- Length: ≤8000 chars effective.
- Sweet spot: 200–800 chars.
- Vertex docs recommend a structured pattern: `Subject + Action + Setting + Camera + Lighting + Style + Audio`.

### `duration`

- Valid values: **4, 6, 8** (seconds)
- No other integers accepted

### `resolution`

- Valid values: **720p, 1080p**
- 4K is supported on Vertex direct API but typically NOT exposed through OpenRouter — verify with `vidgen models | grep veo-3.1` for the current `supported_resolutions`

### `aspect_ratio`

- Valid values: **16:9, 9:16, 1:1**
- 4:3, 21:9, etc. NOT supported on Veo 3.1

### `seed`

- uint32
- Veo's seed determinism is moderate — same seed + same params produces visually similar but not pixel-identical output

### `generate_audio`

- bool, default `true`
- When `true`: Veo synthesizes an audio track including ambient SFX, music, and dialogue (if implied by prompt)
- When `false`: pure silent video; dub in post

### `input_references`

OpenRouter top-level. Each entry:
```json
{ "type": "image_url", "image_url": { "url": "https://…/asset.jpg" } }
```

- Up to **3 asset references**
- Type semantics on Veo 3.1: **asset only** (subject/character/product/environment)
- **Style references are NOT supported** on 3.1 (use Veo 2 experimental)
- Image constraints: JPEG, JPG, PNG; ≤7 MB; 1280–3840 px on the long side

### `frame_images`

OpenRouter top-level. Each entry:
```json
{ "frame_type": "first_frame" | "last_frame", "image_url": { "url": "…" } }
```

- Both first and last are honored — Veo handles arc interpolation cleanly
- Combine with `input_references` for first-frame anchor + ongoing subject reference

### `provider.options.google-vertex.parameters`

| Key                | Type    | Notes                                                                                |
|--------------------|---------|--------------------------------------------------------------------------------------|
| `negativePrompt`   | string  | camelCase per Vertex convention; CLI: `--neg "…"` translates here                    |
| `personGeneration` | string  | `allow` \| `allow_adult` \| `dont_allow`. **Required** for any scene with a person   |
| `enhancePrompt`    | bool    | Default `true` on Vertex; rewrites prompt internally for stronger conditioning       |
| `storageUri`       | string  | gs://… GCS URI for direct upload — rarely useful through OpenRouter                  |

`personGeneration` semantics:
- `dont_allow` — Veo refuses to generate people. Use for product-only spots.
- `allow_adult` — Veo generates adults; refuses children. **Standard commercial setting.**
- `allow` — Veo generates adults and children. Requires more permissive Google account; tighter content review.

### Scene-extend (likely passthrough — verify with `vidgen models`)

```bash
vidgen submit --model google/veo-3.1 \
  --pp google-vertex:video_url="https://…/prior_clip.mp4" \
  …
```

Veo's native scene-extend uses the LAST 1 second of the prior clip as the starting condition (not just a single frame), preserving lighting, motion vector, and ambient context. The seam is much cleaner than frame-anchor stitching.

The exact passthrough field name may be `video_url`, `extend_from_video`, or similar — `vidgen models | grep veo-3.1` returns the authoritative list.

## Response shape

Identical to the OpenRouter canonical (see `video-core/references/REFERENCES.md`).

The `usage.cost` for Veo is typically 2–4x Wan and 3–6x Seedance for the same duration/resolution.

## Known issues + workarounds

### Issue: Style refs ignored

Veo 3.1 ignores style refs. A moodboard image passed as `--ref` will be interpreted as a subject anchor (and the model may try to insert moodboard elements as subjects).

**Workaround:** Describe style in prose. Example:

> "Style: shot on Arri Alexa Mini, anamorphic lenses, Kodak 250D grain emulation, golden-hour warm amber palette, shallow depth of field, subtle horizontal lens flare."

For genuine style-transfer needs, switch to `google/veo-2-experimental` which supports style refs.

### Issue: 8 s ceiling on hero shots

A 30 s broadcast spot needs 4 chained clips. Each transition is a potential identity / lighting drift point.

**Workaround:** Use the scene-extend passthrough (above) instead of frame-anchor stitching — it preserves more context. For a 30 s spot, plan: 4 × 8 s with same `seed`, same 3 refs, scene-extend chain. Total ~$5 in compute.

### Issue: Romanian VO with Veo native audio

Veo will attempt RO if explicitly prompted, but the resulting audio sounds mid-Atlantic / accent-confused.

**Workaround:** Always set `--generate-audio false` for non-English VO scenes, and dub in post with ElevenLabs multilingual or human VO. For a tighter lip-sync option, use Wan 2.6 with `audio` instead.

### Issue: Person generation refusal

Even with `personGeneration: "allow_adult"`, Veo occasionally refuses prompts that mention specific physical characteristics (especially related to ethnicity, appearance, or age).

**Workaround:** Describe the person in neutral demographic terms ("a woman in her thirties") rather than overly specific terms. If a prompt is refused, try removing one descriptor at a time until it passes.

### Issue: SynthID can't be removed

Disclosed AI provenance is increasingly required (EU AI Act). Don't try to strip the watermark — instead, disclose AI use in deliverable copy and the platform-specific labelling features.

### Issue: First+last frame semantic mismatch

If the first and last frame images depict scenes that can't plausibly transition into each other in 8 s (e.g., daytime → night, indoor → outdoor across a wall), Veo produces a janky cut or a confused interpolation.

**Workaround:** Ensure transitionable framing. For a day-to-night transition, generate two separate clips with explicit prompted lighting at the boundary, then crossfade in post.

## Quick reference card

```bash
# canonical premium production command
vidgen submit \
  --model google/veo-3.1 \
  --prompt "…" \
  --ref ./talent.jpg --ref ./product.png --ref ./env.jpg \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult \
  --neg "blurry, jittery, oversaturated, distorted hands" \
  --pp google-vertex:enhancePrompt=true \
  --seed 4242 \
  --tag campaign:myclient

# scene-extend (when supported)
vidgen submit \
  --model google/veo-3.1 \
  --prompt "Continuation: the woman walks toward the window…" \
  --pp google-vertex:video_url="https://…/prior.mp4" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult --seed 4242

# silent + dub workflow
vidgen submit \
  --model google/veo-3.1 \
  --prompt "…" \
  --generate-audio false \
  --first ./talent.jpg --aspect-ratio 9:16 --resolution 1080p --duration 8 \
  --person-generation allow_adult
ffmpeg -y -i $VIDGEN_HOME/outputs/${JOB}_0.mp4 -i vo_ro.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -shortest spot_ro.mp4
```
