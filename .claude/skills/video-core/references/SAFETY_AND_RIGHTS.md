# SAFETY_AND_RIGHTS — person generation, watermarks, AI Act disclosure

## Sora 2 / Sora 2 Pro sunset

**The facts (as of April 14, 2026):**
- OpenAI announced on March 24, 2026 that the Sora 2 video generation models (`sora-2`, `sora-2-pro`, and their dated snapshots) plus the `/v1/videos` endpoint family are deprecated.
- **API shutdown: September 24, 2026.**
- Sora web + app consumer experience shuts down earlier: April 26, 2026.
- OpenAI's deprecations page lists **no recommended replacement model** on the OpenAI platform.
- OpenRouter continues to route traffic to `openai/sora-2-pro` until the backend shutdown.

**Implications for your pipelines:**
1. Do not include Sora 2 Pro in any agreement or SOW with a delivery date past September 1, 2026 (leave buffer).
2. Download every Sora-generated asset to local storage immediately — `vidgen` does this automatically via `--download`.
3. Recommended migration paths:
   - Sora "hero cinematics" → **Veo 3.1** (most similar quality ceiling)
   - Sora "non-human character consistency" → Veo 3.1 with 3 asset refs, or Wan 2.6 r2v with video refs
   - Sora "product in surreal scenario" → Veo 3.1 or Wan 2.6
4. If you already have Sora generations referenced in active campaigns, catalog them with the local paths from the `jobs` ledger (`vidgen ls --model openai/sora-2-pro --json > sora_inventory.json`).

## Person-generation policies by model

| Model              | Real-people upload (as reference) | Real-people generation | Public figures |
|--------------------|-----------------------------------|------------------------|-----------------|
| `alibaba/wan-2.6`  | ✅ allowed (treat responsibly; obtain written consent from the depicted subject) | ✅ via `input_references` | ❌ refuse client briefs asking for real public figures |
| `google/veo-3.1`   | ✅ allowed via asset refs; `personGeneration` policy gate (`allow` / `allow_adult` / `dont_allow`) | ✅ with policy `allow` | ⚠️ Google's safety layer typically refuses named public figures |
| `bytedance/seedance-1-5-pro` | ✅ allowed as reference  | ✅                     | ⚠️ model inconsistently refuses |
| `openai/sora-2-pro`| ❌ **BLOCKED** — input images with human faces rejected by default | ⚠️ non-human only via Characters, or limited enterprise access | ❌ |

**Policy applied to the CLI:**

For Veo 3.1, explicitly set the policy flag:
```bash
vidgen submit --model google/veo-3.1 --person-generation allow_adult …
```

Values:
- `allow` — adults and children (rare; use only for family-oriented content with explicit client sign-off)
- `allow_adult` — adults only (standard setting for commercial work)
- `dont_allow` — enforce no person generation (product spots, b-roll)

## Consent — the legal floor

For any campaign that depicts a real, recognizable person (your own headshot reference + Wan's lip-sync feature, or Veo's asset-ref with a real talent photo):

1. **Written consent** — a one-page "AI Video Likeness Release" signed by the subject, covering: the specific campaign, the duration of use, the territories, whether likeness may be re-trained or re-used for derivative works.
2. **Keep the reference photo's metadata + signed release + final output** archived together. This matters for disputes.
3. Do NOT use a stock photo of a person as your "talent reference." Stock licenses almost universally prohibit AI generation based on the depicted person.
4. For anyone under 18, additional parental consent + avoid entirely if possible.

A Moldova/Romania-specific note: GDPR applies (Moldova's Law 133/2011 on personal data protection is GDPR-equivalent for facial-recognizable images). An AI-generated likeness of a real person without consent is a processing of personal data without legal basis and exposes the agency to liability under both regimes.

## Copyright of AI outputs

Brief summary (not legal advice; consult your counsel for contract language):

- **US Copyright Office (as of 2024 guidance, still current in 2026):** purely AI-generated works lack human authorship and are not copyrightable. Human-authored prompt + significant creative selection / editing of the AI output *can* support copyright in the human-contributed elements.
- **EU (including Romania):** following CJEU trends, the "own intellectual creation" standard requires human creative choice; purely automated output is generally not protected.
- **Moldova:** Law 139/2010 on copyright follows Berne + EU alignment; same principle.

**Practical client-work rules:**
1. Never claim copyright ownership over raw AI output in an SOW or invoice.
2. DO document: (a) the prompt engineering effort as creative contribution, (b) the editing / grading / dubbing / layering as human-authored transformation.
3. In client contracts, transfer the "deliverable" (= the final edited, graded, dubbed MP4) — not "copyright in the AI generation."

## Training-data attribution

The four models are trained on public + licensed video data. Agency risk zone:

- **Reproducing a copyrighted character** — Disney IP, Nintendo IP, film characters, anime characters — is a copyright-infringement risk for your client if the output shows a recognizable character likeness.
- **Reproducing a trademarked logo** — ditto.
- **Reproducing a distinctive brand design** (Apple store interior, Coca-Cola bottle shape) — ditto.

All four models have some filtering, but none is perfect. **Visual review every output** and add to negative prompts:
```
disney characters, marvel characters, pixar characters, nintendo characters, brand logos, trademark marks, copyrighted character design
```

## Watermarking

| Model              | Watermark present?                             | Invisible? | Can be stripped? |
|--------------------|------------------------------------------------|------------|-------------------|
| `alibaba/wan-2.6`  | Optional DashScope watermark (off by default via `--pp alibaba:watermark=false`) | N/A | N/A (off by default) |
| `google/veo-3.1`   | **SynthID (invisible, in every frame)**        | Yes        | ❌ Google designed for robustness; re-encoding usually preserves it |
| `bytedance/seedance-1-5-pro` | None                                 | —          | —                 |
| `openai/sora-2-pro`| Visible moving watermark on consumer app; API outputs historically had a Sora watermark but reports from late 2025 indicate it was widely stripped | Partially | Yes (third-party tools) |

SynthID in Veo 3.1 is worth understanding: Google embeds a cryptographic watermark in the output that survives re-encoding, compression, and minor edits. It is designed to be detectable by Google's classifier but not visible to humans. **This is NOT a "don't use Veo" signal**, but be aware the provenance of Veo output is traceable by Google.

## EU AI Act content-labelling rules (applicable from Feb 2025)

**Article 50 of the AI Act** requires providers of generative AI systems and deployers of AI-generated / manipulated content to:

1. **Watermark or otherwise mark** AI-generated synthetic audio/video in a machine-readable format. (Veo handles this natively via SynthID; for the other three, you must add your own.)
2. **Disclose** when content is AI-generated "in a clear and distinguishable manner, at the latest at the time of the first interaction or exposure."
3. Exceptions for clearly creative / satirical work — but client commercials do NOT qualify as creative-work exceptions in the sense of a Charlie Brooker satire.

**For Moldovan agency work** targeting Romanian / EU markets, expect clients to increasingly require disclosure in 2026–2027. Best practice now:
- Add a small disclosure in the video description / caption on social platforms: "Conținut generat cu asistența AI" / "Содержание создано с помощью AI".
- For longer-form content, include a 1-frame end card or a corner badge.
- Retain the ledger (`vidgen ls`) — it's your AI-provenance audit trail if ever challenged.

## Moldovan regulatory context

No dedicated AI Act equivalent in Moldova as of April 2026, but:
- **Law 133/2011** — Moldovan data-protection law (GDPR-equivalent) applies to any AI likeness.
- **Law 139/2010** — copyright law, Berne-aligned.
- **Competition Council guidance** on AI in advertising released March 2025 recommends transparency about AI-generated content in commercial communications.

The pragmatic stance: align with EU AI Act + GDPR now; Moldovan regulations will track the EU framework over the next 2–3 years.

## Client deliverable checklist

Before handing over a final AI-generated commercial to a client, the Yoda.Digital standard package should include:

- [ ] Final rendered video (MP4 H.264, AAC, correct deliverable spec)
- [ ] Signed AI Video Likeness Release from any recognizable depicted person
- [ ] Ledger entry (`vidgen ls --tag campaign:<client> --json > ledger.json`) showing: model used, prompt, references, seed, cost
- [ ] Source refs archived (`tar -czf refs_<campaign>.tar.gz brief/`)
- [ ] VO source + stems archived
- [ ] AI disclosure copy-ready for social captions (RO + RU)
- [ ] Written note in the deliverable folder: "This content was generated with AI assistance (models: ...). All prompts, references, and edits are the creative work of Yoda.Digital. Copyright in the edited deliverable belongs to the agency per the SOW dated …"

## What NOT to generate

Even if the model doesn't refuse:

- Depictions of real politicians or public officials in fictional scenarios.
- Depictions of minors as subjects (even non-sexualized marketing).
- Reconstructions of real news events or emergencies.
- Deepfakes of an acquaintance / ex / co-worker.
- Health / medical claims as implied product effects.
- Before-and-after transformations that imply a medical or cosmetic outcome.

## Incident response

If a generation produces unintentional likeness of a known person, an IP-infringing character, or sensitive content:

1. Do not use it. Tag the job `incident:<type>` in the ledger.
2. Run `vidgen download <id>` one more time, store the MP4 in a locked folder (in case you need it for review).
3. Regenerate with stronger negatives and/or different refs.
4. Document the incident for internal learning.

The four models all over-produce occasionally. Build the review loop into your workflow; do not auto-publish without human review.
