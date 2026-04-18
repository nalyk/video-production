#!/usr/bin/env python3
"""
vidgen.py — OpenRouter-native video generation client.

Single dependency: Python 3.9+ stdlib. No requests, no openai SDK.

OpenRouter video API (canonical):
    POST   /api/v1/videos                      -> submit job, returns {id, polling_url, status, generation_id}
    GET    /api/v1/videos/{id}                 -> poll status, when completed returns unsigned_urls[] + usage.cost
    GET    /api/v1/videos/{id}/content?index=N -> download MP4 (requires Bearer auth)
    GET    /api/v1/videos/models               -> list models + allowed_passthrough_parameters

Statuses: pending | in_progress | completed | failed

Canonical request body fields:
    model                (required)
    prompt               (required)
    duration             (int seconds)
    resolution           (480p | 720p | 1080p | 1K | 2K | 4K)
    aspect_ratio         (16:9 | 9:16 | 1:1 | 4:3 | 3:4 | 21:9 | 9:21)
    size                 ("1280x720" style; interchangeable with resolution+aspect_ratio)
    generate_audio       (bool)
    seed                 (int)
    input_references     [{type: "image_url", image_url: {url: "..."}}, ...]   subject/style refs
    frame_images         [{frame_type: "first_frame"|"last_frame", image_url: {url: "..."}}, ...]
    provider             {options: {"<provider-slug>": {parameters: {<k>: <v>}}}}   per-model passthrough

CLI aliases (submit subcommand):
    --ref PATH_OR_URL      -> input_references[]      (repeatable)
    --first PATH_OR_URL    -> frame_images[first_frame]
    --last PATH_OR_URL     -> frame_images[last_frame]
    --audio-url PATH_OR_URL-> provider.options.<auto>.parameters.audio_url  (Wan 2.6 lip-sync)
    --neg TEXT             -> provider.options.<auto>.parameters.negative_prompt
    --pp SLUG:KEY=VAL      -> provider.options[SLUG].parameters[KEY] = VAL  (raw passthrough)
    --tag KEY:VAL          -> ledger-only metadata, not sent to API        (repeatable)

Local file paths (ref/first/last/audio-url) are auto-uploaded to a 24h public URL via
litterbox.catbox.moe -> 0x0.st -> tmpfiles.org fallback chain, cached by sha1.

Environment:
    OPENROUTER_API_KEY     required
    OPENROUTER_BASE_URL    optional; default https://openrouter.ai/api/v1
    VIDGEN_HOME            optional; default ~/.local/share/vidgen
    VIDGEN_DB              optional; default $VIDGEN_HOME/jobs.db
    HTTP_REFERER           optional; OpenRouter app-attribution
    X_TITLE                optional; OpenRouter app-attribution
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# ---------- project root + .env autoload -------------------------------------

def _find_project_root(*starts: Path) -> Path:
    """Walk upward from each start dir, looking for a project marker
    (`.env` file or `.claude/` dir). First match wins. Falls back to cwd."""
    seen: set[Path] = set()
    for start in starts:
        if start is None:
            continue
        for ancestor in [start, *start.parents]:
            if ancestor in seen:
                continue
            seen.add(ancestor)
            if (ancestor / ".env").is_file() or (ancestor / ".claude").is_dir():
                return ancestor
    return Path.cwd()


def _load_dotenv(env_file: Path) -> None:
    """Minimal .env loader. Supports KEY=value, KEY="value", export KEY=value,
    and # comments. Real environment variables always win (setdefault)."""
    if not env_file.is_file():
        return
    for line in env_file.read_text().splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[7:].lstrip()
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            v = v[1:-1]
        os.environ.setdefault(k, v)


# Project root resolution: explicit env wins, else walk from script dir, then cwd.
_explicit = os.environ.get("VIDGEN_PROJECT_ROOT")
PROJECT_ROOT = (
    Path(_explicit).resolve()
    if _explicit
    else _find_project_root(Path(__file__).resolve().parent, Path.cwd())
)
_load_dotenv(PROJECT_ROOT / ".env")

# ---------- config -----------------------------------------------------------

BASE = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
KEY = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENROUTER_KEY")
REFERER = os.environ.get("HTTP_REFERER", "https://yoda.digital")
TITLE = os.environ.get("X_TITLE", "vidgen")
HOME = Path(os.environ.get("VIDGEN_HOME", PROJECT_ROOT / ".vidgen"))
DB = Path(os.environ.get("VIDGEN_DB", HOME / "jobs.db"))
OUT = HOME / "outputs"
LOGS = HOME / "logs"
REFS = HOME / "refs"
for d in (HOME, OUT, LOGS, REFS):
    d.mkdir(parents=True, exist_ok=True)

# Provider slug auto-detection by model prefix. Override with --pp if wrong.
PROVIDER_SLUG_BY_PREFIX = {
    "google/": "google-vertex",
    "openai/": "openai",
    "alibaba/": "alibaba",
    "bytedance/": "bytedance",
}

# Convenience-flag → (provider-slug → actual-passthrough-key) mapping.
# Verified against `vidgen models` allowed_passthrough_parameters as of April 2026.
# When a slug is missing, the convenience flag is silently dropped for that model.
CONVENIENCE_PARAM_MAP: dict[str, dict[str, str]] = {
    "audio_url": {
        "alibaba": "audio",            # Wan 2.6 lip-sync URL key
    },
    "negative_prompt": {
        "alibaba": "negative_prompt",
        "google-vertex": "negativePrompt",
    },
    "enhance_prompt": {
        "alibaba": "enable_prompt_expansion",
        "google-vertex": "enhancePrompt",
    },
    "person_generation": {
        "google-vertex": "personGeneration",
    },
}


def guess_provider_slug(model: str) -> str:
    for prefix, slug in PROVIDER_SLUG_BY_PREFIX.items():
        if model.startswith(prefix):
            return slug
    return "unknown"


def map_convenience(flag: str, slug: str) -> str | None:
    """Return the actual passthrough key for a convenience flag on the given slug,
    or None if this model doesn't expose that capability via passthrough."""
    return CONVENIENCE_PARAM_MAP.get(flag, {}).get(slug)


# ---------- db ---------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id             TEXT PRIMARY KEY,
    generation_id  TEXT,
    model          TEXT NOT NULL,
    status         TEXT NOT NULL,
    payload        TEXT NOT NULL,
    response       TEXT,
    video_urls     TEXT,
    local_paths    TEXT,
    cost_usd       REAL,
    is_byok        INTEGER,
    error          TEXT,
    tags           TEXT,
    created_at     INTEGER NOT NULL,
    updated_at     INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jobs_status  ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_model   ON jobs(model);
CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at);
"""


def db() -> sqlite3.Connection:
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    c.row_factory = sqlite3.Row
    return c


# ---------- http -------------------------------------------------------------

def _headers(accept_json: bool = True) -> dict[str, str]:
    if not KEY:
        sys.exit(
            "OPENROUTER_API_KEY not set.\n"
            f"  Project root: {PROJECT_ROOT}\n"
            f"  Expected:     {PROJECT_ROOT / '.env'}\n"
            "  Add a line:   OPENROUTER_API_KEY=sk-or-v1-..."
        )
    h = {
        "Authorization": f"Bearer {KEY}",
        "HTTP-Referer": REFERER,
        "X-Title": TITLE,
    }
    if accept_json:
        h["Accept"] = "application/json"
        h["Content-Type"] = "application/json"
    return h


def _req_json(method: str, path_or_url: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    url = path_or_url if path_or_url.startswith("http") else f"{BASE}{path_or_url}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=_headers())
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            raw = r.read().decode()
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        sys.stderr.write(f"HTTP {e.code} {method} {url}\n{raw}\n")
        raise SystemExit(2)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(f"non-JSON response from {url}: {raw[:500]}")


def _req_binary(url: str, dest: Path) -> int:
    """Download binary content with Bearer auth. Returns bytes written."""
    req = urllib.request.Request(url, headers=_headers(accept_json=False))
    total = 0
    with urllib.request.urlopen(req, timeout=600) as r, dest.open("wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            total += len(chunk)
    return total


# ---------- file upload ------------------------------------------------------

def _upload_local(path: str) -> str:
    p = Path(path).expanduser().resolve()
    if not p.exists():
        sys.exit(f"file not found: {p}")
    h = hashlib.sha1(p.read_bytes()).hexdigest()
    cache = REFS / f"{h}.url"
    if cache.exists():
        url = cache.read_text().strip()
        sys.stderr.write(f"[upload] cached {p.name} -> {url}\n")
        return url

    def try_curl(args: list[str]) -> str | None:
        try:
            out = subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=300).decode().strip()
            # tmpfiles returns JSON, others return raw URL
            if out.startswith("{"):
                try:
                    data = json.loads(out)
                    url_ = (data.get("data") or {}).get("url")
                    if url_:
                        # tmpfiles.org returns a viewer URL; transform to direct download
                        return url_.replace("tmpfiles.org/", "tmpfiles.org/dl/")
                except Exception:
                    return None
            if out.startswith("http"):
                return out
        except Exception:
            return None
        return None

    url = (
        try_curl(["curl", "-sS", "-F", "reqtype=fileupload", "-F", "time=72h",
                  "-F", f"fileToUpload=@{p}", "https://litterbox.catbox.moe/resources/internals/api.php"])
        or try_curl(["curl", "-sS", "-F", f"file=@{p}", "https://0x0.st"])
        or try_curl(["curl", "-sS", "-F", f"file=@{p}", "https://tmpfiles.org/api/v1/upload"])
    )
    if not url:
        sys.exit(f"failed to upload {p} to any temporary host; tried litterbox, 0x0, tmpfiles")
    cache.write_text(url)
    sys.stderr.write(f"[upload] {p.name} -> {url}\n")
    return url


def _maybe_upload(value: str) -> str:
    if value.startswith(("http://", "https://", "data:")):
        return value
    if Path(value).expanduser().exists():
        return _upload_local(value)
    return value


# ---------- payload assembly -------------------------------------------------

def _make_image_ref(url: str) -> dict[str, Any]:
    return {"type": "image_url", "image_url": {"url": url}}


def _make_frame(frame_type: str, url: str) -> dict[str, Any]:
    return {"frame_type": frame_type, "image_url": {"url": url}}


def _cast(val: str) -> Any:
    if val.lower() in ("true", "false"):
        return val.lower() == "true"
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    if re.fullmatch(r"-?\d+\.\d+", val):
        return float(val)
    return val


def _ensure_provider_slot(body: dict[str, Any], slug: str) -> dict[str, Any]:
    body.setdefault("provider", {}).setdefault("options", {}).setdefault(slug, {}).setdefault("parameters", {})
    return body["provider"]["options"][slug]["parameters"]


# ---------- commands ---------------------------------------------------------

def cmd_submit(args: argparse.Namespace) -> None:
    body: dict[str, Any] = {"model": args.model, "prompt": args.prompt}

    if args.duration:       body["duration"]      = args.duration
    if args.resolution:     body["resolution"]    = args.resolution
    if args.aspect_ratio:   body["aspect_ratio"]  = args.aspect_ratio
    if args.size:           body["size"]          = args.size
    if args.seed is not None: body["seed"]        = args.seed
    if args.generate_audio is not None: body["generate_audio"] = args.generate_audio

    if args.ref:
        body["input_references"] = [_make_image_ref(_maybe_upload(r)) for r in args.ref]

    frame_images: list[dict[str, Any]] = []
    if args.first: frame_images.append(_make_frame("first_frame", _maybe_upload(args.first)))
    if args.last:  frame_images.append(_make_frame("last_frame",  _maybe_upload(args.last)))
    if frame_images:
        body["frame_images"] = frame_images

    # provider passthrough — slug-aware convenience-flag mapping + raw --pp escape hatch
    auto_slug = guess_provider_slug(args.model)

    def _set_conv(flag_name: str, value: Any) -> None:
        key = map_convenience(flag_name, auto_slug)
        if key is None:
            sys.stderr.write(
                f"[warn] --{flag_name.replace('_','-')} is not exposed via passthrough "
                f"on {args.model} (provider slug '{auto_slug}'); ignoring. "
                f"Use --pp to send a raw key.\n"
            )
            return
        _ensure_provider_slot(body, auto_slug)[key] = value

    if args.neg:
        _set_conv("negative_prompt", args.neg)
    if args.audio_url:
        _set_conv("audio_url", _maybe_upload(args.audio_url))
    if args.person_generation:
        _set_conv("person_generation", args.person_generation)
    if args.enhance_prompt is not None:
        _set_conv("enhance_prompt", args.enhance_prompt)

    for raw in args.pp or []:
        # syntax: slug:key=value   OR   key=value (defaults to auto-slug)
        if ":" in raw.split("=", 1)[0]:
            slug, rest = raw.split(":", 1)
        else:
            slug, rest = auto_slug, raw
        if "=" not in rest:
            sys.exit(f"bad --pp syntax: {raw} (expected key=value or slug:key=value)")
        k, v = rest.split("=", 1)
        _ensure_provider_slot(body, slug)[k] = _cast(v)

    resp = _req_json("POST", "/videos", body)
    job_id = resp.get("id")
    if not job_id:
        sys.exit(f"no id in response: {resp}")

    now = int(time.time())
    tags = ",".join(args.tag) if args.tag else ""
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO jobs(id,generation_id,model,status,payload,response,tags,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (job_id, resp.get("generation_id"), args.model, resp.get("status", "pending"),
             json.dumps(body), json.dumps(resp), tags, now, now),
        )
    sys.stderr.write(f"[submit] {args.model} -> {job_id} ({resp.get('status')})\n")
    print(job_id)


def _poll_once(job_id: str) -> dict[str, Any]:
    return _req_json("GET", f"/videos/{urllib.parse.quote(job_id)}")


def cmd_status(args: argparse.Namespace) -> None:
    print(json.dumps(_poll_once(args.id), indent=2))


def cmd_wait(args: argparse.Namespace) -> None:
    delay = 10.0
    started = time.time()
    while True:
        r = _poll_once(args.id)
        st = r.get("status")
        elapsed = int(time.time() - started)
        sys.stderr.write(f"[{elapsed:>4}s] {st}\n")
        with db() as c:
            c.execute(
                "UPDATE jobs SET status=?, response=?, updated_at=?, "
                "  video_urls=COALESCE(?, video_urls), error=?, "
                "  cost_usd=COALESCE(?, cost_usd), is_byok=COALESCE(?, is_byok), "
                "  generation_id=COALESCE(?, generation_id) "
                "WHERE id=?",
                (
                    st, json.dumps(r), int(time.time()),
                    json.dumps(r.get("unsigned_urls")) if r.get("unsigned_urls") else None,
                    r.get("error"),
                    (r.get("usage") or {}).get("cost"),
                    int(bool((r.get("usage") or {}).get("is_byok"))) if r.get("usage") else None,
                    r.get("generation_id"),
                    args.id,
                ),
            )
        if st == "completed":
            urls: list[str] = r.get("unsigned_urls") or []
            if not urls:
                sys.exit(f"completed but no unsigned_urls: {r}")
            local_paths: list[str] = []
            if args.download:
                for idx, url in enumerate(urls):
                    dest = OUT / f"{args.id}_{idx}.mp4"
                    nbytes = _req_binary(url, dest)
                    local_paths.append(str(dest))
                    sys.stderr.write(f"[saved] {dest}  ({nbytes/1_048_576:.1f} MB)\n")
                with db() as c:
                    c.execute("UPDATE jobs SET local_paths=? WHERE id=?",
                              (json.dumps(local_paths), args.id))
            for u in urls:
                print(u)
            return
        if st == "failed":
            sys.exit(f"job failed: {json.dumps(r, indent=2)}")
        if elapsed > args.timeout:
            sys.exit(f"timeout after {args.timeout}s (job still {st})")
        time.sleep(delay)
        delay = min(delay * 1.3, 45.0)


def cmd_download(args: argparse.Namespace) -> None:
    """Re-download an already-completed job's video(s)."""
    r = _poll_once(args.id)
    urls = r.get("unsigned_urls") or []
    if not urls:
        sys.exit(f"no unsigned_urls for {args.id} (status={r.get('status')})")
    for idx, url in enumerate(urls):
        dest = OUT / f"{args.id}_{idx}.mp4"
        _req_binary(url, dest)
        print(dest)


def cmd_ls(args: argparse.Namespace) -> None:
    q = ("SELECT id, model, status, video_urls, local_paths, cost_usd, tags, created_at "
         "FROM jobs")
    where, params = [], []
    if args.status:
        where.append("status = ?"); params.append(args.status)
    if args.model:
        where.append("model LIKE ?"); params.append(f"%{args.model}%")
    if args.tag:
        for t in args.tag:
            where.append("tags LIKE ?"); params.append(f"%{t}%")
    if args.since:
        where.append("created_at >= ?"); params.append(int(time.time()) - _parse_duration(args.since))
    if where:
        q += " WHERE " + " AND ".join(where)
    q += " ORDER BY created_at DESC LIMIT ?"
    params.append(args.limit)
    with db() as c:
        rows = list(c.execute(q, params))
    if args.json:
        print(json.dumps([dict(r) for r in rows], indent=2))
        return
    for r in rows:
        ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["created_at"]))
        cost = f"${r['cost_usd']:.4f}" if r["cost_usd"] else "—"
        locs = json.loads(r["local_paths"]) if r["local_paths"] else []
        urls = json.loads(r["video_urls"]) if r["video_urls"] else []
        loc = (locs[0] if locs else (urls[0] if urls else "(pending)"))
        print(f"{ts}  {r['status']:<12}  {r['model']:<36}  {cost:>10}  {r['id']:<28}  {loc}")


def cmd_cost(args: argparse.Namespace) -> None:
    with db() as c:
        rows = c.execute(
            "SELECT model, COUNT(*) n, SUM(cost_usd) usd "
            "FROM jobs WHERE created_at >= ? AND status='completed' GROUP BY model ORDER BY usd DESC",
            (int(time.time()) - _parse_duration(args.since),),
        ).fetchall()
    total = 0.0
    print(f"{'MODEL':<44}  {'JOBS':>6}  {'USD':>12}")
    print("-" * 70)
    for r in rows:
        usd = r["usd"] or 0
        total += usd
        print(f"{r['model']:<44}  {r['n']:>6}  ${usd:>11.4f}")
    print("-" * 70)
    print(f"{'TOTAL':<44}  {'':>6}  ${total:>11.4f}")


def cmd_retry(args: argparse.Namespace) -> None:
    with db() as c:
        row = c.execute("SELECT model, payload FROM jobs WHERE id=?", (args.id,)).fetchone()
    if not row:
        sys.exit(f"no such job: {args.id}")
    body = json.loads(row["payload"])
    resp = _req_json("POST", "/videos", body)
    new_id = resp.get("id")
    now = int(time.time())
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO jobs(id,generation_id,model,status,payload,response,tags,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (new_id, resp.get("generation_id"), row["model"], resp.get("status", "pending"),
             json.dumps(body), json.dumps(resp), f"retry-of:{args.id}", now, now),
        )
    print(new_id)


def cmd_upload(args: argparse.Namespace) -> None:
    print(_upload_local(args.path))


def cmd_models(args: argparse.Namespace) -> None:
    resp = _req_json("GET", "/videos/models")
    data = resp.get("data", [])
    if args.json:
        print(json.dumps(data, indent=2))
        return
    for m in data:
        print(f"{m.get('id'):<44}  res={','.join(m.get('supported_resolutions') or [])}  "
              f"ar={','.join(m.get('supported_aspect_ratios') or [])}  "
              f"passthrough={','.join(m.get('allowed_passthrough_parameters') or []) or '—'}")


def cmd_inspect(args: argparse.Namespace) -> None:
    """Dump the original payload for a given job id (ledger)."""
    with db() as c:
        row = c.execute("SELECT payload FROM jobs WHERE id=?", (args.id,)).fetchone()
    if not row:
        sys.exit(f"no such job: {args.id}")
    print(row["payload"])


def _parse_duration(s: str) -> int:
    m = re.fullmatch(r"(\d+)([smhd])", s)
    if not m:
        sys.exit(f"bad duration: {s}; use 30s, 5m, 6h, 7d")
    return int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]


# ---------- argparse ---------------------------------------------------------

def main() -> None:
    p = argparse.ArgumentParser(prog="vidgen", description="OpenRouter video-gen client")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("submit", help="submit a generation job")
    s.add_argument("--model", required=True)
    s.add_argument("--prompt", required=True)
    s.add_argument("--duration", type=int)
    s.add_argument("--resolution", choices=["480p", "720p", "1080p", "1K", "2K", "4K"])
    s.add_argument("--aspect-ratio", dest="aspect_ratio",
                   choices=["16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "9:21"])
    s.add_argument("--size", help="e.g. 1280x720; alternative to resolution+aspect")
    s.add_argument("--seed", type=int)
    s.add_argument("--generate-audio", dest="generate_audio", type=lambda x: x.lower() == "true")
    s.add_argument("--ref", action="append", help="subject/style reference image (repeatable)")
    s.add_argument("--first", help="first frame image")
    s.add_argument("--last",  help="last frame image")
    s.add_argument("--neg", help="negative prompt (via provider passthrough)")
    s.add_argument("--audio-url", dest="audio_url", help="audio to drive lip-sync (Wan 2.6)")
    s.add_argument("--person-generation", dest="person_generation",
                   choices=["allow", "allow_adult", "dont_allow"],
                   help="Veo personGeneration policy")
    s.add_argument("--enhance-prompt", dest="enhance_prompt",
                   type=lambda x: x.lower() == "true",
                   help="enable provider-side prompt expansion (Wan, Veo)")
    s.add_argument("--pp", action="append",
                   help="raw provider passthrough: [slug:]key=value (repeatable)")
    s.add_argument("--tag", action="append", default=[],
                   help="ledger-only tag (repeatable), e.g. --tag campaign:cafemd")
    s.set_defaults(fn=cmd_submit)

    s = sub.add_parser("status", help="poll once")
    s.add_argument("id"); s.set_defaults(fn=cmd_status)

    s = sub.add_parser("wait", help="poll until done")
    s.add_argument("id")
    s.add_argument("--download", action="store_true")
    s.add_argument("--timeout", type=int, default=1800)
    s.set_defaults(fn=cmd_wait)

    s = sub.add_parser("download", help="(re)download a completed job")
    s.add_argument("id"); s.set_defaults(fn=cmd_download)

    s = sub.add_parser("ls", help="list jobs")
    s.add_argument("--status"); s.add_argument("--model")
    s.add_argument("--tag", action="append", default=[])
    s.add_argument("--since", default="30d"); s.add_argument("--limit", type=int, default=50)
    s.add_argument("--json", action="store_true"); s.set_defaults(fn=cmd_ls)

    s = sub.add_parser("cost", help="aggregate spend")
    s.add_argument("--since", default="30d"); s.set_defaults(fn=cmd_cost)

    s = sub.add_parser("retry", help="re-submit a job by id")
    s.add_argument("id"); s.set_defaults(fn=cmd_retry)

    s = sub.add_parser("upload", help="upload local file -> temp public URL")
    s.add_argument("path"); s.set_defaults(fn=cmd_upload)

    s = sub.add_parser("models", help="list OpenRouter video models")
    s.add_argument("--json", action="store_true"); s.set_defaults(fn=cmd_models)

    s = sub.add_parser("inspect", help="dump payload for a ledger job")
    s.add_argument("id"); s.set_defaults(fn=cmd_inspect)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
