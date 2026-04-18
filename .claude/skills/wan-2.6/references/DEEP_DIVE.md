# DEEP_DIVE — Wan 2.6 parameter annotations

Authoritative source: Alibaba DashScope model-studio docs (for canonical parameters) + OpenRouter `/api/v1/videos/models` (for the exposed passthrough surface). Numbers below were verified April 2026.

## Request body — every field, every value

### `model` (required)

```
"alibaba/wan-2.6"
```

OpenRouter slug. The model is bilingually trained (Chinese primary, English strong secondary) on a multi-billion video corpus. Architecture: diffusion transformer (DiT) with a dedicated dual-branch audio-video head for the `audio`-driven path.

### `prompt` (required)

- Language: **English or Chinese** (or a mix) produce the best adherence. Romanian/Russian work but score ~20% lower on prompt adherence benchmarks. Mitigate with `enable_prompt_expansion: true`.
- Length: 2 to 2000 characters effective. Practical sweet spot: 150–500 chars.
- Chinese camera keywords work natively if you want to force the model toward cinematic vocabulary: `特写` (close-up), `远景` (wide shot), `空镜` (empty/establishing), `推拉` (dolly).

### `duration`

- Valid values: **5, 10, 15** (seconds)
- No other integers accepted
- Must be ≥ `audio` duration (+1 s safety buffer recommended)

### `resolution`

- Valid values: **720p, 1080p**
- No 4K support
- 720p is ~40% cheaper than 1080p — use for iteration

### `aspect_ratio`

- Valid values: **16:9, 9:16, 1:1, 4:3, 3:4**
- No 21:9 / 9:21 support (unlike Veo — use Veo for ultra-wide)

### `size` (optional, alternative to resolution + aspect_ratio)

- Format: `"WIDTHxHEIGHT"` (lowercase `x`)
- Valid pixel combinations: 1280x720, 720x1280, 1920x1080, 1080x1920, 960x720, 720x960, etc.
- Must exist in Wan's allowed grid; arbitrary sizes are rejected

### `seed`

- uint32 (0–4294967295)
- Same seed + same other params → similar but not pixel-identical output (Wan's sampling is not strictly deterministic)
- Useful for A/B prompt tweaks where you want "same visual space"

### `generate_audio`

- bool, default `true`
- Set `false` when you want silent video to dub in post
- When `audio` is provided, this flag is ignored (the provided audio IS the output audio)

### `input_references`

OpenRouter top-level. Each entry:
```json
{ "type": "image_url", "image_url": { "url": "https://…/subject.jpg" } }
```

Wan accepts up to 3 references. They are interpreted as asset (subject/product) references, with some style influence bleeding through. Image constraints:
- Formats: JPEG, JPG, PNG, BMP, WEBP
- No transparency (alpha channel rejected)
- Resolution: width and height both in [360, 2000] px
- File size: ≤10 MB
- Short side ≥720 px recommended for identity preservation

### `frame_images`

OpenRouter top-level. Each entry:
```json
{ "frame_type": "first_frame", "image_url": { "url": "https://…" } }
```

Wan primarily honors `first_frame`. The `last_frame` slot is accepted but not strictly enforced — the model may drift away from the target closing composition. For reliable first+last use Seedance or Veo.

### `provider.options.alibaba.parameters.audio` — the flagship

```json
{
  "provider": {
    "options": {
      "alibaba": {
        "parameters": {
          "audio": "https://…/vo.mp3"
        }
      }
    }
  }
}
```

- Formats: MP3, WAV, M4A
- File size: ≤25 MB
- Duration: up to 15 s (must match or fall within the clip's `duration`)
- Bitrate: ≥128 kbps recommended for clean phoneme edges
- Noise floor: aim for −60 dBFS background; room tone in the VO confuses the lip-sync
- **The model lip-syncs every mouth visible in the first-frame subject.** Multi-face refs get lip-sync applied to all faces — usually a mess. Crop to one speaker.

### `provider.options.alibaba.parameters.video_urls` — r2v mode

```json
{
  "video_urls": [
    "https://your-cdn/prior_hero.mp4",
    "https://your-cdn/character_loop.mp4"
  ]
}
```

- Up to 3 videos
- Each should be ≤30 MB, ≤30 s
- Wan extracts visual identity from all refs AND voice timbre from the first ref with audio
- When using r2v, do NOT also set `audio` — they conflict and the r2v voice wins
- Exact passthrough key may appear as `video_urls` or `reference_videos` depending on OpenRouter's mapping; verify with `vidgen models`

### `provider.options.alibaba.parameters.negative_prompt`

Free-text list of things to suppress. Standard agency default:

```
text, captions, subtitles, watermarks, logos, brand marks, distorted hands, extra fingers, oversaturated colours, low-resolution, jpeg artifacts, uncanny face, plastic skin, frozen mouth, stiff posture
```

### `provider.options.alibaba.parameters.shot_type`

- Values: `"single"` (default) | `"multi"`
- `multi` triggers auto-storyboarding: the model internally splits your prompt into 2–4 shots and cuts between them within the clip's `duration`
- Only effective when combined with `enable_prompt_expansion: true`

### `provider.options.alibaba.parameters.enable_prompt_expansion`

- bool, default `false`
- When `true`: an internal prompt-expansion head reads your brief and elaborates it in the model's strongest language (Chinese/English) before conditioning the diffusion head
- Critical for short briefs (<50 words) and for non-EN/CN prompts (RO/RU benefit massively)
- Slightly less precise on highly technical prompts (lens / grain / grade tags) — disable if you want the prompt honored verbatim

### `provider.options.alibaba.parameters.watermark`

- bool, default on the DashScope side — but OpenRouter exposes it as togglable
- Set to `false` for client deliverables. Leave `true` for internal testing / watermark-required contexts

## Response shape

### Submit (202 Accepted)

```json
{
  "id": "vid-abc123",
  "generation_id": "gen-vid-1776156300-XXXX",
  "polling_url": "https://openrouter.ai/api/v1/videos/vid-abc123",
  "status": "pending"
}
```

### Polling — in progress

```json
{
  "id": "vid-abc123",
  "generation_id": "gen-vid-…",
  "polling_url": "…",
  "status": "in_progress"
}
```

### Polling — completed

```json
{
  "id": "vid-abc123",
  "generation_id": "gen-vid-…",
  "polling_url": "…",
  "status": "completed",
  "unsigned_urls": [
    "https://openrouter.ai/api/v1/videos/vid-abc123/content?index=0"
  ],
  "usage": {
    "cost": 0.4950,
    "is_byok": false
  }
}
```

Download with the Bearer header:
```bash
curl -sSL "https://openrouter.ai/api/v1/videos/vid-abc123/content?index=0" \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -o out.mp4
```

Output format: MP4, H.264 High profile, AAC-LC stereo 44.1 kHz or 48 kHz, 24 fps.

## Known issues and workarounds

### Issue: Lip-sync flicker on r-rolled 'r' in Romanian

Observed in ~15% of RO generations with heavy rhotic content. The model interprets the rolled 'r' as mouth-open instead of the correct tongue-tip tap.

**Workaround:** smooth the VO's rolled-r envelope in the audio stem (gentle 200–400 Hz notch, −2 dB) before uploading. The mouth motion then defaults to a neutral shape, which reads as natural.

### Issue: Russian palatalization gets a "drawl"

Palatalized consonants (мь, ть, нь) sometimes produce a drawn-out mouth-pucker that looks uncanny.

**Workaround:** shoot the VO slightly slower (150 WPM instead of 170), so palatalized segments are ≥80 ms and the model has time to render a full lip-close.

### Issue: First frame ref drifts after ~5 seconds

Even with a strong `frame_images[first_frame]`, Wan tends to slowly shift facial proportions over the clip.

**Workaround:** For 15 s clips, generate as two 10-s clips (or one 10-s and one 5-s) and stitch with frame-anchor continuity. See `video-core/references/CONSISTENCY.md`.

### Issue: `audio` with gap/silence at start

The model lip-syncs starting from frame 0. If the audio has 0.5 s silence at the start, the mouth animation begins with a frozen closed mouth — looks artificial.

**Workaround:** trim leading silence to ≤100 ms: `ffmpeg -i vo.mp3 -af silenceremove=start_periods=1:start_silence=0.1:start_threshold=-50dB vo_trimmed.mp3`.

### Issue: `shot_type: "multi"` produces jarring cuts

When Wan auto-storyboards, cuts can feel abrupt without contextual lead-in.

**Workaround:** don't use `multi` for clips under 10 s — there's not enough budget for clean cuts. Use for 15 s only, and include explicit beat cues in the prompt ("At 0–5 s establish, at 5–10 s medium, at 10–15 s close-up").

## Quick reference card

```bash
# The canonical production command
vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "…" \
  --first ./ref.jpg \
  --audio-url ./vo.mp3 \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --pp alibaba:enable_prompt_expansion=true \
  --pp alibaba:negative_prompt="text, logos, frozen mouth" \
  --seed 4242 \
  --tag campaign:myclient

# Inspect what was actually sent
vidgen inspect <job_id>
```
