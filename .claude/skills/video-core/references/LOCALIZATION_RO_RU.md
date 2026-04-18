# LOCALIZATION_RO_RU — Romanian & Russian for AI video ads

## The uncomfortable truth (read this first)

None of the four models in this suite was trained primarily on Romanian or Russian speech data. Here's what the vendors actually disclose about supported dialogue languages:

| Model                        | Officially listed dialogue languages                                              | Romanian | Russian |
|------------------------------|-----------------------------------------------------------------------------------|----------|---------|
| `alibaba/wan-2.6`            | Chinese + English primarily; other langs via audio-driven lip-sync                | ❌       | ❌      |
| `google/veo-3.1`             | English-first on Vertex; multilingual prompt understanding                        | ⚠️       | ⚠️      |
| `bytedance/seedance-1-5-pro` | EN, ZH (Mandarin + Cantonese + Sichuanese), JA, KO, ES, PT, ID                    | ❌       | ❌      |
| `openai/sora-2-pro` ⚠️       | English-first                                                                     | ❌       | ❌      |

**No model reliably generates Romanian or Russian dialogue natively.** Expecting one to is the single most common cause of failed AI-video ad projects in our region.

## The three viable strategies

### Strategy 1 — Audio-driven lip-sync via Wan 2.6 `audio` (RECOMMENDED)

This is the ONLY path that gives you a native-looking RO/RU talking head without a separate post-production dub. Wan 2.6's dual-branch video+audio architecture accepts a pre-recorded audio track via the `audio` passthrough and locks the subject's lip motion to it — and crucially, the lip-sync is phoneme-energy-aware, not word-recognition-based, so Romanian and Russian phonemes that the model never explicitly saw still produce plausible mouth shapes.

Quality ceiling: 80–90% of the perceived naturalism of a human actor on a tight shot (medium close-up, 10–15 s clip). It breaks down on:
- Extreme close-ups where individual phoneme shapes are legible (mitigate: frame at medium shot or tighter than chest-level, not extreme close-up)
- Very fast speech (mitigate: target 140–160 WPM in the VO, slow but unhurried)
- Long, single-take dialogue >15 s (mitigate: cut at natural pauses, generate multiple 10 s clips, stitch)

See `REFERENCES.md` → "Wan 2.6 — the audio-driven lip-sync recipe" for the complete pipeline.

### Strategy 2 — Silent visuals + dubbed VO in post

The agency-safe fallback. Generate the video with `generate_audio: false` on Veo 3.1 / Seedance 1.5 Pro, then dub in post:

```bash
# 1. Generate silent clips on the model with the best visuals for your brief
JOB=$(vidgen submit \
  --model google/veo-3.1 \
  --prompt "Medium close-up of a woman speaking warmly to camera (mouth moves as if speaking; do NOT generate audio track). Soft window light, 50 mm lens. Silent." \
  --first talent.jpg \
  --generate-audio false \
  --duration 8 --resolution 1080p --aspect-ratio 16:9)

vidgen wait "$JOB" --download

# 2. Record/generate VO separately
elevenlabs tts --voice "Diana" --lang ro --text "Țara noastră merită…" -o vo.mp3

# 3. Mux in ffmpeg
ffmpeg -y -i $VIDGEN_HOME/outputs/${JOB}_0.mp4 -i vo.mp3 \
  -map 0:v -map 1:a -c:v copy -c:a aac -shortest \
  final_ro.mp4
```

Lip-sync accuracy: ~50–70%. Acceptable for:
- Wide shots and medium shots where mouth detail is ambiguous
- B-roll and product shots where no one is speaking
- Voice-over style ads where the VO is obviously off-screen narration

### Strategy 3 — Deliberate silent b-roll only

For product spots, scenic establisher shots, and lifestyle footage where no one speaks on camera, dialogue is not a problem at all. Use Veo 3.1 for polish, Seedance for cheap volume, Wan for references. Add a Romanian/Russian voice-over as a separate audio layer in post — the video never constrains the VO.

This is often the cleanest path for commercials under 15 seconds.

## Prompt language: what to write

### For Veo 3.1 and Sora 2 Pro

Write prompts in **English**. These models' prompt-understanding heads are English-centric; RO/RU prompts get weaker prompt-adherence. If the subject or setting has a specifically Romanian / Russian flavor, describe it in English:

```
Good:   "A woman in her early thirties wearing a traditional Moldovan ie blouse with red cross-stitch embroidery on the sleeves, standing in a sunflower field at golden hour."

Bad:    "O femeie tânără într-o ie tradițională moldovenească stă într-un lan de floarea-soarelui la apus."
```

### For Wan 2.6

Wan was trained bilingually (Chinese + English) and handles short CN keywords mixed into English prose particularly well. Romanian and Russian prose works but is weaker than English. Use `--pp alibaba:enable_prompt_expansion=true` — the prompt-expansion head translates and elaborates your brief in the model's strongest language internally before conditioning.

### For Seedance 1.5 Pro

English or Chinese. Romanian/Russian in the prompt will produce weaker results than a translated English version.

## On-screen text: never trust the model

All four models will produce gibberish on any on-screen text longer than 2–3 letters, and especially gibberish on Cyrillic. For every Romanian / Russian caption, brand mark, or kinetic-text element:

1. Generate the video without text in the prompt (and add `text, captions, titles, logos` to the negative prompt)
2. Composite text in post (After Effects, Resolve Fusion, ffmpeg `drawtext`, or even CSS if it's for web only)

Quick ffmpeg overlay for a social cutdown:

```bash
ffmpeg -y -i clip.mp4 \
  -vf "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:\
text='Cea mai bună cafea':fontcolor=white:fontsize=64:x=(w-tw)/2:y=h-120" \
  -c:a copy captioned_ro.mp4
```

For Cyrillic, ensure the font file supports it (DejaVu Sans, Noto Sans, Open Sans all do — NOT default Helvetica on older systems).

## Phoneme-level gotchas

### Romanian

- **â / î** — the central vowel [ɨ] is absent in most training sets. If the model synthesizes dialogue it comes out as a schwa [ə] or "ee". Route via audio.
- **ț / ș** — affricates [t͡s] / [ʃ]. Usually fine.
- **Diphthongs ea / oa** — often flattened by the model to single vowels. Route via audio.

### Russian

- **ы** — no close English analog. Consistently mispronounced if synthesized.
- **soft-sign palatalization** (мь, ть, нь) — routinely lost in model output; native speakers immediately flag it as an accent.
- **Stress patterns** — Russian stress is lexical and unpredictable; the model defaults to penultimate stress and gets ~40% wrong. Route via audio with a human or ElevenLabs-multilingual VO.

## VO generation — concrete recommendations

The VO chain we've validated in 2026 for Romanian / Russian ads:

| Provider                                    | RO quality | RU quality | Cost / 1k chars | Notes                                                 |
|---------------------------------------------|------------|------------|-----------------|-------------------------------------------------------|
| **ElevenLabs multilingual v2**              | 9/10       | 9/10       | ~$0.15          | Voices Diana, Ruxandra, Mihail (RO); Anya, Mikhail (RU). Natural prosody. |
| **Resemble Localize**                       | 8/10       | 8/10       | ~$0.25          | Voice-clone friendly; best for consistent spokesperson across spots.       |
| **Play.ht multilingual**                    | 7/10       | 8/10       | ~$0.10          | Cheaper but occasional prosody dips.                                        |
| **Human actor + USB-C studio mic**          | 10/10      | 10/10      | $25–150 / session | The gold standard for 30 s+ hero spots. Book via KinoPro Chișinău or similar. |

For a Moldovan client deliverable, the usual pattern is: ElevenLabs for the quick v1 review with the client, then a human actor re-recording the final locked script for air.

## Cultural rendering — avoid the AI tells

AI video generators produce a few uncanny-for-Moldova visual clichés:

1. **Generic "East European" women in headscarves** — not how a modern Moldovan talent looks. Prompt specifically: "a woman in her early thirties with chestnut shoulder-length hair, small gold stud earrings, cream linen blazer, walking casually."
2. **Soviet-era city backdrops** — the model defaults to St. Petersburg / Moscow brutalism for "Eastern European city." Say explicitly: "modern Chișinău rooftop café overlooking tree-lined Ștefan cel Mare boulevard, yellow marshrutka taxis passing in the blurred background."
3. **Ortodox iconography over-applied** — models attach Byzantine mosaics to any Romanian / Russian scene. Unless you want that, put `orthodox church, byzantine iconography, religious imagery` in the negative prompt.
4. **Latin-only signage** — if the environment has any visible text (shop signs, street signs, newspaper), the model will almost always render gibberish Latin script. Either: (a) prompt for no visible text / out-of-focus signage, (b) composite real signage in post.

## Russian market specifics

For Russian-targeted spots:
- Cyrillic script should always be added in post.
- The aesthetic default many clients want ("stylish, urban, modern Moscow / St. Petersburg") is well-served by Veo 3.1 and Seedance, both of which default to a light-cinema look that reads as contemporary Russian premium. Both over-index on "cold blue palette" for Russian cities — warm it deliberately if that's not the brief.
- For RU dialogue: Wan 2.6 + ElevenLabs RU voice is the current best pipeline.

## Sample brief → generated campaign (end-to-end)

Client: True Desé (True Desé is an existing Yoda.Digital client — premium Romanian-language product).
Deliverable: 15 s vertical spot (9:16) for Instagram Reels + 30 s 16:9 for YouTube pre-roll.
Language: Romanian, with Russian cutdown for the RU-speaking Moldova market.

```bash
# ---------- assets ----------
TALENT=$(vidgen upload brief/actress_v3.jpg)
PRODUCT=$(vidgen upload brief/bottle_hero.png)
ROOFTOP=$(vidgen upload brief/chisinau_rooftop_key.jpg)

# ---------- VO (RO + RU) ----------
elevenlabs tts --voice Diana --lang ro \
  --text "True Desé. Pentru orașul tău. Pentru gustul tău." -o vo_ro.mp3
elevenlabs tts --voice Anya --lang ru \
  --text "True Desé. Для твоего города. Для твоего вкуса." -o vo_ru.mp3
AUDIO_RO=$(vidgen upload vo_ro.mp3)
AUDIO_RU=$(vidgen upload vo_ru.mp3)

# ---------- 15 s vertical, RO ----------
JOB1=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "Medium close-up of the woman from the reference, sitting at a Chișinău rooftop café at golden hour. She holds the product bottle casually, smiles, then looks back to camera. Soft warm light, 35 mm look, subtle handheld energy. Silent ambient city hum. Audio provided externally." \
  --ref "$TALENT" --ref "$PRODUCT" --ref "$ROOFTOP" \
  --audio-url "$AUDIO_RO" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --pp alibaba:enable_prompt_expansion=true \
  --tag campaign:truedese --tag lang:ro --tag format:reel)

# ---------- 15 s vertical, RU (same visuals, different audio) ----------
JOB2=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "<same prompt as JOB1>" \
  --ref "$TALENT" --ref "$PRODUCT" --ref "$ROOFTOP" \
  --audio-url "$AUDIO_RU" \
  --aspect-ratio 9:16 --resolution 1080p --duration 15 \
  --pp alibaba:enable_prompt_expansion=true \
  --seed 4242 \
  --tag campaign:truedese --tag lang:ru --tag format:reel)

vidgen wait "$JOB1" --download && vidgen wait "$JOB2" --download

# ---------- 30 s 16:9 hero, RO — two 15 s segments stitched ----------
# (see CONSISTENCY.md for the frame-extraction + veo scene-extend recipe)
```

Total compute cost for the above: ~$4 on OpenRouter. Total delivery: one 15 s RO reel, one 15 s RU reel, and the plates for a 30 s YouTube cut.
