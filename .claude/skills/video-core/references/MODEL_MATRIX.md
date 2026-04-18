# MODEL_MATRIX — feature & limits grid (verified live April 2026)

All four models are routed through `POST https://openrouter.ai/api/v1/videos` with the same canonical request body. Per-model controls ride on `provider.options.<slug>.parameters`. Everything below was verified against the live `GET /api/v1/videos/models` endpoint on April 14, 2026 — run `vidgen models` yourself for a current snapshot.

## Live model identifiers

| Rank | OpenRouter slug                | Provider slug    | Canonical version             | Best for                                                       |
|-----:|--------------------------------|------------------|-------------------------------|----------------------------------------------------------------|
| **1**| `alibaba/wan-2.6`              | `alibaba`        | `alibaba/wan-2.6-20260327`    | RO/RU lip-sync via `audio` passthrough; multi-shot single call |
| **2**| `google/veo-3.1`               | `google-vertex`  | `google/veo-3.1-20260320`     | Premium polish; 4K supported; conditioningScale ref control    |
| **3**| `bytedance/seedance-1-5-pro`   | `bytedance`      | `bytedance/seedance-1-5-pro-20260320` | Widest aspect grid; cheapest; camera vocabulary in prompt |
| **4**| `openai/sora-2-pro`            | `openai`         | `openai/sora-2-pro-20260320`  | Physics, surreal hero shots; OpenAI sunset Sep 24, 2026        |

⚠️ Note the Seedance slug uses **hyphens, not dots**: `seedance-1-5-pro` (NOT `seedance-1.5-pro`).

## Resolution × aspect × size grid

| Model                         | Resolutions          | Aspect ratios                          | Notable sizes                                          |
|-------------------------------|----------------------|----------------------------------------|--------------------------------------------------------|
| `alibaba/wan-2.6`             | 720p, 1080p          | 16:9, 9:16                             | 1280×720, 1920×1080, 720×1280, 1080×1920               |
| `google/veo-3.1`              | 720p, 1080p, **4K**  | 16:9, 9:16                             | …+ 3840×2160, 2160×3840                                |
| `bytedance/seedance-1-5-pro`  | 480p, 720p, 1080p    | **1:1, 3:4, 4:3, 9:16, 16:9, 9:21, 21:9** | 21 supported pixel sizes from 480×480 to 2520×1080 |
| `openai/sora-2-pro`           | 720p, 1080p          | 16:9, 9:16                             | 1280×720, 1920×1080, 720×1280, 1080×1920               |

**Key takeaways:**
- Need **square (1:1)** or **ultra-wide (21:9)** or **ultra-tall (9:21)** → only Seedance.
- Need **4K** → only Veo 3.1.
- Need **portrait OR landscape AND nothing else** → any model.

## Passthrough surface — verified live

Run `vidgen models` for the authoritative current list. As of April 14, 2026:

### `alibaba/wan-2.6` — `provider.options.alibaba.parameters`
| Key                        | What it does                                                      | CLI shortcut                       |
|----------------------------|-------------------------------------------------------------------|------------------------------------|
| `audio`                    | URL of an audio file to drive lip-sync — **the killer feature**   | `--audio-url ./vo.mp3`             |
| `negative_prompt`          | Free-text suppression                                              | `--neg "text, logos"`              |
| `enable_prompt_expansion`  | Internal prompt-rewrite head (best bilingual bridge for RO/RU)    | `--enhance-prompt true`            |
| `shot_type`                | `single` \| `multi` (multi auto-storyboards)                       | `--pp alibaba:shot_type=multi`     |
| `size`                     | Alternative to top-level `size`                                    | (use top-level `--size`)           |

### `google/veo-3.1` — `provider.options.google-vertex.parameters`
| Key                  | What it does                                                       | CLI shortcut                                |
|----------------------|--------------------------------------------------------------------|---------------------------------------------|
| `personGeneration`   | `allow` \| `allow_adult` \| `dont_allow` — required for people     | `--person-generation allow_adult`           |
| `aspectRatio`        | Alternative to top-level `aspect_ratio`                            | (use top-level `--aspect-ratio`)            |
| `negativePrompt`     | camelCase suppression                                              | `--neg "blurry"`                            |
| `enhancePrompt`      | Internal prompt rewrite                                            | `--enhance-prompt true`                     |
| `conditioningScale`  | 0.0–1.0 — **adherence strength to `input_references`**             | `--pp google-vertex:conditioningScale=0.85` |

### `bytedance/seedance-1-5-pro` — `provider.options.bytedance.parameters`
| Key          | What it does                                  | CLI shortcut                       |
|--------------|-----------------------------------------------|------------------------------------|
| `watermark`  | Toggle ByteDance watermark                    | `--pp bytedance:watermark=false`   |
| `req_key`    | Internal request-tracking tag (rarely useful) | `--pp bytedance:req_key=mycampaign`|

That's the entire passthrough surface for Seedance on OpenRouter. **No `camera_fixed`, no `negative_prompt`, no `generate_audio` passthrough** — express those constraints in the prompt or via top-level fields.

### `openai/sora-2-pro` — `provider.options.openai.parameters`
| Key       | What it does                                 | CLI shortcut                  |
|-----------|----------------------------------------------|-------------------------------|
| `quality` | `standard` \| `hd` (more sample steps + cost) | `--pp openai:quality=hd`     |
| `style`   | High-level style preset (verify allowed names with OpenAI Sora docs) | `--pp openai:style=cinematic` |

## Capability grid (capabilities ≠ passthrough — these reflect what the model can do via the canonical request body)

| Capability                         | Wan 2.6                       | Veo 3.1                          | Seedance 1.5 Pro             | Sora 2 Pro            |
|------------------------------------|-------------------------------|----------------------------------|------------------------------|-----------------------|
| Text-to-video                      | ✅                            | ✅                               | ✅                           | ✅                    |
| Image-to-video (subject ref)       | ✅ via `input_references`     | ✅                               | ✅                           | ✅                    |
| First frame anchor                 | ✅                            | ✅                               | ✅                           | ✅                    |
| Last frame anchor                  | ⚠️ partial                    | ✅                               | ✅ (cleanest dual-frame)     | ⚠️                    |
| Multiple subject references        | up to 3                       | up to 3                          | up to 2                      | 1; size-matched        |
| Custom audio for lip-sync          | ✅ `audio` passthrough         | ❌                               | ❌                           | ❌                    |
| Native audio synthesis             | ✅                            | ✅ (best EN dialogue)            | ✅ (joint A/V dual-branch)   | ✅                    |
| Multi-shot in one call             | ✅ via `shot_type:multi`      | ⚠️ via prompt                    | ⚠️ via prompt                | ⚠️ via prompt         |
| 4K output                          | ❌                            | ✅                               | ❌                           | ❌                    |
| Reference-adherence strength knob  | ❌                            | ✅ `conditioningScale`           | ❌                           | ❌                    |
| Watermark                          | None on this route            | **SynthID** invisible mandatory  | Toggleable                   | Visible on consumer; API varies |

## Live pricing (USD per second, OpenRouter post-routing, April 14, 2026)

| Model                         | Rate (USD/sec)                                                                | Example: 8 s 1080p |
|-------------------------------|--------------------------------------------------------------------------------|--------------------|
| `alibaba/wan-2.6`             | t2v 480p $0.04 / 720p $0.08 / 1080p $0.12 · i2v 720p $0.10 / 1080p $0.15      | $0.96–$1.20        |
| `google/veo-3.1`              | $0.40/s with audio · $0.20/s silent · $0.60/s 4K with audio · $0.40/s 4K silent | $3.20 (audio) / $1.60 (silent) |
| `bytedance/seedance-1-5-pro`  | Token-based: $0.0000024/token (with audio), $0.0000012/token (silent)         | ~$0.20–$0.45 typical |
| `openai/sora-2-pro`           | 720p $0.30/s · 1080p $0.50/s                                                  | $4.00              |

**Implications for budgeting a 30-s spot:**
- Iterate on Seedance 720p: ~$2 for 10 variants.
- Lock 5 cuts on Wan 1080p i2v with audio: ~$7.50 (5 × 10 s × $0.15).
- Hero shot on Veo 1080p with audio: ~$3.20.
- **Total: ~$13 in compute** for a complete 30 s campaign's plates.

(Earlier estimates in this matrix were significantly under for Veo and Sora — corrected against the live `pricing_skus` field.)

## Throughput envelopes (empirical, ±30%)

| Model                         | Latency (5 s, 1080p)  |
|-------------------------------|------------------------|
| `bytedance/seedance-1-5-pro`  | 30–60 s                |
| `alibaba/wan-2.6`             | 60–180 s               |
| `google/veo-3.1`              | 60–180 s               |
| `openai/sora-2-pro`           | 90–240 s               |

## Decision flowchart

```
Need RO/RU lip-synced dialogue?         → alibaba/wan-2.6 + --audio-url
Need 4K output?                         → google/veo-3.1
Need 1:1, 21:9, 9:21, 4:3, or 3:4?      → bytedance/seedance-1-5-pro
Need premium polish + scene extend?     → google/veo-3.1
Need cheap fast iteration?              → bytedance/seedance-1-5-pro at 480p/720p
Need physics / surreal hero shot?       → openai/sora-2-pro
Need character + voice carry-over?      → wan-2.6 r2v requires upstream DashScope; not OR
                                          (workaround: tight ref + seed lock on Veo 3.1)
```

## Anti-patterns (corrected from earlier doc versions)

- ❌ Calling Wan with `audio_url` — the OR key is `audio`, not `audio_url` (the CLI maps `--audio-url` → `audio` correctly).
- ❌ Calling Wan with `enhance_prompt` — the OR key is `enable_prompt_expansion` (CLI maps `--enhance-prompt`).
- ❌ Calling Seedance with `--neg` or `camera_fixed` passthrough — neither exists. Use prompt-side negatives and prompt-side camera locks.
- ❌ Asking Wan or Sora for a square (1:1) clip — only Seedance handles 1:1 on this routing.
- ❌ Estimating Veo 3.1 1080p at $1/clip — actual is $3.20 for an 8 s clip with audio.
- ❌ Building a Wan r2v pipeline — the `video_urls` passthrough is not exposed on this OpenRouter route.
- ❌ Using the dotted Seedance slug — it's `seedance-1-5-pro`, hyphens.
