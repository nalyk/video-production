# DEEP_DIVE — Sora 2 Pro parameter annotations (deprecation-aware)

⚠️ This model's API shuts down **September 24, 2026.** Do not invest in deep tooling.

Authoritative source: OpenAI Videos API docs (still online as of April 2026, but marked deprecated) + OpenRouter `/api/v1/videos/models`.

## Architecture

Sora 2 Pro is a diffusion-transformer trained with a strong physics-prior. Its strengths — fluid dynamics, cloth, shatter / collide / flow — come from this prior. Its limits — face refusals, size-exact ref matching — come from OpenAI's safety + technical-validation layers.

Output: 24 fps H.264 + AAC.

## Request body — every field

### `model`

```
"openai/sora-2-pro"
```

Other slugs that may appear: `openai/sora-2`, `openai/sora-2-pro-2025-10-06`, `openai/sora-2-pro-2025-12-08`. All shut down on the same date.

### `prompt`

- Language: **English** strongly preferred. Other languages weak.
- Length: ≤2000 chars effective.

### `duration`

- Common values: **4, 8, 12** seconds
- Some routes expose 16 and 20 — verify with `vidgen models`

### `size`

- **Required when `input_references` is present.** Must EXACTLY match the reference image WxH.
- Common values: 1280x720, 1920x1080, 1024x1024, 720x1280, 1080x1920
- `aspect_ratio` is ignored — use `size`

### `resolution`

- 720p, 1080p
- Treated as a hint; `size` is canonical

### `seed`

- uint32, weak determinism (same seed + same params → loosely similar)

### `generate_audio`

- bool, default `true`
- Audio coverage: ambient SFX, music; dialogue OK in English

### `input_references`

- One image typically; up to 2 in some routes
- Same shape as the OpenRouter canonical: `{"type": "image_url", "image_url": {"url": "…"}}`
- **HARD LIMIT:** image must contain NO recognizable human faces (rejected by safety layer)
- **HARD LIMIT:** image WxH must equal `size` value

### `provider.options.openai.parameters`

| Key                | Notes                                                    |
|--------------------|----------------------------------------------------------|
| `input_reference`  | Server-side single-ref binding (OR usually maps top-level) |
| `remix_video_id`   | ID of a prior Sora video to remix (use Edits flow instead) |

## Pre-flight: size-matching reference images

Before any submit with a reference, resize the ref to the exact target dimensions:

```bash
# 1280x720 with center crop / letterbox if needed
magick brief/source.png -resize 1280x720^ -gravity center -extent 1280x720 ref_1280x720.png

# 1920x1080
magick brief/source.png -resize 1920x1080^ -gravity center -extent 1920x1080 ref_1920x1080.png

# 1024x1024
magick brief/source.png -resize 1024x1024^ -gravity center -extent 1024x1024 ref_1024x1024.png

# Verify
identify ref_1920x1080.png   # → ref_1920x1080.png PNG 1920x1080 …
```

If you don't have ImageMagick, the Pillow equivalent:

```python
from PIL import Image, ImageOps
im = Image.open("brief/source.png")
ImageOps.fit(im, (1920, 1080), Image.LANCZOS).save("ref_1920x1080.png")
```

## Response shape

Identical to the OpenRouter canonical. `usage.cost` is the highest of the four models.

## Known issues + workarounds

### Issue: Face-rejection on input_reference

A reference image with any recognizable human face is rejected outright.

**Workaround:** Use product / non-human / abstract refs. For human-character work, route to Wan 2.6 or Veo 3.1.

### Issue: Size mismatch

Most common 400 error: ref image WxH ≠ `size`. Pre-resize.

### Issue: Public-figure refusal

Don't name real people in prompts. The safety layer is strict.

### Issue: Cross-clip identity drift

Sora's seed is weak. Cross-shot character consistency requires either the Characters feature (non-human only) or detailed verbatim re-prompting of the character description.

### Issue: API sunset

September 24, 2026. Plan ALL Sora work to land before September 1, 2026 for a safety buffer. Do NOT iterate Sora content past that date.

## Quick reference card

```bash
# size-matched hero shot
magick brief/object.png -resize 1920x1080^ -gravity center -extent 1920x1080 ref.png
HERO=$(vidgen upload ref.png)

vidgen submit \
  --model openai/sora-2-pro \
  --prompt "…" \
  --ref "$HERO" \
  --size 1920x1080 --duration 12 \
  --tag use-by:2026-09-24

# silent dreamscape
vidgen submit \
  --model openai/sora-2-pro \
  --prompt "Surreal floating books in golden light, no people …" \
  --size 1920x1080 --duration 12 \
  --generate-audio false \
  --tag spot:dreamscape
```
