# PROMPT_GRAMMAR — the seven-slot cinematic prompt

A prompt that scores high on all four models has the same skeleton. Use it as a checklist.

## The seven slots

```
[1 SHOT TYPE] of [2 SUBJECT + APPEARANCE], [3 ACTION + BEAT TIMING].
[4 SETTING + TIME OF DAY]. [5 LIGHTING + PALETTE].
[6 CAMERA: lens, movement, framing]. [7 AUDIO: dialogue / SFX / score].
Style: [STYLE TAGS]. Negative: [NEGATIVE TAGS].
```

Each slot maps to controllable knobs in the diffusion U-Net's text-conditioning pathway. Skipping a slot lets the model invent it — usually badly.

### 1. Shot type (composition)

`extreme close-up` · `close-up` · `medium close-up` · `medium shot` · `cowboy shot` · `medium wide` · `wide shot` · `extreme wide / establishing` · `over-the-shoulder` · `point-of-view` · `Dutch angle` · `bird's eye / top-down` · `low angle hero shot`

### 2. Subject + appearance

Be **specific**: age range, ethnicity descriptor, hair (length+colour+texture), eyes, build, wardrobe (item + colour + material + condition), notable accessories. For products: brand-removed prop names ("a slim white ceramic vase, 18 cm tall, satin finish"). For RO/RU campaigns prefer "a woman in her thirties with chestnut hair" over named individuals.

### 3. Action + beat timing

Models follow at most **one subject-action + one camera-action** per ~3 seconds. Use beat markers:

```
At 0–2 s she lifts the cup. At 2–5 s she sips and smiles. At 5–8 s she sets it down.
```

Veo 3.1 and Seedance 1.5 Pro respect these timings most reliably; Wan and Sora interpret them loosely.

### 4. Setting + time of day

`golden hour`, `blue hour`, `civil twilight`, `harsh midday sun`, `overcast diffuse light`, `night with practicals`, `interior north window light`, `studio cyclorama`. State the **place** ("a Chișinău rooftop café overlooking Pushkin Street") rather than a generic ("a café").

### 5. Lighting + palette

Mention three things: **key light** quality, **palette** (3–5 colour adjectives or hex), **mood** word. Examples:
- `soft key from camera-left, warm amber + cool teal palette, melancholic`
- `single hard rim from behind, monochrome desaturated, foreboding`
- `flat ring light, candy palette of coral + mint + cream, playful`

### 6. Camera (lens + movement + framing)

Lens vocabulary all four models recognize: `14 mm ultra-wide`, `24 mm wide`, `35 mm`, `50 mm`, `85 mm portrait`, `135 mm telephoto`, `100 mm macro`, `anamorphic 2.39:1`. Movements: `static lockoff`, `slow push-in`, `slow pull-out`, `dolly left`, `dolly right`, `crane up`, `crane down`, `orbit clockwise`, `whip pan`, `handheld`, `gimbal walk-with`, `parallax tracking`. Frame rate is fixed at 24 fps; do not request "60 fps" — describe the *look* ("smooth slow motion at 0.5×") instead.

### 7. Audio

Three sub-fields:

```
DIALOGUE: <character>: "<line>" (calm, whisper, shout, sing-song)
SFX: <sound> at <timing>; <sound> at <timing>
SCORE: <genre/instrumentation>, <tempo>, fades <in/out at NN s>
```

If you do not want audio at all, write `Audio: silent.` — Veo and Seedance still emit subtle ambience otherwise.

### Style tags

Cinematography tags push the model toward film-grain looks:
`shot on Arri Alexa Mini`, `Kodak Vision3 500T grain`, `Cooke S4/i lenses`, `2-perf Super 35`, `bleach bypass`, `cross-process`, `Technicolor 3-strip`, `RED Helium 8K`, `IMAX format`, `silver halide print emulation`. Animation tags: `3D Pixar style`, `cel-shaded anime, Studio Ghibli palette`, `claymation 12 fps stop-motion`, `low-poly PSX 1998 aesthetic`.

### Negative tags

What to *not* see. All four models honour `negative_prompt` except Sora (where you bake "no X" into the positive prompt instead). Common negatives:

```
text, captions, watermarks, logos, brand marks, distorted hands,
extra fingers, low-resolution, jpeg artifacts, oversaturated,
cartoon (when going for photoreal), photorealistic (when going for stylized)
```

## A worked example

Bad:

> A woman drinks coffee in a cafe.

Good (scored 9/10 across all four):

> Medium close-up of a woman in her early thirties with chestnut wavy hair and a cream linen blazer, holding a small white espresso cup. **At 0–2 s** she raises the cup, **at 2–5 s** she sips and exhales softly with a faint smile, **at 5–8 s** she lowers it and looks off-frame left. A warm Chișinău rooftop café at golden hour, the city skyline soft and bokeh-rich behind her. Soft key light from camera-left, warm amber and dusty teal palette, contemplative mood. 50 mm lens, slow 5 % push-in, eye-level framing, anamorphic 2.39:1. Audio: ambient café murmur, a distant tram bell at 4 s, mellow bossa nova score at 90 BPM. Style: shot on Arri Alexa Mini, Kodak 250D grain, Cooke S4/i lenses. Negative: no text, no logos, no extra fingers, no oversaturation.

## Per-model nuances

- **Veo 3.1** — strongest at literal beat-timing. Put dialogue on its own line preceded by `Dialogue:`.
- **Sora 2 Pro** — strongest at *implied* physics ("the steam curls and dissipates"). Prompts can be longer; it absorbs detail well. Avoid the word "humans" — it triggers stricter content filters.
- **Wan 2.6** — bilingually trained; you can mix CN keywords for camera ("特写" = close-up) with English subject. Setting `enable_prompt_expansion:true` lets the model expand a 30-word brief into a multi-shot script automatically.
- **Seedance 1.5 Pro** — uses a richer camera vocabulary natively. Phrases like "the camera orbits 90 degrees clockwise around the subject" produce clean orbital shots without artefacts.
