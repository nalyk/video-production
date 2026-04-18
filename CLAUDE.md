# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# video-production

AI video pipeline using OpenRouter via the `./vidgen` CLI.

## Tools

- `./vidgen` — project-local CLI for OpenRouter video generation. See `.claude/skills/video-core/SKILL.md`.
- Outputs land in `.vidgen/outputs/`. Job ledger at `.vidgen/jobs.db`.
- API key in `.env` (`OPENROUTER_API_KEY`).

## Skills available

- `video-core` — load first; foundation, CLI usage, references
- `wan-2.6` — RO/RU lip-sync via custom audio (rank #1 for our market)
- `veo-3.1` — premium polish, 4K, scene-extend
- `seedance-1-5-pro` — fast iteration, widest aspect grid
- `sora-2-pro` — physics-heavy hero shots

## Conventions

- Tag every job with `--tag campaign:<client>` for ledger queries.
- For RO/RU dialogue, generate VO externally (ElevenLabs multilingual v2), then drive Wan 2.6 lip-sync via `--audio-url`.
- Run `./vidgen cost --since 7d` weekly.

## What this repo is

A **video production workspace** — not application code. It is a thin wrapper around the `video-core` Claude Code skill bundle that generates ads via OpenRouter's unified `/api/v1/videos` endpoint. There is no build, no tests, no lint. All logic lives in `.claude/skills/video-core/bin/vidgen.py` (Python 3.9+, stdlib only).

## Entry point

The project-local `./vidgen` wrapper at the repo root dispatches to `.claude/skills/video-core/bin/vidgen.py`. Always invoke via `./vidgen …` from the repo root — it is pinned to this workspace's skill copy, not a globally installed one. `source .env` first to load `OPENROUTER_API_KEY`.

Common subcommands:

- `./vidgen models` — list OpenRouter video models with allowed passthrough params (authoritative — check before assuming a param name exists)
- `./vidgen upload <file>` — push a local asset (image ref, VO mp3) to a 24h public URL; required because OpenRouter fetches refs by URL
- `./vidgen submit --model <slug> --prompt … [--ref URL] [--audio-url URL] [--pp provider:key=val] --tag …` — create a job
- `./vidgen wait <job-id> --download` — poll to completion and save MP4 to `.vidgen/outputs/`
- `./vidgen ls --tag … --status completed` / `./vidgen cost --since 7d` — query the SQLite ledger

## State layout

- `.vidgen/jobs.db` — SQLite ledger of every submission (cost, tags, local MP4 path). Re-running an old job reads from disk rather than re-billing.
- `.vidgen/outputs/` — downloaded MP4s.
- `.vidgen/refs/` — cached uploads keyed by sha1.
- `.env` — `OPENROUTER_API_KEY` (+ optional `HTTP_REFERER`, `X_TITLE` for leaderboard attribution). Gitignored.

`.vidgen/`, `.env`, and `*.mp4` are gitignored. Never commit generated video or API keys.

## Skill architecture (load order matters)

When handling any video-generation request, skills must be loaded bottom-up:

1. **First, always:** `.claude/skills/video-core/SKILL.md` — provider setup, CLI contract, OpenRouter request body shape, hard rules.
2. **Then exactly one model skill**, chosen by brief:
   - `wan-2.6/` — **rank 1 for RO/RU ad work**. The _only_ model with `audio` passthrough for lip-sync to a pre-recorded VO.
   - `veo-3.1/` — premium visuals, scene-extend chaining, up to 3 subject refs. English prompts.
   - `seedance-1-5-pro/` — fastest/cheapest, richest aspect-ratio set (incl. 21:9, 9:21), best camera vocabulary.
   - `sora-2-pro/` — **deprecated; OpenAI API sunsets 2026-09-24**. One-off hero frames only. Do not build pipelines on it.
3. **References on demand** from `video-core/references/` — `LOCALIZATION_RO_RU.md`, `CONSISTENCY.md`, `COMMERCIAL_PRESETS.md`, `CINEMATIC_PRESETS.md`, `PROMPT_GRAMMAR.md`, `REFERENCES.md`, `SAFETY_AND_RIGHTS.md`, `MODEL_MATRIX.md`.

## Non-obvious rules

- **Every model uses the same top-level OpenRouter body.** Model-specific knobs go under `provider.options.<slug>.parameters`. Provider slug is auto-detected from the model prefix (`google/*` → `google-vertex`, `alibaba/*` → `alibaba`, `bytedance/*` → `bytedance`, `openai/*` → `openai`), overridable via `--pp <slug>:key=val`.
- **`unsigned_urls` in the completion response require the same `Authorization: Bearer` header** as the API calls — a plain browser hit returns 401. Use `./vidgen download` or `--download` on `wait`.
- **Download immediately.** OpenRouter URLs are short-lived; the ledger is the source of truth for the local path afterwards.
- **Sora 2 Pro requires `size` to match the reference image WxH exactly.** Veo/Wan/Seedance only need aspect ratio.
- **RO/RU dialogue:** do not trust any model's TTS. Record VO separately, upload it, and drive lip-sync via `wan-2.6`'s `audio` passthrough — this is the only supported path.
- **Never pass URLs with secrets or query-tokens as references** — OpenRouter logs them. Always round-trip local files through `./vidgen upload`.
