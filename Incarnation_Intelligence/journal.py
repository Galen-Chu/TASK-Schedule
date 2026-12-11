"""Read Galen's private Obsidian_Journal life + dream entries (回溯 input).

PRIVACY CONTRACT — TASK-Schedule is a PUBLIC repo; Obsidian_Journal is
private and its work entries hold company-confidential content:

* only ``daily/life/YYYY-MM-DD.md`` and ``daily/dreams/dream_YYYY-MM-DD.md``
  are read — ``daily/work`` is never opened (CI sparse-checks-out only the
  two folders, so work files are not even on the runner);
* entry text is never logged (counts only) and never written under
  ``data/`` (committed back) — it reaches only the private PDF
  (``output/private/`` → Drive upload, never a CI artifact). The
  publishable MD/JSON digests (「私人但可公開」, 2026-12-11) carry chart
  facts and ``journal_days`` counts only — no journal text.

Location: env ``JOURNAL_DIR`` (CI: ``_journal``), else the sibling local
clone ``../Obsidian_Journal``. Missing → empty result, never an error.
"""
import datetime
import logging
import os
import re

log = logging.getLogger("incarnation.journal")

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LIFE_SECTIONS = {"Moment Worth Remembering": "moment", "How I Felt": "felt",
                 "Something New": "new", "Grateful For": "grateful"}
DREAM_SECTIONS = {"What I Remember": "remember", "Symbols & Images": "images",
                  "Emotions Felt": "emotions", "First Impression": "impression",
                  "Possible Meaning": "meaning"}


def journal_dir():
    env = os.environ.get("JOURNAL_DIR")
    if env:
        return env if os.path.isdir(env) else None
    sib = os.path.join(os.path.dirname(_REPO_ROOT), "Obsidian_Journal")
    return sib if os.path.isdir(sib) else None


def _frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    try:
        import yaml
        meta = yaml.safe_load(m.group(1)) or {}
    except Exception:  # noqa: BLE001 — malformed YAML: keep the body
        meta = {}
    return (meta if isinstance(meta, dict) else {}), text[m.end():]


def _sections(body, wanted):
    """{key: [bullet, ...]} for the wanted ``## Heading`` blocks (blank bullets dropped)."""
    out = {k: [] for k in wanted.values()}
    current = None
    for line in body.splitlines():
        h = re.match(r"^##\s+(.*?)\s*$", line)
        if h:
            current = wanted.get(h.group(1).strip())
            continue
        if line.startswith("---"):
            current = None
            continue
        if current:
            s = line.strip()
            if s.startswith(("-", "*")):
                s = s[1:].strip()
            if s and not s.startswith("*("):
                out[current].append(s)
    return out


def _clean(v):
    return None if v in (None, "", []) else v


def parse_life(text):
    meta, body = _frontmatter(text)
    entry = {"mood": _clean(meta.get("mood")), "energy": _clean(meta.get("energy"))}
    entry.update(_sections(body, LIFE_SECTIONS))
    return entry


def parse_dream(text):
    meta, body = _frontmatter(text)
    entry = {"clarity": _clean(meta.get("clarity")), "emotion": _clean(meta.get("emotion")),
             "symbols": _clean(meta.get("symbols"))}
    entry.update(_sections(body, DREAM_SECTIONS))
    return entry


def _has_content(entry):
    return any(v for v in entry.values())


def read_range(start, end, root=None):
    """{iso_date: {"life": {...}?, "dream": {...}?}} for start..end inclusive."""
    root = root or journal_dir()
    out = {}
    if not root:
        return out
    d = start
    while d <= end:
        iso = d.isoformat()
        day = {}
        for kind, rel, parser in (
                ("life", os.path.join("daily", "life", f"{iso}.md"), parse_life),
                ("dream", os.path.join("daily", "dreams", f"dream_{iso}.md"), parse_dream)):
            p = os.path.join(root, rel)
            if os.path.isfile(p):
                try:
                    with open(p, encoding="utf-8") as f:
                        entry = parser(f.read())
                    if _has_content(entry):
                        day[kind] = entry
                except OSError:
                    pass
        if day:
            out[iso] = day
        d += datetime.timedelta(days=1)
    log.info("journal: %d day(s) with life/dream entries in %s..%s", len(out), start, end)
    return out
