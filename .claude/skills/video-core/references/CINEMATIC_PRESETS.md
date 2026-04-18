# CINEMATIC_PRESETS — film looks, eras, aesthetics

Drop-in style blocks that append to any prompt's "Style:" slot. Each block was tested against all four models on April 2026 builds; notes flag when a particular model struggles.

## The format

Each preset is a paragraph fragment. Slot it into your prompt as:

```
… {{YOUR SCENE PROMPT}} … 
Style: {{STYLE_BLOCK}}.
Negative: {{NEGATIVE_BLOCK}}.
```

## Premium cinematic (modern blockbuster)

> Style: shot on Arri Alexa Mini LF, anamorphic lenses, 2.39:1 aspect, Kodak Vision3 250D grain emulation, subtle horizontal lens flares, deep inky shadows with rich midtone detail, natural skin tones, filmic color science, shallow depth of field.
>
> Negative: digital over-sharpening, high-frequency video artifacts, flat lighting, harsh fluorescents, oversaturated colours, HDR glow, chromatic aberration exaggeration.

All four models handle this reliably. Best: Veo 3.1.

## Golden-hour commercial

> Style: golden hour sunlight from camera-rear-left, warm amber highlights, soft dust-particle bokeh, natural lens flare wrapping the subject's hair, Kodak Portra 400 emulation, gentle film grain.
>
> Negative: harsh midday shadows, cool colour cast, flat diffuse light, studio lighting, fluorescent tint.

Best: Veo 3.1 and Seedance 1.5 Pro (their native-audio path adds a warm ambient bed naturally).

## Blue-hour urban

> Style: blue hour just after sunset, deep teal sky above, warm practical lights in the foreground (street lamps, window glow, car headlights), neon signage creating coloured accents, wet pavement reflections, shot on Sony FX9 with Zeiss Master Primes, 35 mm.
>
> Negative: daylight, clear blue sky, oversaturated red/pink gradients, obvious CGI glow.

Best: Veo 3.1 for signage clarity, Seedance for the wet-street reflections.

## Anamorphic night noir

> Style: high-contrast film noir, single hard key light from above creating dramatic face shadows, deep black backgrounds, smoke haze picking up backlight rays, anamorphic 2.39:1, horizontal blue-cyan flares on practical lights, desaturated palette with selective red accent, Kodak Double-X 5222 black-and-white with a subtle warm tone.
>
> Negative: flat lighting, soft shadows, colour palette beyond red/amber/cyan/black, cheerful mood, bright overhead fills.

Best: Veo 3.1. Wan 2.6 can struggle with the extreme contrast; add `--pp alibaba:enable_prompt_expansion=true`.

## Documentary / hand-held realism

> Style: natural available light, subtle handheld micro-movement, 35 mm prime lens, slightly roomy audio, organic colour science without heavy grading, Sony FX3 or Canon C70 look, real-world imperfection in exposure (slight over- or underexposure on challenging light).
>
> Negative: glossy commercial lighting, perfect stabilization, heavy colour grade, cinematic flare, studio feel.

Best: Seedance 1.5 Pro (natively handles handheld motion most convincingly). Veo 3.1 tends to over-stabilize — force with an explicit "subtle handheld micro-movement, imperfect framing."

## Pastel Y2K / soft-light beauty

> Style: soft pastel palette (dusty pink, cream, pale mint), high-key lighting, minimal shadows, creamy skin rendering, wrapped rim light, Sigma Art 85 mm bokeh, shot on a Blackmagic 6K with warm 2900K tungsten balanced slightly cool, reminiscent of late-90s / early-2000s fashion photography.
>
> Negative: high contrast, deep shadows, saturated primaries, harsh direct light, masculine aesthetic.

Best: Veo 3.1 and Seedance 1.5 Pro.

## Brutalist / cold concrete

> Style: overcast diffuse light, cold grey-blue palette, visible concrete textures, hard architectural lines, minimal warmth, shot on ARRI ALEXA 35 with Cooke S4/i lenses, 24 mm wide, heavy negative space, Tarkovsky-influenced slow contemplation.
>
> Negative: warm colours, golden hour, soft-focus romance, clutter, decoration.

Best: Veo 3.1 (for architectural clarity), Seedance (for camera motion).

## Claymation stop-motion

> Style: handmade clay animation at 12 frames per second, visible fingerprint textures in the clay, slight stop-motion judder, warm studio lighting, soft shadows, miniature-scale set with visible craft imperfection (glue marks, seams), Aardman-influenced character design.
>
> Negative: smooth motion, digital 3D, pristine CGI surfaces, continuous fluid animation.

Best: Veo 3.1 (strongest at stylized looks). Seedance OK. Wan weak here.

## Anime (Ghibli-adjacent)

> Style: hand-drawn anime, cel-shaded, soft gradient skies, detailed background matte paintings, gentle parallax, 24 fps anime motion (not 60 fps), warm muted palette, Miyazaki-influenced environmental beauty.
>
> Negative: photorealism, live-action textures, 3D CGI, hyper-saturated colours, digital anime aesthetic.

Best: Veo 3.1 is the strongest out of the four for anime aesthetics (Sora 2 Pro also good but deprecated).

## 3D Pixar / Dreamworks

> Style: polished 3D animation with Pixar RenderMan aesthetics, soft subsurface-scattering skin on characters, exaggerated proportions, warm global illumination, detailed environmental dressing, shallow depth of field, high-key lighting.
>
> Negative: photorealism, anime flat shading, dark mood, horror aesthetics.

Best: Veo 3.1.

## VHS / 1990s-home-video

> Style: VHS consumer camcorder look, 480p effective resolution, visible tape-noise static, horizontal tracking lines, blown-out highlights, warm 1990s-era colour cast, on-screen timestamp in the corner (composite in post — do not request in prompt), auto-exposure hunting in variable light.
>
> Negative: modern sharpness, 4K detail, clean audio, stable framing, colour-graded look.

Best: Seedance 1.5 Pro. Composite the timestamp overlay in post.

## Super-8 / 16 mm film grain

> Style: Super 8 mm film, heavy gate weave, visible film grain and emulsion noise, slight light leaks on frame edges, warm Kodak 7203 emulation, silent (period-authentic) or with diegetic ambient only, 18 fps slight telecine judder.
>
> Negative: digital smoothness, modern colour science, pristine audio, high resolution.

Best: Veo 3.1 (handles film-grain textures most convincingly). Wan surprisingly good. Seedance OK with explicit prompt.

## Hyperreal macro

> Style: macro photography with 100 mm f/2.8 lens, extreme shallow DOF, subject rendered in crystal detail with the background falling off to creamy bokeh, single key light at 45 degrees, gentle colour palette, scientific-imaging precision.
>
> Negative: wide-angle distortion, blurry subject, harsh overhead light, cluttered background.

Best: Veo 3.1.

## Retro-futurist / synthwave

> Style: 1980s retro-futurism, neon magenta and cyan palette, chrome-gradient surfaces, CRT scan lines, grid-floor horizon with sunset behind, Blade Runner 2049 influence, anamorphic horizontal flares, VHS-era colour bleeding on bright highlights.
>
> Negative: naturalism, muted palette, modern realistic cinematography, daylight.

Best: Veo 3.1. Seedance strong for the motion dynamics.

## Observational / Wes Andersonian symmetry

> Style: perfectly centered subject, symmetrical composition, flat-on or 90-degree locked camera, pastel primary palette with mustard-and-teal dominance, whimsical production design, eye-level or dead-overhead framing, slow deliberate pacing, 35 mm lens.
>
> Negative: hand-held, asymmetry, natural realism, desaturated palette, improvisational blocking.

Best: Veo 3.1. Lock with `--pp bytedance:camera_fixed=true` on Seedance.

## Dream / liminal

> Style: slightly out-of-time atmosphere, soft haze, muted pastel palette, unnatural lighting sources (no clear sun direction), slow slow-motion movement (50 % speed implied), subtle lens breathing, surrealist composition, David Lynch or early Tarkovsky influence.
>
> Negative: bright cheerful mood, clear hard shadows, realistic motion, everyday colour palette.

Best: Veo 3.1.

## Combining presets

You can stack traits from two presets if they don't contradict:

> "Golden-hour commercial" + "Documentary handheld" = warm hand-held verite
> "Anamorphic night noir" + "Brutalist" = cold hard-edged thriller
> "Pastel Y2K" + "VHS" = nostalgic fashion lookbook

Do NOT combine:
- "Claymation" with anything photoreal
- "Anime" with "Hyperreal macro"
- "VHS" with any modern-digital look

## Shortcuts in the `vidgen` CLI

You can stash style blocks as environment variables:

```bash
export STYLE_PREMIUM="shot on Arri Alexa Mini LF, anamorphic 2.39:1, Kodak 250D grain, subtle flare, filmic."
export STYLE_GOLDEN="golden hour sunlight from camera-rear-left, warm amber highlights, Kodak Portra 400."

vidgen submit \
  --model google/veo-3.1 \
  --prompt "Medium close-up of a woman sipping espresso at a Chișinău rooftop café. Style: ${STYLE_PREMIUM}. ${STYLE_GOLDEN}." \
  …
```
