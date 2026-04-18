# REFERENCES — feeding OpenRouter the right images, frames, and clips

## Three input channels

On OpenRouter, all four models share three reference channels; which of them each model honours depends on the model itself (see the matrix below).

### A. `input_references[]` — subject / style / asset anchors

The general-purpose "make the output look like this" channel. Each entry is a content block:

```json
{
  "input_references": [
    { "type": "image_url", "image_url": { "url": "https://…/subject.jpg" } },
    { "type": "image_url", "image_url": { "url": "https://…/palette.jpg" } }
  ]
}
```

### B. `frame_images[]` — temporal anchors

For pinning a specific frame at the start or end of the clip. The model interpolates the motion between the anchors.

```json
{
  "frame_images": [
    { "frame_type": "first_frame", "image_url": { "url": "https://…/open.jpg" } },
    { "frame_type": "last_frame",  "image_url": { "url": "https://…/close.jpg" } }
  ]
}
```

### C. `provider.options.<slug>.parameters` — per-model assets (audio, video refs, etc.)

For inputs the generic schema doesn't model — most importantly Wan 2.6's `audio` for lip-sync, and Wan's r2v `video_urls[]`.

```json
{
  "provider": {
    "options": {
      "alibaba": {
        "parameters": {
          "audio": "https://…/vo.mp3",
          "video_urls": ["https://…/hero_shot.mp4", "https://…/brand_style.mp4"]
        }
      }
    }
  }
}
```

**Always verify the exact parameter name for your chosen model** via `vidgen models` — the `allowed_passthrough_parameters` list is authoritative.

## Per-model acceptance

| Channel                     | Wan 2.6               | Veo 3.1                  | Seedance 1.5 Pro     | Sora 2 Pro ⚠️               |
|-----------------------------|-----------------------|--------------------------|----------------------|------------------------------|
| `input_references` (asset)  | ✅ up to 3            | ✅ up to 3               | ✅ up to 2           | ⚠️ non-human only; size-matched |
| `input_references` (style)  | ⚠️ via `enable_prompt_expansion` | ❌ (unsupported in 3.1)  | ⚠️ via prompt        | ❌                           |
| `frame_images` (first)      | ✅                    | ✅                       | ✅                   | ✅                           |
| `frame_images` (last)       | ⚠️ partial            | ✅                       | ✅                   | ⚠️                           |
| Video refs (r2v)            | ✅ `video_urls[≤3]` via passthrough | ⚠️ scene-extend one clip | ❌                   | ⚠️ `remix_video_id`          |
| Audio ref (lip-sync)        | ✅ `audio` via passthrough      | ❌                     | ❌                   | ❌                           |

## Universal preparation checklist

1. **Match aspect to the generation.** Pre-letterbox a 4:3 reference to 16:9 if the job is 16:9. Otherwise the model will either crop or invent borders.
2. **Match resolution ≥ target.** 720p ref for 1080p output is borderline; prefer ≥1080 px on the short side.
3. **One subject per image.** Tight crops. The model assumes the dominant figure is the subject of interest.
4. **Neutral, even lighting** on subject refs (unless the ref IS the desired look). Dramatic light gets baked into every frame.
5. **Zero text, zero watermarks, zero captions** in refs. All four models reproduce visible text faithfully, frame after frame.
6. **Public URL + auto-expire.** Use `vidgen upload <path>` — it uploads to litterbox (72h), 0x0.st, or tmpfiles (fallback chain), caches the URL by SHA-1, and returns the direct URL. Never paste a URL that contains a private share-token.

## The `vidgen upload` pipeline

```bash
URL=$(vidgen upload ./brief/hero.jpg)   # returns once, then cached
echo "$URL"   # -> https://litter.catbox.moe/xyz123.jpg
```

On subsequent runs with the same local file, the CLI reads `~/.local/share/vidgen/refs/<sha1>.url` and skips the upload. Rotate local files (or delete the cache directory) to force a new URL when the old one expires.

## Per-model deep notes

### Wan 2.6 — the audio-driven lip-sync recipe (the killer feature)

Wan is the **only** model in the four with an `audio` parameter that locks the subject's lips to a pre-recorded audio track. This is the professional path for Romanian and Russian commercials because none of the four models synthesize RO/RU dialogue reliably.

End-to-end:

```bash
# 1. Record VO externally (ElevenLabs multilingual v2, Resemble, or a human actor).
#    Romanian voices available on ElevenLabs as of early 2026: "Diana", "Mihail", "Ruxandra".
#    Russian: "Anya", "Mikhail", "Natasha".
elevenlabs tts --voice "Diana" --lang ro \
  --text "Cea mai bună cafea din Chișinău — True Desé." \
  --output vo.mp3

# 2. Measure the track length — Wan's duration must be >= VO length,
#    rounded up to the nearest supported value (5, 10, or 15).
DUR_RAW=$(ffprobe -v error -show_entries format=duration -of csv=p=0 vo.mp3)
DUR=$(python3 -c "import math, sys; d=float(sys.argv[1]); [print(v) for v in [5,10,15] if v>=d][:1] or print(15)" "$DUR_RAW")

# 3. Upload the talent headshot and the VO
HERO=$(vidgen upload brief/talent_headshot.jpg)
AUDIO=$(vidgen upload vo.mp3)

# 4. Generate
JOB=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "Medium close-up of the woman from the reference, warm gaze to camera, soft smile. North-window light, anamorphic 2.39:1. Audio: provided externally." \
  --first "$HERO" \
  --audio-url "$AUDIO" \
  --aspect-ratio 16:9 --resolution 1080p --duration $DUR \
  --tag campaign:truedese --tag spot:hero15s)

vidgen wait "$JOB" --download
```

Wan's lip-sync accuracy is phoneme-aware: even for Romanian phonemes that the model wasn't explicitly trained on, the mouth shape still tracks energy, voicing, and formant structure well enough to pass for naturalistic in a 10–15 s commercial.

### Veo 3.1 — asset refs + scene extension

Veo 3.1 accepts up to 3 asset-type references via `input_references`. They are NOT style references (a legacy Veo 3.1 limitation — use Veo 2 experimental for style refs). Think of them as "this is the character / this is the product / this is the mascot."

```bash
CHAR=$(vidgen upload brief/mascot.png)
PROD=$(vidgen upload brief/product_hero.png)
ENV=$(vidgen upload brief/env_key_art.jpg)

JOB=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "The mascot character sits at a café table holding the product. The environment matches the third reference. Soft morning light, 50 mm lens." \
  --ref "$CHAR" --ref "$PROD" --ref "$ENV" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --person-generation allow_adult)

vidgen wait "$JOB" --download
```

To extend past 8 s, chain jobs with `scene extend`. The clip's last second is used as the seed for the next generation, preserving background, lighting, and mood. The OpenRouter passthrough for this is `--pp google-vertex:video_url=<URL_of_prior_clip>` (check `vidgen models` for the exact key).

### Seedance 1.5 Pro — dual-frame anchors + camera language

Seedance respects both `frame_images[first_frame]` and `frame_images[last_frame]`, which is the cleanest way to anchor a story arc.

```bash
OPEN=$(vidgen upload brief/open_frame.jpg)
CLOSE=$(vidgen upload brief/close_frame.jpg)

JOB=$(vidgen submit \
  --model bytedance/seedance-1-5-pro \
  --prompt "The camera orbits 90 degrees clockwise around the subject, from the opening composition to the closing composition. Soft warm sunset light." \
  --first "$OPEN" --last "$CLOSE" \
  --aspect-ratio 21:9 --resolution 1080p --duration 10)
```

Seedance's camera vocabulary is richer than the other three — write the move literally ("orbit 90 degrees clockwise", "dolly-in at 15 % per second", "crane up with 45° tilt") and it executes. Use `--pp bytedance:camera_fixed=true` to force a locked shot when you want the frame still.

### Sora 2 Pro — size matching is not optional

Sora REQUIRES the reference image resolution to equal the `size` parameter. If the ref is 1024×1024 and the job asks for `size: "1280x720"`, the request fails. Pre-resize with ImageMagick or Pillow before uploading.

```bash
# Resize to exact Sora dimensions before upload
magick brief/hero.png -resize 1280x720^ -gravity center -extent 1280x720 hero_1280x720.png
HERO=$(vidgen upload hero_1280x720.png)

JOB=$(vidgen submit \
  --model openai/sora-2-pro \
  --prompt "…" \
  --ref "$HERO" \
  --size 1280x720 --duration 8 \
  --tag deprecated:true --tag use-by:2026-09-24)
```

Remember: Sora rejects human faces in the input reference by default. Use a product shot, a non-human character, or a heavily stylized avatar. Real-person access requires opt-in enablement which is not generally available.

## Frame extraction — for multi-shot consistency

Use `ffmpeg` to pull a representative frame from a previous generation as the anchor for the next:

```bash
ffmpeg -y -i $VIDGEN_HOME/outputs/<prev_job>_0.mp4 -vf "select=eq(n\,179)" -vframes 1 anchor.jpg
NEXT_ANCHOR=$(vidgen upload anchor.jpg)
```

For a 24 fps 8-s clip, frame 179 is the last frame (fractional index 7.46). Use this as the next clip's `--first` to stitch together a seamless longer sequence.

## Ref storage discipline

Long-running agency projects benefit from versioning refs:

```
brief/
├── talent/
│   ├── v1_diana_headshot.jpg
│   └── v2_diana_headshot_retouched.jpg
├── product/
│   ├── bottle_hero.png
│   └── packaging_dark_bg.png
├── style/
│   └── moodboard_anamorphic_warm.jpg
└── frames/
    ├── shot_01_first.jpg
    ├── shot_01_last.jpg
    ├── shot_02_first.jpg
    └── …
```

Tag every `vidgen submit` with the ref version in use (`--tag refs:v2`), so `vidgen ls --tag refs:v2` recovers exactly which clips used which references — essential when a client says "the mascot looked off in the third spot."
