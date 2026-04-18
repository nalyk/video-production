# COMMERCIAL_PRESETS — production-tested ad templates

Every preset is a fill-in-the-blanks prompt structure plus a recommended model, duration, aspect, and pacing map.

Fill the `{{PLACEHOLDERS}}` with brief content. Every preset assumes `video-core/references/PROMPT_GRAMMAR.md` as the underlying grammar.

---

## 6-second bumper (pre-roll, Reels cold stop)

**Use for:** YouTube 6s bumpers, Instagram Reels scroll-stop, TikTok pre-feed.

**Model:** `bytedance/seedance-1-5-pro` (cheapest iteration) or `google/veo-3.1` (premium).
**Duration:** 6 s · **Aspect:** 9:16 vertical · **Resolution:** 1080p.

**Pacing:**
- 0.0–1.0 s — hook visual (the thing that stops the scroll)
- 1.0–4.5 s — product / brand reveal
- 4.5–6.0 s — CTA frame (logo + tagline composited in post)

```
Hook-frame vertical shot of {{SUBJECT}} in {{SETTING}}. At 0–1 s, {{HOOK_ACTION — a surprising or beautiful micro-moment}}. At 1–4 s, {{PRODUCT_REVEAL — how the product enters the frame}}. At 4–6 s, the product rests centered against {{NEUTRAL_BACKDROP}}. {{LIGHTING}}, {{PALETTE}}. 50 mm lens, slow 3 % push-in, eye-level. Silent — audio added in post. Style: shot on Arri Alexa Mini, Kodak 250D grain, shallow depth of field. Negative: text, captions, logos, watermarks.
```

---

## 15-second vertical spot (Instagram Reels / TikTok)

**Use for:** primary social deliverable; most commercial briefs start here.

**Model:** `alibaba/wan-2.6` if dialogue (RO/RU VO via `audio`); `google/veo-3.1` if pure visuals; `bytedance/seedance-1-5-pro` for cheap mass iteration.
**Duration:** 15 s · **Aspect:** 9:16 · **Resolution:** 1080p.

**Pacing:**
- 0.0–3.0 s — hook (scroll-stop moment)
- 3.0–9.0 s — story / benefit beat
- 9.0–13.0 s — product / brand demonstration
- 13.0–15.0 s — CTA frame

```
Medium close-up vertical of {{TALENT_DESCRIPTION}} in {{SETTING_CHISINAU_OR_RELEVANT}}. 

At 0–3 s, {{HOOK_BEAT — a surprising micro-action that stops the scroll}}.
At 3–9 s, {{STORY_BEAT — the emotional or narrative arc; one clear action}}.
At 9–13 s, {{PRODUCT_BEAT — subject interacts with product or product reveals itself}}.
At 13–15 s, {{CLOSING_FRAME — subject looks to camera, soft smile, product visible}}.

{{LIGHTING — e.g., golden hour, soft north window, warm practicals}}.
{{PALETTE — 3 color adjectives}}.
35 mm look, subtle handheld micro-movement, eye-level framing.
Audio: {{silent|provided externally via audio|ambient only}}.
Style: shot on Arri Alexa Mini, Kodak 250D grain, anamorphic flare subtle.
Negative: text, captions, logos, watermarks, distorted hands, extra fingers.
```

**Recommended flags:**
```
--model alibaba/wan-2.6 \
--aspect-ratio 9:16 --resolution 1080p --duration 15 \
--ref "$TALENT" --ref "$PRODUCT" \
--audio-url "$VO_RO" \
--pp alibaba:enable_prompt_expansion=true \
--seed 4242 \
--tag campaign:{{CLIENT}} --tag format:reel15 --tag lang:ro
```

---

## 30-second hero spot (YouTube pre-roll, broadcast TV)

**Use for:** flagship deliverable; 30 s is TV-standard and YouTube skippable-pre-roll optimum.

**Approach:** stitch 4×8 s Veo 3.1 clips using scene-extend, OR 3×10 s Wan 2.6 clips using frame-anchor continuity (see `CONSISTENCY.md`).

**Duration:** 30 s · **Aspect:** 16:9 · **Resolution:** 1080p.

**Classic 4-act structure:**
- 0–7 s — ATTENTION (world + problem)
- 7–15 s — INTEREST (product enters)
- 15–25 s — DESIRE (benefit lived out)
- 25–30 s — ACTION (CTA + brand)

Render each act as its own job, then stitch. See the end of this file for the full pipeline script.

---

## 60-second narrative / brand film

**Use for:** brand-reel, "about us" film, social media pillar content, Facebook primary video.

**Approach:** Veo 3.1 extend-chain — generate opener (8 s), extend (+8 s), extend (+8 s), … up to 6 chained clips. Alternatively: 6×10 s Wan clips with frame-anchor chain.

**Structure (Freytag-light):**
- 0–12 s — exposition (world setting, protagonist)
- 12–30 s — rising beats (what matters to the character; where the brand fits in)
- 30–45 s — turn (the moment of product use or realization)
- 45–54 s — resolution (life after; outcome)
- 54–60 s — brand lock-up (CTA frame, logo, URL)

---

## Testimonial / talking-head (Wan 2.6 killer use-case)

**Use for:** real-speaker quotes, founder pieces, influencer reads, customer stories.

**Model:** `alibaba/wan-2.6` with `audio`.
**Duration:** 10–15 s per clip; stitch for longer.

```
Medium close-up of {{TALENT}}, warm gaze direct to camera. They speak the provided dialogue with the natural cadence and expression the audio carries. Soft {{LIGHTING_DIR}} from {{SIDE}}-left, subtle catch-lights in the eyes, gentle smile lines at the corners of the mouth. {{ENVIRONMENT — a relevant, slightly out-of-focus background}}. 50 mm lens, eye-level, imperceptible handheld drift. Audio: provided externally (lip-sync to the audio). Style: Sony FX6 look, flat LUT with mild Kodak 2383 emulation. Negative: stiff mouth, frozen expression, glazed eyes, robotic posture.
```

**Flags:**
```
--model alibaba/wan-2.6 \
--first "$TALENT_HEADSHOT" --audio-url "$VO_TESTIMONIAL" \
--aspect-ratio 9:16 --resolution 1080p --duration 15 \
--pp alibaba:enable_prompt_expansion=true \
--tag spot:testimonial --tag client:{{CLIENT}}
```

---

## Product hero / tabletop shot

**Use for:** packshot intros, e-commerce product reveals, unboxing stylization.

**Model:** `google/veo-3.1` (cleanest product rendering) or `bytedance/seedance-1-5-pro` (cheap iteration).
**Duration:** 5–8 s · **Aspect:** 1:1 (IG feed) or 9:16 (Reels) or 16:9 (web).

```
Macro tabletop shot of {{PRODUCT — describe form, material, finish, size}}. The product sits on {{SURFACE}}. At 0–3 s, the camera orbits slowly 45 degrees clockwise around the product at product-eye-level. At 3–5 s, the camera pulls out 10 cm revealing {{CONTEXT_PROP}}. At 5–8 s, the camera settles into a hero frame with the product centered, light catching the {{HIGHLIGHT_DETAIL}}. 100 mm macro lens, shallow DOF (f/2.8 equivalent). {{LIGHTING — e.g., single diffused softbox camera-left, rim light behind}}. {{PALETTE}}. Audio: silent (ambient room tone only).  Negative: text on label, logos, visible branding (label is composited in post), reflections of hands or studio equipment.
```

---

## Before / After (transformation)

**Use for:** beauty, real estate, renovation, fitness.

**Model:** `bytedance/seedance-1-5-pro` with first + last frame anchors, or `google/veo-3.1` with `frame_images`.
**Duration:** 6–8 s · **Aspect:** 9:16 or 1:1.

```
At 0 s, the frame shows {{BEFORE_FRAME}}. Over 6 seconds, the scene transforms smoothly into {{AFTER_FRAME}}. The camera is locked off — motion comes entirely from {{SUBJECT}} changing, {{ELEMENTS_SHIFTING}}, lighting warming from cool morning to golden afternoon. Audio: a subtle rising ambient hum, then silence at the AFTER state. Style: clean documentary, minimal camera movement, natural light. Negative: obvious cuts, flickering, text.
```

**Flags:**
```
--model bytedance/seedance-1-5-pro \
--first "$BEFORE_FRAME" --last "$AFTER_FRAME" \
--aspect-ratio 9:16 --resolution 1080p --duration 8 \
--pp bytedance:camera_fixed=true
```

---

## UGC-style mock (pseudo-handheld authenticity)

**Use for:** social platforms where polished ads underperform vs. "real" content.

**Model:** any; Seedance cheapest for A/B.
**Duration:** 8–15 s · **Aspect:** 9:16.

```
Vertical phone-camera-POV of {{SUBJECT}}. The subject holds the phone and looks directly at it. Natural selfie framing from arm's length. Slight handheld shake, minor exposure flicker as the subject moves. Soft daylight from behind them. At 0–3 s they say "{{HOOK}}" while bringing the product into frame. At 3–10 s they demo {{USE_CASE}}. At 10–15 s they smile and nod to camera. Audio: naturalistic, slightly roomy. Style: iPhone 15 Pro native camera look, 1x lens, warm skin-tone cast. Negative: cinematic lighting, tripod stability, colour grade (must look unretouched), studio background.
```

---

## Kinetic type / motion-graphics frame plates

**Use for:** lyric-video style, data-viz backgrounds, title cards.

**Approach:** generate a CLEAN background video (no in-model text), composite all text in After Effects / Resolve Fusion / ffmpeg.

```
Abstract flowing {{TEXTURE — e.g., liquid gold, colored smoke, light leaks}} moving slowly from bottom-left to top-right across the frame. Rich {{PALETTE}}. No visible objects, no people, no text, no logos. Slight film grain. Style: analog 16mm film look, warm film base, slight gate weave. Negative: text, letters, words, captions, titles, logos, subjects, faces, animals.
```

---

## The 30-second hero pipeline (end-to-end script)

```bash
#!/usr/bin/env bash
# 30s_hero.sh — generates a 30 s spot as 4 chained 8 s Veo clips.
set -euo pipefail

CLIENT="truedese"
export OPENROUTER_API_KEY="${OPENROUTER_API_KEY:?must be set}"
WORK="$VIDGEN_HOME/campaigns/$CLIENT"
mkdir -p "$WORK"

# ---------- refs ----------
TALENT=$(vidgen upload brief/talent.jpg)
PRODUCT=$(vidgen upload brief/bottle.png)
ENV=$(vidgen upload brief/key_art.jpg)

# ---------- ACT 1 (0-7s): attention ----------
JOB1=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "$(cat prompts/act1_attention.md)" \
  --ref "$TALENT" --ref "$PRODUCT" --ref "$ENV" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --seed 4242 \
  --tag campaign:$CLIENT --tag act:1)
vidgen wait "$JOB1" --download

# ---------- ACT 2 (7-15s): interest, extended from act 1 ----------
# extract last frame of act 1
ffmpeg -y -i "$VIDGEN_HOME/outputs/${JOB1}_0.mp4" -sseof -0.1 -vframes 1 "$WORK/act1_last.jpg"
ANCHOR1=$(vidgen upload "$WORK/act1_last.jpg")

JOB2=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "$(cat prompts/act2_interest.md)" \
  --first "$ANCHOR1" \
  --ref "$TALENT" --ref "$PRODUCT" \
  --aspect-ratio 16:9 --resolution 1080p --duration 8 \
  --seed 4242 \
  --tag campaign:$CLIENT --tag act:2 --tag continuation-of:$JOB1)
vidgen wait "$JOB2" --download

# ---------- ACT 3, ACT 4: same pattern ----------
# … (repeat the pattern above for acts 3 and 4)

# ---------- stitch ----------
cd "$WORK"
printf "file '%s'\n" \
  "$VIDGEN_HOME/outputs/${JOB1}_0.mp4" \
  "$VIDGEN_HOME/outputs/${JOB2}_0.mp4" \
  "$VIDGEN_HOME/outputs/${JOB3}_0.mp4" \
  "$VIDGEN_HOME/outputs/${JOB4}_0.mp4" > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy hero30s.mp4

# ---------- dub RO VO ----------
ffmpeg -y -i hero30s.mp4 -i ../vo/ro_hero.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -shortest \
  hero30s_ro.mp4

echo "final: $WORK/hero30s_ro.mp4"
```

## Delivery spec cheat-sheet

| Channel                 | Aspect | Resolution | Max length | Codec / container | Audio                   |
|-------------------------|--------|------------|------------|-------------------|-------------------------|
| Instagram Feed          | 1:1    | 1080x1080  | 60 s       | H.264 MP4         | AAC 128kbps             |
| Instagram Reels         | 9:16   | 1080x1920  | 90 s       | H.264 MP4         | AAC 128kbps             |
| TikTok                  | 9:16   | 1080x1920  | 60 s       | H.264 MP4         | AAC 128kbps             |
| YouTube pre-roll        | 16:9   | 1920x1080  | 30 s       | H.264 MP4         | AAC 192kbps             |
| YouTube main            | 16:9   | 1920x1080  | —          | H.264 or ProRes   | AAC 192 or PCM 24-bit   |
| Facebook News Feed      | 1:1 or 16:9 | 1080p | 240 s      | H.264 MP4         | AAC 128kbps             |
| LinkedIn                | 16:9 or 1:1 | 1080p | 600 s      | H.264 MP4         | AAC 128kbps             |
| TV broadcast (MD / RO)  | 16:9   | 1920x1080  | 30 s       | ProRes 422 HQ     | 48 kHz stereo           |

All four video models output at 24 fps H.264 with AAC by default; no transcoding needed for social delivery. For Moldovan/Romanian TV broadcast, upconvert to ProRes 422 HQ with `ffmpeg -i in.mp4 -c:v prores_ks -profile:v 3 out.mov`.
