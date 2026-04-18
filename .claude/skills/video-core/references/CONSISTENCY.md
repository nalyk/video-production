# CONSISTENCY — keeping characters, wardrobe, palettes & products aligned across shots

## The consistency problem

A 30-second commercial is 4–6 cuts. Unless every cut shares identity anchors, the viewer registers "different person" between shot 1 and shot 2 even if the prompt was identical. There are four tactics that actually work on today's models.

## Tactic 1 — Lock the seed

Simplest, strongest when it applies. A fixed `seed` with otherwise-fixed parameters produces similar visual output. Use for: A/B variants of the same shot, slight prompt tweaks on the same beat.

```bash
vidgen submit --model alibaba/wan-2.6 --seed 4242 --prompt "… v1" …
vidgen submit --model alibaba/wan-2.6 --seed 4242 --prompt "… v2" …
```

Limitation: seed-locking only works when ALL parameters match. Change the `duration` or `aspect_ratio` and the seed's effect is scrambled. Not deterministic across different models.

## Tactic 2 — Reuse a frame as the next anchor

The professional path for continuity. Extract the final (or representative) frame of clip N, upload it, and use it as the `first_frame` or asset reference for clip N+1.

```bash
# extract frame 179 (= frame 7.46 of a 24 fps 8 s clip) from the previous generation
ffmpeg -y -i "$VIDGEN_HOME/outputs/${JOB_A}_0.mp4" \
  -vf "select=eq(n\,179)" -vframes 1 "${VIDGEN_HOME}/refs/anchor_${JOB_A}.jpg"

ANCHOR=$(vidgen upload "$VIDGEN_HOME/refs/anchor_${JOB_A}.jpg")

JOB_B=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "The same woman from the reference continues speaking. She turns her gaze to window-left, smiles." \
  --first "$ANCHOR" \
  --audio-url "$AUDIO_RO" \
  --aspect-ratio 9:16 --resolution 1080p --duration 10 \
  --tag continuation-of:"$JOB_A")
```

This is how you stitch a 30 s spot from 4×8 s Veo clips, or 3×10 s Wan clips.

## Tactic 3 — Asset references (subject / product / environment)

Supply an explicit reference for each thing that must stay identical.

| Type                  | Model that handles best            | Notes                                                        |
|-----------------------|------------------------------------|--------------------------------------------------------------|
| Character face        | Veo 3.1 (3 asset refs), Wan 2.6 (3 refs) | Provide neutral studio portrait + 3/4 profile if possible   |
| Product / packaging   | Veo 3.1 best, Wan second           | Hero shot against neutral bg; model reproduces the form      |
| Environment / location| Veo 3.1 with env-as-ref            | A key art frame or location scout photo                      |
| Wardrobe              | Prompt-side only (no dedicated ref)| Detailed prompt: "cream linen blazer, navy jeans, white sneakers" |

**Veo 3.1 warning:** `referenceType: "asset"` only. Style refs are not honoured in 3.1 (use Veo 2 experimental or describe style in prose).

## Tactic 4 — Use Wan 2.6 reference-to-video (r2v) for cross-clip character + voice carry-over

Wan's unique superpower: pass up to 3 existing video clips and it extracts both visual identity AND voice timbre from them. Perfect for a repeat-character campaign where you already have hero clip 1 rendered.

```bash
# earlier hero clip becomes the identity reference for clip 2
JOB2=$(vidgen submit \
  --model alibaba/wan-2.6 \
  --prompt "The same woman from the reference video, now in a different outfit, walking through a sunlit park at golden hour. She hums softly." \
  --pp alibaba:videos=["https://…/hero_clip_1.mp4"] \
  --aspect-ratio 16:9 --resolution 1080p --duration 10 \
  --tag campaign:truedese --tag char:diana)
```

(Exact `video_urls` passthrough field name — verify via `vidgen models` for the current Wan slug.)

## The identity brief — a pre-flight checklist

Before any multi-shot campaign, write a one-page identity brief and keep it in `brief/identity.md`:

```markdown
# Identity Brief — True Desé campaign

## Talent
- Actress: Diana (placeholder). Age range 30–34. Chestnut wavy shoulder-length hair. Subtle gold stud earrings. Warm expressive eyes.
- Wardrobe hero: cream linen blazer, white cotton tee, navy straight-leg jeans, off-white leather sneakers, slim gold watch.
- Wardrobe B (b-roll): charcoal knit sweater, olive canvas pants.

## Product
- True Desé bottle: 250 ml, slim cylindrical, matte cream label with dark green "TD" monogram, natural cork stopper.

## Environment hero
- Chișinău rooftop café overlooking Ștefan cel Mare boulevard. Golden hour. Warm string lights, vintage Tolix chairs, herbs in terracotta pots.

## Palette
- Primary: cream (#EFE6D3), warm amber (#C9976B)
- Secondary: dusty teal (#6BA8A0), soft charcoal (#3C3A39)
- Negative: saturated red, bright primary colours

## Lens grammar
- Hero: 50 mm, slow 5% push-in, eye-level.
- B-roll: 35 mm handheld micro-movement, waist-level.
- Product: 100 mm macro, shallow DOF.

## Audio
- Score: mellow bossa nova, 90 BPM.
- RO VO: Diana (ElevenLabs multilingual v2).
- RU VO: Anya (ElevenLabs multilingual v2).
```

Every submit call copies the relevant fields as prompt hints. The identity brief is the ground truth; the prompts are just phrasings of it.

## Per-model consistency recipes

### Wan 2.6

1. Render shot 1 with `--first <talent.jpg> --ref <product.png> --ref <env.jpg>` and pin `--seed 4242`.
2. For shot 2: extract a representative frame from shot 1, upload as `--first`, keep all other refs AND the seed.
3. For shot 3+: Either continue with frame-chain, OR switch to r2v mode with the prior MP4 as a `video_urls` passthrough.

### Veo 3.1

1. Render hero shot (up to 8 s) with `--ref <character.jpg> --ref <product.jpg> --ref <env.jpg>` — pins identity with 3 asset anchors.
2. To extend past 8 s: use `scene extend` via `--pp google-vertex:video_url=<prior_clip_url>`. The last second of the prior clip becomes the seed, preserving everything automatically.
3. For a different beat in the same character: re-use the same 3 refs with a new prompt + same seed. ~85% consistent.

### Seedance 1.5 Pro

1. Render shot 1 with `--first <open.jpg> --last <close.jpg>`. Both frames explicitly pin the composition arc.
2. For shot 2: use the close frame of shot 1 as the `--first` of shot 2.
3. For cross-shot character consistency: keep up to 2 images via `--ref` (subject + wardrobe/style anchor).

### Sora 2 Pro

1. Size-match the reference image to the job size exactly.
2. Use the same seed (when exposed) + same size + same prompt structure across shots.
3. Sora's "Characters" feature (non-human only) is the cleanest cross-generation identity anchor for mascots — register a character asset once, reuse across many generations. Not available for humans.
4. **Deprecation caveat:** do not use Sora for a campaign you'll iterate on past September 2026.

## Wardrobe continuity — the details that betray AI

These visual details flicker most on multi-shot campaigns. Explicitly lock each one in the prompt:

- **Jewelry** — "the same small gold stud earrings, the same thin gold wrist watch"
- **Hair parting** — "hair parted on the left throughout"
- **Button state** — "blazer open in all shots" or "blazer closed with single button"
- **Sleeve state** — "sleeves pushed to elbow in all shots"
- **Makeup** — "warm peach lip, no eye shadow, minimal liner"

## Product continuity — the failure modes

AI-generated product shots drift. Common failures:
- Label text becomes gibberish between shots (mitigate: never rely on in-model label text; composite real label in post via After Effects)
- Bottle proportions shift slightly (mitigate: pin with a single reference and re-use for every product shot)
- Cap / cork / lid appearance varies (mitigate: put in the prompt explicitly each time)

Best practice for a product campaign:
1. Shoot the hero product once, real-world, on a neutral backdrop (an iPhone macro is enough for reference purposes).
2. That photo becomes the invariant product reference for every Veo / Wan / Seedance submit.
3. If the in-video product render is imperfect, replace it in post with the real-world hero photo key-framed in.

## When to give up on AI for a particular cut

Honest escalation path:
- If three attempts with seed-lock + refs still produce inconsistent identity → either accept the inconsistency or shoot live-action for that cut.
- If the client rejects the inconsistency and timeline permits → use Wan 2.6 r2v with the best prior clip as the anchor.
- If it's a face close-up of a talking person speaking RO/RU → consider shooting real talent. AI is not yet strictly superior to a human actor for 6–15 s on-camera dialogue in our region's languages.
