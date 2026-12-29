#!/usr/bin/env python3
"""findings.py — the one writer of .claude/skills-state/sdlc-findings.yaml,
the cross-skill FND-NNN queue (CLAUDE.md section 13).

Any sdlc stage that NOTICES a defect in this project's docs/ records it here
and moves on; /sdlc:repair localizes it to the artifact that is actually
wrong and fixes it there. Nothing else writes the queue: not a skill by hand,
not a heredoc, not the doctor sweep (which imports this module). Every entry
is validated against validate_findings.py's models BEFORE it is appended, so a
row that would fail the validator never reaches the file.

Skills call it as   python "${CLAUDE_SKILL_DIR}/../repair/findings.py" ...
Ambient sessions    python .claude/sdlc/findings.py ...   (installed by setup)

Usage:
    findings.py add --raised-by sdlc-arch --kind contract_contradiction \
        --summary "<one line>" --evidence "<line>" [--evidence "<line>" ...] \
        [--suspected-stage arch] [--suspected-source docs/ARCH__x.yaml] \
        [--symbol <sym>] [--qualified-task <cid>/TSK-NNN] [--file docs/X.yaml] \
        [--field-path <dotted>] [--detected-by <check-or-phase>] \
        [--severity {integrity,behavioural,cosmetic}] \
        [--related FND-NNN ...] [--session-id <id>] [--allow-duplicate]
    findings.py list [--open] [--status s ...] [--stage s] [--raised-by r] [--json]
                        # each row carries its severity (an unstamped finding
                        # prints `behavioural*`) under a one-line count
    findings.py cluster [--path P] [--json]
                        # the findings still to localize (open/triaged, no
                        # located_stage) grouped into bounded clusters that
                        # share identifier tokens - what Phase 2 sends ONE
                        # localize worker to, instead of one per finding
    findings.py list --owed-by docs/<artifact> [--json]
                        # the re-invoke findings waiting on that file + the
                        # handoff notes left for it (read by every --reconcile)
    findings.py plan [--from <dir of localize reports>] [--doctor-json <snapshot>]
                     [--close-first FND-NNN ...] [--json]
                        # the open set grouped into aggregates (write sets that
                        # share an artifact) and ordered into stage-waves,
                        # upstream first - the table /sdlc:repair's plan gate
                        # shows; provisional from queue fields alone, exact
                        # once wave 1's reports are in
    findings.py reopen FND-NNN
                        # a resolved/wontfix/deferred finding whose owed work
                        # turned out incomplete (doctor.py --provenance's
                        # "should be reopened" hint names the command).
                        # Mode-aware: mode=re-invoke -> triaged, resolution
                        # KEPT (downstream_rerun replayed unconditionally -
                        # this script never asks which stage still needs it,
                        # the repair session that reopened it decides); any
                        # other mode -> open, resolution stripped, its
                        # artifacts_touched folded into a new evidence line
                        # so the walk record is not simply discarded.
    findings.py validate [--upgrade]
                        # --upgrade: when every gated check already passes
                        # with ZERO warnings, raise findings_file_version to
                        # the current floor (NEW_FILE_VERSION) and write it;
                        # a no-op if already there, refused while any warning
                        # remains. The one sanctioned writer of this field
                        # besides a fresh empty queue.
    findings.py stats
    findings.py archive
                        # moves each resolved finding, whole, out of the live
                        # queue into sdlc-archive/findings-NNN.yaml beside it
                        # (NNN = (n-1)//200 of FND-n). One a live entry names in
                        # duplicate_of / recurrence_of stays, so the live file
                        # validates without the archive. Every reader of history
                        # reads both; an id in both reads from the queue.
    findings.py prune-run [--dry-run]
                        # removes an ended repair run's reports:
                        # sdlc-repair/localize/FND-NNN.yaml and
                        # reports/FND-NNN.report.yaml, and only where git holds
                        # the copy or the finding is closed, never one a live
                        # finding cites. Every name under sdlc-repair/ the skill
                        # did not write is listed, never deleted.
                        # archive and prune-run do nothing while the repair
                        # state file says in_progress.
  Global: [--project-root <dir>] [--path <queue path>] (before or after the verb)

`add` mints the next id (max(last_ids.FND, highest live or archived) + 1), refuses to
record a second copy of a still-open defect (same detected_by + summary) or of
one repair parked as latent (status deferred, resolution.park_reason latent:
it prints `parked as FND-NNN` and writes nothing) unless --allow-duplicate, and stamps recurrence_of / recurrence when a resolved or
wontfix finding already named the same symbol or task with the same kind AND
says much the same thing (summary / evidence overlap, RECURRENCE_FLOOR). A
finding that matches only on symbol and kind is not stamped; it carries
`resembles: FND-NNN`, a pointer to read, never a reason to lead with re-invoke.

Exit codes:
    0 — recorded (or deliberately not recorded: a duplicate), listed, valid,
        reopened, archived or pruned (also: nothing to move or prune, or
        refused because a repair run is in progress).
    1 — the entry was rejected: it would not validate, or a flag value is not
        in the schema's enum. Nothing was written. `reopen` on an id that is
        neither in the queue nor in its archive, or whose status is not
        resolved/wontfix/deferred, is the same rejection, and so is `archive`
        on a queue that fails validation.
    2 — the queue (or an archive bucket the verb needs) could not be read or
        parsed, or could not be written. A
        queue that merely FAILS VALIDATION does not block an append: the entry
        lands and the run warns, because a producer must never lose a finding
        to a row somebody else wrote (ledger IMP-124).
    3 — required dependency missing (pyyaml, pydantic v2, or
        validate_findings.py not reachable from this script).
"""

from __future__ import annotations

import argparse
import copy
import glob
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ERROR: pyyaml is required.\nInstall with:  pip install pyyaml", file=sys.stderr)
    sys.exit(3)

GLOSSARY_PATH = ".claude/rules/sdlc-output-glossary.md"
QUEUE_REL = Path(".claude/skills-state/sdlc-findings.yaml")
STATE_REL_TMPL = ".claude/skills-state/sdlc-{skill}.state.yaml"
FND_RE = re.compile(r"^FND-\d{3,}$")
RAISED_BY_RE = re.compile(r"^(sdlc-[a-z0-9-]+|user)$")
MAX_EVIDENCE = 5
MAX_EVIDENCE_LEN = 300
# IMP-196: the floor a fresh queue starts at, and the target `validate
# --upgrade` raises an existing queue to once every gated check on it passes
# with ZERO warnings. Was "2"; raised to "3" alongside validate_findings.py's
# ARTIFACTS_TOUCHED_GATED_VERSION / SITES_CONSIDERED_GATED_VERSION so a fresh
# queue is born past both floors and `--upgrade` has somewhere to raise an
# older one TO.
NEW_FILE_VERSION = "3"

# Statuses a fresh `add` deduplicates against: a defect nobody has closed yet.
# The doctor sweep widens this (see doctor.py) because it re-runs the same
# checks every time and must not re-mint what a person already dismissed.
OPEN_STATUSES = ("open", "triaged")
CLOSED_STATUSES = ("resolved", "wontfix")

# The archive beside the live queue: closed findings, bucketed by id so that
# id -> file is arithmetic. Only `resolved` moves; wontfix and duplicate stay,
# because new sightings are matched against them.
ARCHIVE_DIRNAME = "sdlc-archive"
BUCKET_SIZE = 200
BUCKET_RE = re.compile(r"findings-(\d{3,})\.yaml")

# The repair run's scratch tree, beside the queue too. PRUNABLE is the closed set
# of names `prune-run` may delete (what the worker briefs write as reports);
# RUN_OWN (the run's other two folders) and RUN_FILES (the adopt manifests that
# `/sdlc:code` applies later) are the skill's own too: kept, neither pruned nor
# listed.
RUN_DIRNAME = "sdlc-repair"
REPAIR_STATE_NAME = "sdlc-repair.state.yaml"
PRUNABLE = {"localize": re.compile(r"(FND-\d{3,})\.yaml"),
            "reports": re.compile(r"(FND-\d{3,})\.report\.yaml")}
RUN_OWN = {"gate": re.compile(r"answers\.yaml|plan\.md"), "inflight": re.compile(r"FND-\d{3,}\.json")}
RUN_FILES = re.compile(r"adopt-FND-\d{3,}\.json")
# A finding in one of these still needs what it cites; one in PRUNE_CLOSED holds
# (or points at) what its report said.
CITING_STATUSES = ("open", "triaged", "deferred")
PRUNE_CLOSED = ("resolved", "wontfix", "duplicate")
# validate_findings.Severity, most serious first; a copy because `list` and
# `cluster` need no pydantic (findings_selftest pins the two together). A
# finding with no stamp reads as behavioural.
SEVERITIES = ("integrity", "behavioural", "cosmetic")
UNSTAMPED_SEVERITY = "behavioural"

# /sdlc:<skill> [<cid>]  ->  the artifact that invocation rewrites. One map for
# every reader of "what does this finding still owe": doctor.py (the awaiting
# label, the --provenance hints), validate_findings.py (whether a handoff note
# lands where anyone reads it) and `list --owed-by` (the reconcile run the
# finding is waiting on, reading why).
SKILL_ARTIFACT = {
    "prd": ("PRD", "yaml"), "ux": ("UX", "yaml"), "design": ("DESIGN", "yaml"),
    "data": ("DATA-MODEL", "yaml"), "api": ("API", "yaml"), "arch": ("ARCH", "yaml"),
    "test": ("TEST-STRATEGY", "yaml"), "task": ("TASKS", "json"),
}
SHARDED_SKILLS = ("arch", "test", "task")
RERUN_RE = re.compile(r"/sdlc:([a-z]+)(?:\s+([A-Za-z0-9][\w-]*))?")
ARTIFACT_RE = re.compile(r"\b([A-Z][A-Z0-9-]*(?:__[a-z0-9-]+)?\.(?:yaml|json))\b")
# A re-invoke finding owes its downstream artifacts for as long as it is open.
AWAITING_STATUSES = OPEN_STATUSES


def _force_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def _iso_utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_project_root(arg: Optional[str]) -> Path:
    if arg:
        return Path(arg).resolve()
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    return Path.cwd()


# =============================================================================
# The validator. findings.py never re-implements the schema: it imports the
# models from validate_findings.py — beside this file in the plugin, and
# beside the installed copy under .claude/sdlc/ (setup installs both).
# =============================================================================

def _validator_candidates() -> List[Path]:
    here = Path(__file__).resolve().parent
    cands = [here / "validate_findings.py"]
    skill_dir = os.environ.get("CLAUDE_SKILL_DIR")
    if skill_dir:
        cands.append(Path(skill_dir).resolve().parent / "repair" / "validate_findings.py")
    home = Path.home()
    for pat in (
        str(home / ".claude" / "plugins" / "**" / "sdlc" / "skills" / "repair" / "validate_findings.py"),
    ):
        cands += [Path(p) for p in sorted(glob.glob(pat, recursive=True))]
    return cands


_VALIDATOR = None


def validator_module():
    """Import validate_findings once. Exit 3 when it cannot be found: a queue
    written without validation is exactly what this helper exists to prevent."""
    global _VALIDATOR
    if _VALIDATOR is not None:
        return _VALIDATOR
    for cand in _validator_candidates():
        if cand.is_file():
            spec = importlib.util.spec_from_file_location("validate_findings", cand)
            if spec is None or spec.loader is None:
                continue
            mod = importlib.util.module_from_spec(spec)
            # Registered BEFORE exec: the validator's models use postponed
            # annotations, which pydantic resolves through sys.modules.
            sys.modules["validate_findings"] = mod
            try:
                spec.loader.exec_module(mod)
            except SystemExit as e:  # pydantic/pyyaml missing inside the validator
                sys.exit(int(e.code or 3))
            _VALIDATOR = mod
            return mod
    print("ERROR: validate_findings.py is not reachable from findings.py - it must sit "
          "beside this script (the plugin's repair/ folder, or .claude/sdlc/ after "
          "/sdlc:setup). Nothing was written.", file=sys.stderr)
    sys.exit(3)


# =============================================================================
# Queue I/O
# =============================================================================

def empty_queue() -> Dict[str, Any]:
    return {
        "findings_file_version": NEW_FILE_VERSION,
        "last_updated": None,
        "last_ids": {"FND": 0},
        "findings": [],
    }


def yaml_load(text: str) -> Any:
    """libyaml when installed. A broken file is parsed again in pure Python,
    whose error quotes the line."""
    try:
        return yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    except yaml.YAMLError:
        return yaml.load(text, Loader=yaml.SafeLoader)


def yaml_dump(data: Any) -> str:
    """`yaml.safe_dump` through libyaml when present; the output is byte-identical
    to the pure dumper, so a consumer's queue diff does not change."""
    return yaml.dump(data, Dumper=getattr(yaml, "CSafeDumper", yaml.SafeDumper),
                     sort_keys=False, allow_unicode=True, width=100)


def load_findings(path: Path) -> Dict[str, Any]:
    """Load the queue, defaulting an absent file to an empty version-2 queue.
    Raises OSError / yaml.YAMLError / ValueError on an unreadable file."""
    if not path.is_file():
        return empty_queue()
    raw = yaml_load(path.read_text(encoding="utf-8"))
    if raw is None:
        return empty_queue()
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    raw.setdefault("findings_file_version", "1")
    raw["findings_file_version"] = str(raw["findings_file_version"])
    if not isinstance(raw.get("last_ids"), dict):
        raw["last_ids"] = {}
    raw["last_ids"].setdefault("FND", 0)
    if not isinstance(raw.get("findings"), list):
        raw["findings"] = []
    return raw


def write_atomic(path: Path, text: str) -> None:
    """Write beside the target, then rename over it: a run killed mid-write
    leaves the old file whole. A symlinked target is written through."""
    target = Path(os.path.realpath(path)) if os.path.islink(path) else Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        for attempt in range(5):
            try:
                os.replace(tmp, target)
                return
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.2)   # Windows: a scanner or an editor holds the target for a moment
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def dump_findings(data: Dict[str, Any], path: Path) -> None:
    data["last_updated"] = _iso_utc_now()
    write_atomic(path, yaml_dump(data))


# =============================================================================
# The archive - <queue dir>/sdlc-archive/findings-NNN.yaml, NNN = (n-1)//200:
# {archive_of: sdlc-findings.yaml, findings: [<whole entries>]}. An id held in
# both (an interrupted move) reads from the live queue.
# =============================================================================

def _entry_id(f: Any) -> str:
    return str(f.get("fnd_id")) if isinstance(f, dict) else ""


def archive_dir(path: Path) -> Path:
    return Path(path).parent / ARCHIVE_DIRNAME


def bucket_path(path: Path, n: int) -> Path:
    return archive_dir(path) / f"findings-{(n - 1) // BUCKET_SIZE:03d}.yaml"


def bucket_files(path: Path) -> List[Path]:
    folder = archive_dir(path)
    if not folder.is_dir():
        return []
    hits = []
    for p in folder.iterdir():
        m = BUCKET_RE.fullmatch(p.name)
        if m and p.is_file():
            hits.append((int(m.group(1)), p))
    return [p for _n, p in sorted(hits)]


def load_bucket(bucket: Path) -> List[Dict[str, Any]]:
    """One bucket's entries ([] when absent). Raises OSError / yaml.YAMLError /
    ValueError on a file that is not a findings bucket."""
    if not bucket.is_file():
        return []
    raw = yaml_load(bucket.read_text(encoding="utf-8"))
    entries = raw.get("findings") if isinstance(raw, dict) else None
    if (not isinstance(entries, list) or raw.get("archive_of") != QUEUE_REL.name
            or not all(FND_RE.match(_entry_id(f)) for f in entries)):
        raise ValueError(f"{bucket}: not a bucket of {QUEUE_REL.name}")
    return entries


def write_bucket(bucket: Path, entries: List[Dict[str, Any]]) -> None:
    write_atomic(bucket, yaml_dump({"archive_of": QUEUE_REL.name, "findings": entries}))


def load_archive(path: Path) -> List[Dict[str, Any]]:
    return [f for bucket in bucket_files(path) for f in load_bucket(bucket)]


def highest_archived(path: Path) -> int:
    """The highest id the archive holds: ids are bucketed arithmetically, so the
    newest bucket has it."""
    for bucket in reversed(bucket_files(path)):
        entries = load_bucket(bucket)
        if entries:
            return max(_fnd_num(_entry_id(f)) for f in entries)
    return 0


def merge_history(live: List[Any], archived: List[Dict[str, Any]]) -> List[Any]:
    """The live entries plus the archived ones whose id the queue does not hold,
    in id order."""
    held = {_entry_id(f) for f in live}
    extra = [f for f in archived if _entry_id(f) not in held]
    return sorted(live + extra, key=lambda f: _fnd_num(_entry_id(f))) if extra else list(live)


def load_all(path: Path) -> Dict[str, Any]:
    """The queue plus its archive - for every reader of history. Raises like
    load_findings, a bucket included. Never write the result back."""
    data = load_findings(path)
    data["findings"] = merge_history(data["findings"], load_archive(path))
    return data


def movable(findings: List[Any]) -> List[Dict[str, Any]]:
    """The resolved entries that can leave the queue: not those an entry that
    stays names in duplicate_of or recurrence_of, taken transitively, so the
    live file validates on its own."""
    by_id = {_entry_id(f): f for f in findings if isinstance(f, dict)}
    kept = {i for i, f in by_id.items() if f.get("status") != "resolved" or not FND_RE.match(i)}
    todo = list(kept)
    while todo:
        f = by_id[todo.pop()]
        for key in ("duplicate_of", "recurrence_of"):
            ref = str(f.get(key) or "")
            if ref in by_id and ref not in kept:
                kept.add(ref)
                todo.append(ref)
    return [f for i, f in by_id.items() if i not in kept]


def live_run(path: Path) -> Optional[str]:
    """Why a clean-up must not run now, or None."""
    state = Path(path).parent / REPAIR_STATE_NAME
    if not state.is_file():
        return None
    try:
        doc = yaml_load(state.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, ValueError):
        return f"{state.name} cannot be read, so a repair run may be in progress"
    if isinstance(doc, dict) and str(doc.get("status")) == "in_progress":
        return f"a repair run is in progress ({state.name})"
    return None


def _inside(path: Path, parent: Path) -> bool:
    """True when `path` really is `parent/<its name>`: no symlink or junction
    leads it elsewhere."""
    want = os.path.join(os.path.realpath(parent), path.name)
    return os.path.normcase(os.path.realpath(path)) == os.path.normcase(want)


def _owner_root(path: Path, default: Path) -> Path:
    """The project that owns this queue (not the cwd's, for a --path elsewhere)."""
    qp = Path(path).resolve()
    if qp.parent.name == "skills-state" and qp.parent.parent.name == ".claude":
        return qp.parents[2]
    return default


def next_fnd(data: Dict[str, Any]) -> int:
    """Counter reconciliation (CLAUDE.md section 2): the on-disk maximum wins
    over a stale counter, so an EXIT/resume can never reissue an id."""
    highest = 0
    for f in data.get("findings") or []:
        if isinstance(f, dict):
            m = FND_RE.match(str(f.get("fnd_id", "")))
            if m:
                highest = max(highest, int(str(f["fnd_id"]).split("-")[1]))
    try:
        counter = int(data.get("last_ids", {}).get("FND") or 0)
    except (TypeError, ValueError):
        counter = 0
    return max(counter, highest) + 1


# =============================================================================
# What an open re-invoke finding still owes
# =============================================================================

def _artifact_name(path: Any) -> str:
    """'docs/TASKS__x.json#TSK-001.test_spec' -> 'TASKS__x.json'."""
    return str(path or "").split("#", 1)[0].replace("\\", "/").rsplit("/", 1)[-1]


def _join_ids(ids, limit: int = 12) -> str:
    ids = [str(i) for i in ids]
    shown = ", ".join(ids[:limit])
    return shown if len(ids) <= limit else f"{shown} (+{len(ids) - limit} more)"


def rerun_artifacts(commands) -> List[str]:
    """'/sdlc:test demo-api --reconcile' -> 'TEST-STRATEGY__demo-api.yaml';
    '/sdlc:arch --system --reconcile' and '/sdlc:arch' -> 'ARCH.yaml'. A bare
    sharded form ('/sdlc:test --reconcile') maps to the system file only, so
    repair names the container whenever it knows one."""
    out: List[str] = []
    for cmd in commands or []:
        for m in RERUN_RE.finditer(str(cmd)):
            skill, arg = m.group(1), m.group(2)
            if skill not in SKILL_ARTIFACT:
                continue
            base, ext = SKILL_ARTIFACT[skill]
            if arg and not arg.startswith("-") and skill in SHARDED_SKILLS:
                out.append(f"{base}__{arg}.{ext}")
            else:
                out.append(f"{base}.{ext}")
    return out


def owed_artifacts(res: Any) -> List[str]:
    """The artifact file names a re-invoke resolution still owes: the files its
    downstream_rerun commands rewrite, plus the targets of propagation hops
    with no verified_at. A verified hop, a code hop and any other mode owe
    nothing."""
    if not isinstance(res, dict) or res.get("mode") != "re-invoke":
        return []
    names = rerun_artifacts([str(x) for x in (res.get("downstream_rerun") or []) if x])
    for h in res.get("propagation") or []:
        if not isinstance(h, dict) or str(h.get("verified_at") or "").strip():
            continue
        name = _artifact_name(h.get("target"))
        if ARTIFACT_RE.fullmatch(name):
            names.append(name)
    out: List[str] = []
    for n in names:
        if n not in out:
            out.append(n)
    return out


def awaiting_registry(data: Dict[str, Any]) -> Dict[str, Tuple[str, str, List[str]]]:
    """artifact file name -> (fnd_id, label, owed commands) for every artifact
    an open re-invoke finding still owes (see owed_artifacts).

    Such an artifact is red on every sweep until the user runs the owed
    command, and its first defect line moves as the chain advances (a ux hop
    surfaces 'SCR-017 has no task', the arch hop five work_unit names) - so
    the summary-keyed dedupe never matched and every sweep minted the known
    failure again (ledger IMP-077, aicf LSN-058: FND-080 -> FND-085)."""
    reg: Dict[str, Tuple[str, str, List[str]]] = {}
    for f in data.get("findings") or []:
        if not isinstance(f, dict) or f.get("status") not in AWAITING_STATUSES:
            continue
        res = f.get("resolution") if isinstance(f.get("resolution"), dict) else None
        names = owed_artifacts(res)
        if not names:
            continue
        fnd_id = str(f.get("fnd_id"))
        cmds = [str(x) for x in (res.get("downstream_rerun") or []) if x]
        label = f"awaiting re-invocation per {fnd_id}" + (f" ({_join_ids(cmds, 2)})" if cmds else "")
        for name in names:
            reg.setdefault(name, (fnd_id, label, cmds))
    return reg


def owed_findings(data: Dict[str, Any], artifact: str) -> List[Dict[str, Any]]:
    """The open re-invoke findings that owe ``artifact`` (a docs/ path or a bare
    file name), each as the compact record a reconcile run reads: what was
    wrong, what repair changed, the commands still owed, and the handoff notes
    repair left for THIS file - the reason for the change, carried on disk so
    a fresh session does not need the one that made it."""
    name = _artifact_name(artifact)
    out: List[Dict[str, Any]] = []
    for f in data.get("findings") or []:
        if not isinstance(f, dict) or f.get("status") not in AWAITING_STATUSES:
            continue
        res = f.get("resolution") if isinstance(f.get("resolution"), dict) else None
        if name not in owed_artifacts(res):
            continue
        handoff = res.get("handoff") if isinstance(res.get("handoff"), list) else []
        notes = [{"key": h.get("key"), "note": str(h.get("note")).strip(),
                  "basis": str(h.get("basis") or "unstated"),
                  "retired": [str(t) for t in (h.get("retired") or []) if str(t).strip()]}
                 for h in handoff
                 if isinstance(h, dict) and _artifact_name(h.get("artifact")) == name
                 and str(h.get("note") or "").strip()]
        out.append({
            "fnd_id": f.get("fnd_id"),
            "summary": f.get("summary"),
            "located_stage": res.get("located_stage"),
            "fix": res.get("summary"),
            "downstream_rerun": [str(x) for x in (res.get("downstream_rerun") or []) if x],
            "handoff": notes,
        })
    return out


# =============================================================================
# Reopen — the sanctioned pen back into scope for a closed finding whose owed
# work turned out incomplete (ledger IMP-158)
# =============================================================================

REOPENABLE_STATUSES = ("resolved", "wontfix", "deferred")


def reopen_finding(data: Dict[str, Any], fnd_id: str) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Flip a closed finding back into scope, mode-aware — a blind status
    overwrite would itself write the class of invalid row 1.17 just rejected
    (an open finding still carrying a resolution block, or a triaged one
    carrying a non-re-invoke mode):

      - mode re-invoke -> triaged, resolution KEPT as-is (SKILL.md: a triaged
        finding may carry exactly this partial-progress block). Its
        downstream_rerun is replayed unconditionally; deciding which stage
        still needs the reconcile is the repair session's call, not this
        script's — it stays non-interactive.
      - anything else (surgical / additive / none / no mode) -> open,
        resolution stripped (SKILL.md: an open finding carries no resolution
        block at all). The walk is not simply discarded: its
        artifacts_touched is folded into one new evidence line, so a fresh
        session still knows what was touched before, even though the finding
        starts over.

    Returns (the mutated finding, []) on success, or (None, [problem, ...])
    without touching `data` when it cannot be reopened.
    """
    target = None
    for f in data.get("findings") or []:
        if isinstance(f, dict) and str(f.get("fnd_id")) == fnd_id:
            target = f
            break
    if target is None:
        return None, [f"{fnd_id} is not in this queue or its archive."]
    status = target.get("status")
    if status not in REOPENABLE_STATUSES:
        return None, [f"{fnd_id} is status={status!r} - reopen only applies to "
                      f"{'/'.join(REOPENABLE_STATUSES)}."]
    res = target.get("resolution") if isinstance(target.get("resolution"), dict) else {}
    if (res or {}).get("mode") == "re-invoke":
        target["status"] = "triaged"
        # resolution is kept exactly as recorded: SKILL.md's triaged +
        # re-invoke shape, the same partial-progress block a run in progress
        # already carries.
    else:
        touched = [str(a) for a in (res or {}).get("artifacts_touched") or []]
        note = (f"reopened {_iso_utc_now()}: previously touched {_join_ids(touched, 6)} "
                f"(resolution stripped on reopen)" if touched else
                f"reopened {_iso_utc_now()} (resolution stripped on reopen)")
        evidence = list(target.get("evidence") or [])
        evidence.append(note[:MAX_EVIDENCE_LEN])
        if len(evidence) > MAX_EVIDENCE:
            evidence = evidence[-MAX_EVIDENCE:]
        target["evidence"] = evidence
        target["status"] = "open"
        target["resolution"] = None
    return target, []


# =============================================================================
# Dedupe + recurrence
# =============================================================================

def dedupe_key(entry: Dict[str, Any]) -> Tuple[Optional[str], str]:
    return (entry.get("detected_by"), str(entry.get("summary") or "")[:200])


def find_duplicate(data: Dict[str, Any], entry: Dict[str, Any],
                   statuses=OPEN_STATUSES) -> Optional[str]:
    """The id of a still-open finding with the same (detected_by, summary)."""
    key = dedupe_key(entry)
    for f in data.get("findings") or []:
        if isinstance(f, dict) and f.get("status") in statuses and dedupe_key(f) == key:
            return str(f.get("fnd_id"))
    return None


def find_parked_latent(data: Dict[str, Any], entry: Dict[str, Any]) -> Optional[str]:
    """The id of a finding repair PARKED as latent (status deferred,
    resolution.park_reason latent) with the same (detected_by, summary): the
    defect was already seen and set aside, so a re-sighting is not a new
    finding. A deferral without a park_reason is a person's decision and is
    not matched here."""
    key = dedupe_key(entry)
    for f in data.get("findings") or []:
        if not isinstance(f, dict) or f.get("status") != "deferred":
            continue
        res = f.get("resolution")
        if isinstance(res, dict) and res.get("park_reason") == "latent" and dedupe_key(f) == key:
            return str(f.get("fnd_id"))
    return None


def _anchor(entry: Dict[str, Any]) -> Optional[str]:
    sa = entry.get("surfaced_at") or {}
    if not isinstance(sa, dict):
        return None
    return sa.get("qualified_task") or sa.get("symbol") or None


# A recurrence is a claim that a closed finding's defect came back, and repair's
# gate acts on it (re-invoke leads). Where a defect surfaced and a coarse `kind`
# are not evidence of WHAT is wrong - a busy symbol collects unrelated findings
# - so the stamp also needs the two texts to agree. The score is the larger of
# the summary overlap and the summary+evidence overlap (Jaccard over atoms, the
# anchor's own atoms removed: a repeat may carry wholly new-run evidence, a
# different defect on the same symbol shares nothing but the symbol).
# Calibration, on one real queue: the same-symbol-and-kind pairs that were NOT
# the same defect scored at most 0.23 (a related-but-distinct pair, 0.30 on the
# summary alone); the selftest's near-copy repeat scores 0.75. No real repeat
# was available, so the floor sits above the false pairs and well below a copy.
RECURRENCE_FLOOR = 0.35

# The atom tokenizer is a local copy of the lesson skill's lessons.py (tokenize /
# _atoms): this script is installed alone in a consumer project and cannot import
# a sibling skill's module. The selftest pins the behaviour; keep the two alike.
_TOKEN_STOPWORDS = frozenset("""
the a an and or of to in on is are it its for with that this so not but be as
by from at every any no all one two own only still while which what when where
who how than then there their they them has have had was were will would can
could should may might must does did done none non per via out into over under
before after same other another each both few more most some such too very just
now the sdlc claude
""".split())
_TOKEN_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_./\\-]*|\d{3,5}")
_TOKEN_SPLIT_RE = re.compile(r"[._/\\-]+")
_TOKEN_HUMP_RE = re.compile(r"[A-Z]+(?![a-z])|[A-Z][a-z]+|[a-z]+|\d+")


def _atoms(text: Any) -> set:
    """Free text -> identifier atoms: `run_stage` and `RunStage` -> {run, stage}."""
    out: set = set()
    for word in _TOKEN_WORD_RE.findall(str(text or "")):
        for piece in _TOKEN_SPLIT_RE.split(word):
            for atom in _TOKEN_HUMP_RE.findall(piece):
                low = atom.lower()
                if len(low) > 2 and low not in _TOKEN_STOPWORDS:
                    out.add(low)
    return out


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a or b) else 0.0


def _overlap_score(a: Dict[str, Any], b: Dict[str, Any], skip: set) -> float:
    """max(summary overlap, summary+evidence overlap) of two findings, with the
    shared anchor's atoms (`skip`) removed."""
    def both(f: Dict[str, Any]) -> Tuple[set, set]:
        summary = _atoms(f.get("summary")) - skip
        evidence = _atoms(" ".join(str(e) for e in (f.get("evidence") or []))) - skip
        return summary, summary | evidence
    (a_s, a_se), (b_s, b_se) = both(a), both(b)
    return max(_jaccard(a_s, b_s), _jaccard(a_se, b_se))


def _field_path(entry: Dict[str, Any]) -> Optional[str]:
    sa = entry.get("surfaced_at")
    return (sa.get("field_path") or None) if isinstance(sa, dict) else None


def find_recurrence(data: Dict[str, Any], entry: Dict[str, Any]
                    ) -> Tuple[Optional[Tuple[str, int]], Optional[str]]:
    """(stamp, near): `stamp` is (earlier id, recurrence count) when a
    resolved/wontfix finding named the same task-or-symbol with the same kind
    AND its content overlaps this one's at RECURRENCE_FLOOR or more; the count
    is the earlier finding's count + 1. Of several, the best-overlapping prior
    wins and a tie goes to the later entry. Two different `field_path`s veto.
    `near` is the best same-anchor-and-kind closed finding that fell below the
    floor (only when `stamp` is None): a pointer to read, never a stamp."""
    anchor = _anchor(entry)
    if not anchor:
        return None, None
    kind = entry.get("kind")
    fresh_path = _field_path(entry)
    skip = _atoms(anchor)
    best: Optional[Tuple[float, str, int]] = None
    near: Optional[Tuple[float, str]] = None
    for f in data.get("findings") or []:
        if not isinstance(f, dict) or f.get("status") not in CLOSED_STATUSES:
            continue
        if f.get("kind") != kind:
            continue
        sa = f.get("surfaced_at") or {}
        if not isinstance(sa, dict) or anchor not in (sa.get("qualified_task"), sa.get("symbol")):
            continue
        prior_path = _field_path(f)
        if fresh_path and prior_path and fresh_path != prior_path:
            continue
        score = _overlap_score(entry, f, skip)
        fid = str(f.get("fnd_id"))
        if score >= RECURRENCE_FLOOR:
            prior = f.get("recurrence")
            prior_n = int(prior) if isinstance(prior, int) else 0
            if best is None or score >= best[0]:     # a tie goes to the later entry
                best = (score, fid, prior_n + 1)
        elif near is None or score >= near[0]:
            near = (score, fid)
    if best:
        return (best[1], best[2]), None
    return None, (near[1] if near else None)


# =============================================================================
# Append (the only write path)
# =============================================================================

class QueueError(Exception):
    """The queue on disk cannot be used (unreadable, or already invalid)."""


class EntryRejected(Exception):
    """The candidate entry would not validate; nothing was written."""

    def __init__(self, problems: List[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def append_findings(path: Path, entries: List[Dict[str, Any]], *,
                    dedupe_statuses=OPEN_STATUSES, allow_duplicate: bool = False,
                    stamp_recurrence: bool = True, tolerate_existing: bool = False):
    """Validate-then-append. Returns (added, skipped, pre_existing_errors):
    added    = [(fnd_id, entry)] in the order they were written
    skipped  = [(entry, duplicate_of_id, parked)] for entries a twin covers: a
               still-open one (parked False) or one repair parked as latent
    pre_existing_errors = problems the queue ALREADY had when this was called

    The whole candidate queue (existing rows + every new entry) is validated
    before the file is touched. An invalid NEW entry raises EntryRejected and
    nothing is written — not even the entries that were fine.

    `tolerate_existing` decides what an already-invalid queue means. Refusing
    it (the default, and what the doctor sweep wants) protects a queue nobody
    has repaired. For a PRODUCER — code's raising conditions, every skill's
    close-phase drain — refusing it threw away a finding because of a row
    written by someone else, at the one moment the finding had nowhere else
    to go, so `cmd_add` passes True and reports the queue's own problem
    instead (ledger IMP-124).
    """
    vf = validator_module()
    try:
        data = load_findings(path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        raise QueueError(f"cannot read {path}: {e}")

    # Counter reconciliation (CLAUDE.md section 2) happens BEFORE the queue is
    # judged: a counter that fell behind the ids on disk is exactly the state
    # this helper exists to recover from, not a reason to refuse the append.
    # An archived id is never reissued. An unreadable bucket is said, not fatal:
    # a producer must not lose its finding to it.
    try:
        floor = highest_archived(path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        floor = 0
        print(f"  note: the findings archive cannot be read ({e}) - the id comes from the "
              f"queue's own counter.", file=sys.stderr)
    data["last_ids"]["FND"] = max(next_fnd(data) - 1, floor)
    _doc, pre_errors, _warns = vf.validate_raw(data, str(path), queue_path=path)
    if pre_errors and not tolerate_existing:
        raise QueueError(
            f"{path} already fails validation ({len(pre_errors)} problem(s)); nothing appended - "
            f"run validate_findings.py and repair the queue first. First problem: {pre_errors[0]}"
        )

    counter = next_fnd(data)
    archived: Optional[List[Dict[str, Any]]] = None   # read once, for the first anchored entry
    added: List[Tuple[str, Dict[str, Any]]] = []
    skipped: List[Tuple[Dict[str, Any], str, bool]] = []
    now = _iso_utc_now()
    for raw_entry in entries:
        entry = dict(raw_entry)
        if not allow_duplicate:
            dup = find_duplicate(data, entry, dedupe_statuses)
            if dup:
                skipped.append((entry, dup, False))
                continue
            parked = find_parked_latent(data, entry)
            if parked:
                skipped.append((entry, parked, True))
                continue
        entry["fnd_id"] = f"FND-{counter:03d}"
        entry.setdefault("raised_at", now)
        entry.setdefault("status", "open")
        entry.setdefault("resolution", None)
        if stamp_recurrence and not entry.get("recurrence_of") and _anchor(entry):
            if archived is None:
                try:
                    archived = load_archive(path)
                except (OSError, yaml.YAMLError, ValueError):
                    archived = []
            rec, near = find_recurrence({"findings": merge_history(data["findings"], archived)}, entry)
            if rec:
                entry["recurrence_of"], entry["recurrence"] = rec
            elif near and not entry.get("resembles"):
                entry["resembles"] = near
        # Field-level check on the entry alone first: the message then names
        # the entry's own field, not "findings -> 37 -> evidence".
        try:
            vf.Finding.model_validate(entry)
        except vf.ValidationError as e:
            problems = [f"{' -> '.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]
            raise EntryRejected(problems)
        data["findings"].append(entry)
        data["last_ids"]["FND"] = counter
        added.append((entry["fnd_id"], entry))
        counter += 1

    if not added:
        return added, skipped, pre_errors

    _doc, errors, _warns = vf.validate_raw(data, str(path), queue_path=path)
    # Only what THIS call introduced can reject it; a problem the queue
    # already had is reported, not blamed on the new entry.
    new_errors = [e for e in errors if e not in pre_errors]
    if new_errors:
        raise EntryRejected(new_errors)
    try:
        dump_findings(data, path)
    except OSError as e:
        raise QueueError(f"cannot write {path}: {e}")
    return added, skipped, pre_errors


# =============================================================================
# CLI
# =============================================================================

def _queue_path(args) -> Path:
    if getattr(args, "path", None):
        return Path(args.path)
    return resolve_project_root(getattr(args, "project_root", None)) / QUEUE_REL


def _reject(reason: str) -> int:
    print(f"[FAIL] not recorded - {reason}", file=sys.stderr)
    return 1


def _reject_all(problems: List[str]) -> int:
    """Every bad flag at once, so one more run records the finding."""
    if len(problems) == 1:
        return _reject(problems[0])
    print(f"[FAIL] not recorded - {len(problems)} flag(s) are wrong:", file=sys.stderr)
    for p in problems:
        print(f"  - {p}", file=sys.stderr)
    return 1


def kind_help(argv: "Optional[List[str]]") -> str:
    """The --kind enum, spelled out - but only when the call is an `add`.

    Reading the enum means importing the validator, which needs pydantic and
    exits 3 without it. `list`, `stats` and `--owed-by` need neither, and a
    --reconcile run reads the queue through `list`, so the import stays on the
    path that already required it.
    """
    generic = "One of the FINDINGS.schema.yaml kinds (`add --help` lists them)."
    if "add" not in (argv if argv is not None else sys.argv[1:]):
        return generic
    try:
        return "One of: " + ", ".join(k.value for k in validator_module().Kind) + "."
    except BaseException:
        return generic


def stage_help(argv: "Optional[List[str]]") -> str:
    """The --suspected-stage enum, spelled out - but only when the call is an
    `add` (kind_help says why the import stays on that path).

    Read from vf.Stage, never hand-typed: the literal here listed nine stages
    and went on listing nine after the enum gained `brief`, so the one flag
    that could record a walk ending outside the pipeline looked invalid to
    every agent composing the call from --help (ledger IMP-031; IMP-124 is the
    same fix for --kind).
    """
    generic = "Your GUESS at the owning stage (FINDINGS.schema.yaml lists them)."
    if "add" not in (argv if argv is not None else sys.argv[1:]):
        return generic
    try:
        stages = "|".join(s.value for s in validator_module().Stage)
        return f"Your GUESS at the owning stage ({stages})."
    except BaseException:
        return generic


def severity_help(argv: "Optional[List[str]]") -> str:
    """The --severity enum, spelled out - read from vf.Severity on an `add`
    only (kind_help says why), so a raiser composing the call from --help or
    from the rejection text needs no SKILL.md prose to learn the values."""
    generic = "How much the defect matters (FINDINGS.schema.yaml lists the values); omitted = unstamped."
    if "add" not in (argv if argv is not None else sys.argv[1:]):
        return generic
    try:
        values = "|".join(s.value for s in validator_module().Severity)
        return (f"How much the defect matters ({values}); optional - omitted reads as "
                f"{UNSTAMPED_SEVERITY}. integrity = data loss, security or a contradiction "
                f"between specs; behavioural = two builds would behave differently; "
                f"cosmetic = naming, residue, wording.")
    except BaseException:
        return generic


def _derive_raised_by() -> str:
    skill_dir = os.environ.get("CLAUDE_SKILL_DIR")
    return f"sdlc-{Path(skill_dir).name}" if skill_dir else "user"


def _session_id_for(root: Path, raised_by: str) -> Optional[str]:
    """Best-effort: the RAISER's own state file carries the session id."""
    if not raised_by.startswith("sdlc-"):
        return None
    skill = raised_by[len("sdlc-"):]
    state = root / STATE_REL_TMPL.format(skill=skill)
    if not state.is_file():
        return None
    try:
        doc = yaml_load(state.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    if isinstance(doc, dict) and doc.get("session_id"):
        return str(doc["session_id"])
    return None


def cmd_add(args) -> int:
    vf = validator_module()
    root = resolve_project_root(args.project_root)
    path = _queue_path(args)

    # Every bad flag in ONE rejection. Reporting them one per run cost a
    # round-trip each, on a call an agent composes from a SKILL.md template
    # that enumerates none of the enums (ledger IMP-124; IMP-026 is the same
    # fix in lessons.py).
    problems: List[str] = []
    raised_by = args.raised_by or _derive_raised_by()
    if not RAISED_BY_RE.match(raised_by):
        problems.append(f"--raised-by {raised_by!r} must be 'sdlc-<skill>' or 'user'.")
    kinds = [k.value for k in vf.Kind]
    if args.kind not in kinds:
        problems.append(f"--kind {args.kind!r} is not one of: {', '.join(kinds)}.")
    stages = [s.value for s in vf.Stage]
    stage = args.suspected_stage
    if stage is not None:
        if stage in vf.LEGACY_STAGE_ALIASES:
            print(f"  note: --suspected-stage '{stage}' is an old spelling; recording "
                  f"'{vf.LEGACY_STAGE_ALIASES[stage]}'.")
            stage = vf.LEGACY_STAGE_ALIASES[stage]
        if stage not in stages:
            problems.append(f"--suspected-stage {stage!r} is not one of: {', '.join(stages)}.")
    severities = [s.value for s in vf.Severity]
    severity = args.severity
    if severity is not None and severity not in severities:
        problems.append(f"--severity {severity!r} is not one of: {', '.join(severities)}.")
    summary = (args.summary or "").strip()
    if not summary:
        problems.append("--summary must not be empty.")
    evidence = [str(e) for e in (args.evidence or [])]
    if not 1 <= len(evidence) <= MAX_EVIDENCE:
        problems.append(f"evidence must be 1..{MAX_EVIDENCE} lines (got {len(evidence)}) - "
                        f"a finding nobody can judge is a rumour; a wall of text is one too.")
    for line in evidence:
        if len(line) > MAX_EVIDENCE_LEN:
            problems.append(f"an evidence line exceeds {MAX_EVIDENCE_LEN} chars - summarize, "
                            f"never paste whole artifacts.")
    for rel in args.related or []:
        if not FND_RE.match(rel):
            problems.append(f"--related {rel!r} is not an FND-NNN id.")
    if problems:
        return _reject_all(problems)

    surfaced: Dict[str, Any] = {}
    if args.qualified_task:
        surfaced["qualified_task"] = args.qualified_task
    if args.file:
        surfaced["file"] = args.file.replace("\\", "/")
    if args.symbol:
        surfaced["symbol"] = args.symbol
    if args.field_path:
        surfaced["field_path"] = args.field_path

    if not args.detected_by and vf.EXPECTED_COUNT_RE.search(summary):
        # Ledger IMP-104: the health check accepts a pinned count only from a
        # finding that names its check. Never blocks - the entry still records.
        print("  note: the summary pins expected_count but --detected-by is not set - the health "
              "check accepts a pinned count only from a finding that names its check "
              "(e.g. --detected-by data/validate_schema).")

    entry: Dict[str, Any] = {
        "fnd_id": None,   # minted by append_findings
        "raised_by": raised_by,
        "raised_at": _iso_utc_now(),
    }
    if args.detected_by:
        entry["detected_by"] = args.detected_by
    session_id = args.session_id or _session_id_for(root, raised_by)
    if session_id:
        entry["session_id"] = session_id
    if surfaced:
        entry["surfaced_at"] = surfaced
    entry["kind"] = args.kind
    if severity is not None:
        entry["severity"] = severity
    entry["summary"] = summary
    entry["evidence"] = evidence
    entry["suspected_stage"] = stage
    entry["suspected_source"] = args.suspected_source.replace("\\", "/") if args.suspected_source else None
    if args.related:
        entry["related"] = list(args.related)
    entry["status"] = "open"
    entry["resolution"] = None

    try:
        added, skipped, pre_errors = append_findings(
            path, [entry], allow_duplicate=args.allow_duplicate, tolerate_existing=True)
    except QueueError as e:
        print(f"[FAIL] {e}", file=sys.stderr)
        return 2
    except EntryRejected as e:
        print("[FAIL] not recorded - the entry would not validate against "
              "FINDINGS.schema.yaml:", file=sys.stderr)
        for p in e.problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    if skipped:
        _entry, dup, parked = skipped[0]
        if parked:
            print(f"[OK] not recorded - parked as {dup} (same detected_by and summary, set aside as "
                  f"latent). A re-sighting, not a new finding; pass --allow-duplicate if it really "
                  f"is a second defect.")
            return 0
        print(f"[OK] not recorded - duplicate of {dup} (same detected_by and summary, still open). "
              f"Pass --allow-duplicate if it really is a second defect.")
        return 0
    fnd_id, written = added[0]
    if pre_errors:
        print(f"WARNINGS (1) - the queue was already broken before this entry:")
        print(f"  - {path} fails its own validator ({len(pre_errors)} problem(s)), which "
              f"nothing here wrote. The finding above was recorded anyway; run "
              f"validate_findings.py and repair the queue, or /sdlc:repair cannot work "
              f"from it. First problem: {pre_errors[0]}")
    line = f"[OK] recorded {fnd_id} ({written['kind']}) - /sdlc:repair will localize it"
    if written.get("recurrence_of"):
        line += (f"  [repaired before as {written['recurrence_of']}; came back "
                 f"{written['recurrence']}x - re-invoke is the safer mode]")
    print(line)
    if written.get("resembles") and not written.get("recurrence_of"):
        print(f"  note: possible recurrence of {written['resembles']} (same symbol and kind, "
              f"different content) - not stamped; read its resolution before choosing a mode.")
    # Redraw the board of the project that owns this queue, not the cwd's: a
    # --path into another project would otherwise redraw the wrong board.
    _refresh_statusboard(_owner_root(path, root))
    return 0


def _load_for_read(path: Path, history: bool = False):
    """The live queue, or with `history` the queue plus its archive."""
    if not path.is_file() and not (history and bucket_files(path)):
        print(f"[OK] no findings queue at {path} - nothing recorded yet.")
        return None
    try:
        return load_all(path) if history else load_findings(path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"[FAIL] cannot parse {path}: {e}", file=sys.stderr)
        return 2


def _filter(findings: List[Dict[str, Any]], args) -> List[Dict[str, Any]]:
    out = []
    statuses = set(args.status or [])
    if args.open:
        statuses |= set(OPEN_STATUSES)
    for f in findings:
        if not isinstance(f, dict):
            continue
        if statuses and f.get("status") not in statuses:
            continue
        if args.stage:
            res = f.get("resolution") or {}
            located = res.get("located_stage") if isinstance(res, dict) else None
            if args.stage not in (f.get("suspected_stage"), located):
                continue
        if args.raised_by and f.get("raised_by") != args.raised_by:
            continue
        out.append(f)
    return out


def severity_label(f: Dict[str, Any]) -> str:
    """The row's severity as `list` prints it: the stamp, or `behavioural*`
    for a finding nobody stamped (consumers read it as behavioural)."""
    value = f.get("severity")
    return str(value) if value in SEVERITIES else UNSTAMPED_SEVERITY + "*"


def _print_owed(data: Dict[str, Any], artifact: str, as_json: bool) -> int:
    rows = owed_findings(data, artifact)
    label = f"docs/{_artifact_name(artifact)}"
    if as_json:
        print(json.dumps(rows, indent=2, ensure_ascii=False, default=str))
        return 0
    if not rows:
        print(f"[OK] no finding is waiting on {label} - nothing was handed off to this run.")
        return 0
    print(f"{len(rows)} finding(s) are waiting on {label} - this run is the re-invocation "
          f"they owe. Read them as the reason for the change, not as a reason to stop:")
    for r in rows:
        print(f"  {str(r['fnd_id']):<8} located={r.get('located_stage') or '-'}  "
              f"{str(r.get('summary') or '')[:110]}")
        if r.get("fix"):
            print(f"           fix: {str(r['fix'])[:160]}")
        for h in r["handoff"]:
            # basis: measured = read from the artifacts it names; inferred (or
            # unstated) = verify against the cited artifact before offering it.
            print(f"           handoff {h.get('key') or '(whole file)'} [{h.get('basis') or 'unstated'}]: "
                  f"{h['note'][:220]}")
            if h.get("retired"):
                # The literal token(s), not an authored consumer list (IMP-193) -
                # the reconcile sweeps its own artifact family for these itself.
                print(f"                    retired: {', '.join(h['retired'])}")
    return 0


def cmd_list(args) -> int:
    path = _queue_path(args)
    if args.as_json and not path.is_file():
        print("[]")   # machine readers get JSON even when nothing was recorded yet
        return 0
    # an id or `--status resolved` asks for history; every other listing is of live work
    data = _load_for_read(path, history=bool(args.ids) or "resolved" in (args.status or []))
    if data is None:
        return 0
    if data == 2:
        return 2
    if args.owed_by:
        return _print_owed(data, args.owed_by, args.as_json)
    rows = _filter(data.get("findings") or [], args)
    wanted = {str(i).strip().upper() for i in (getattr(args, "ids", None) or [])}
    if wanted:
        rows = [r for r in rows if str(r.get("fnd_id") or "").upper() in wanted]
    if args.as_json:
        print(json.dumps(rows, indent=2, ensure_ascii=False, default=str))
        return 0
    if not rows:
        print(f"[OK] {path}: no finding matches the filter "
              f"({len(data.get('findings') or [])} recorded).")
        return 0
    print(f"{len(rows)} finding(s) in {path}:")
    counts = {s: 0 for s in SEVERITIES}
    for f in rows:
        counts[severity_label(f).rstrip("*")] += 1
    print("severity: " + ", ".join(f"{s} {counts[s]}" for s in SEVERITIES))
    for f in rows:
        sa = f.get("surfaced_at") or {}
        where = ""
        if isinstance(sa, dict):
            where = sa.get("qualified_task") or sa.get("symbol") or sa.get("file") or ""
        res = f.get("resolution") or {}
        located = res.get("located_stage") if isinstance(res, dict) else None
        stage = f"suspected={f.get('suspected_stage') or '-'}"
        if located:
            stage += f" located={located}"
        rec = f" (came back: {f.get('recurrence_of')})" if f.get("recurrence_of") else ""
        if isinstance(res, dict) and res.get("park_reason"):
            rec += f" [parked: {res['park_reason']}]"
        print(f"  {f.get('fnd_id'):<8} {str(f.get('status')):<9} {severity_label(f):<12} "
              f"{str(f.get('kind')):<26} {str(f.get('raised_by')):<12} {stage:<28} {where}")
        print(f"           {str(f.get('summary') or '')[:110]}{rec}")
    return 0


# =============================================================================
# plan - the open set, grouped into aggregates and ordered into stage-waves.
#
# A repair run used to assert its open set once and then work whatever its
# context window still held: one consumer project's runs went from twelve
# findings to one while twenty waited. The plan is the table the session's
# ONE gate shows, and the order its fix workers run in. Two inputs:
#   * the queue alone (provisional): clusters by the fields a finding already
#     carries - the same surfaced symbol, `related`, `recurrence_of`, the same
#     surfaced file - ordered by the stage the finding suspects (or, for a
#     triaged one, the stage its walk located);
#   * --from <dir> of localize reports (exact): the groups are the write
#     sets that share an artifact, joined transitively and directory-aware;
#     a group over PLAN_CAP is cut into aggregates that keep the findings a
#     localizer said to decide together (`decide_with`) in one, and pack by
#     the symbols they locate; ordered by the pipeline stage of the located
#     artifact, upstream first.
# =============================================================================

# Copied from setup/docs_index.py (_PIPELINE / _STAGE_OF): this script cannot
# import setup's module from a consumer install, the way the validators copy
# the WRN block rather than import it. Keep the two in step by hand.
PIPELINE = ("prd", "ux", "design", "data", "api", "arch", "test", "task", "code")
STAGE_OF_STEM = {"PRD": "prd", "UX": "ux", "DESIGN": "design", "DATA-MODEL": "data",
                 "API": "api", "ARCH": "arch", "TEST-STRATEGY": "test", "TASKS": "task",
                 "CODE-MANIFEST": "code"}
PLAN_CAP = 5   # findings per aggregate: a worker's context, not a policy


def artifact_stage(path: Any) -> Optional[str]:
    """'docs/ARCH__x.yaml' -> 'arch'; None for a path no stage owns."""
    name = _artifact_name(path)
    stem = name.split(".", 1)[0].split("__", 1)[0]
    return STAGE_OF_STEM.get(stem)


def stage_rank(stage_or_path: Any) -> int:
    """Pipeline position: `brief` (a hand-written upstream) is 0, an unknown
    stage sorts last, a docs/ path ranks as its owning stage."""
    s = str(stage_or_path or "")
    if s == "brief":
        return 0
    if s in PIPELINE:
        return PIPELINE.index(s) + 1
    stage = artifact_stage(s)
    return PIPELINE.index(stage) + 1 if stage else len(PIPELINE) + 1


def finding_stage(f: Dict[str, Any]) -> Optional[str]:
    res = f.get("resolution") or {}
    if isinstance(res, dict) and res.get("located_stage"):
        return str(res["located_stage"])
    return str(f["suspected_stage"]) if f.get("suspected_stage") else None


def _norm_docs(path: Any) -> Tuple[str, bool]:
    """('docs/<name>', is_directory) - a trailing slash or a bare directory
    name is a directory entry, which contains every path beneath it."""
    raw = str(path or "").replace("\\", "/").strip()
    is_dir = raw.endswith("/") or raw in ("docs", ".")
    raw = raw.rstrip("/")
    if raw in ("docs", "."):
        return "docs", True
    if "/" in raw:
        raw = raw.rsplit("/", 1)[1] if raw.startswith("docs/") and raw.count("/") == 1 else raw
    return (raw if raw.startswith("docs/") else f"docs/{raw}"), is_dir


def _overlap(a: Tuple[str, bool], b: Tuple[str, bool]) -> bool:
    if a[0] == b[0]:
        return True
    if a[1] and b[0].startswith(a[0] + "/"):
        return True
    if b[1] and a[0].startswith(b[0] + "/"):
        return True
    return False


def union_find(items: List[str], edges: List[Tuple[str, str, str]]) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
    """(parent map, {root: [why, ...]}) over `items`; an edge is (a, b, why)."""
    parent = {i: i for i in items}
    why: Dict[str, List[str]] = {i: [] for i in items}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, reason in edges:
        if a not in parent or b not in parent:
            continue
        ra, rb = find(a), find(b)
        if ra == rb:
            continue
        keep, drop = sorted((ra, rb), key=_fnd_num)
        parent[drop] = keep
        why[keep] = why[keep] + why[drop] + [reason]
        why[drop] = []
    roots = {i: find(i) for i in items}
    return roots, {r: why[r] for r in set(roots.values())}


def _fnd_num(fnd_id: Any) -> int:
    try:
        return int(str(fnd_id).split("-")[1])
    except (IndexError, ValueError):
        return 10 ** 9


def _closable_from_doctor(path: Optional[str]) -> List[str]:
    """The ids the doctor's --provenance JSON says can be marked resolved."""
    if not path:
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    hints = ((data.get("provenance") or {}).get("resolvable")) if isinstance(data, dict) else None
    out = []
    for h in hints or []:
        m = re.match(r"\s*(FND-\d{3,})", str(h))
        if m:
            out.append(m.group(1))
    return out


def provisional_plan(data: Dict[str, Any], closable: List[str]) -> Dict[str, Any]:
    """The plan from queue fields alone - exact after wave 1 (`--from`)."""
    open_set = [f for f in (data.get("findings") or [])
                if isinstance(f, dict) and f.get("status") in OPEN_STATUSES]
    by_id = {str(f.get("fnd_id")): f for f in open_set}
    ids = sorted(by_id, key=_fnd_num)
    owed, candidates = [], []
    for fid in ids:
        f = by_id[fid]
        res = f.get("resolution") or {}
        if f.get("status") == "triaged" and isinstance(res, dict) and res.get("mode") == "re-invoke":
            if fid not in closable:
                owed.append({"fnd": fid, "downstream_rerun": list(res.get("downstream_rerun") or [])})
            continue
        candidates.append(fid)
    edges: List[Tuple[str, str, str]] = []
    anchors: Dict[str, List[str]] = {}
    files: Dict[str, List[str]] = {}
    for fid in candidates:
        f = by_id[fid]
        a = _anchor(f)
        if a:
            anchors.setdefault(a, []).append(fid)
        sa = f.get("surfaced_at") or {}
        if isinstance(sa, dict) and sa.get("file"):
            files.setdefault(_norm_docs(sa["file"])[0], []).append(fid)
        for rel in f.get("related") or []:
            if str(rel) in by_id and str(rel) in candidates:
                edges.append((fid, str(rel), f"{fid} is related to {rel}"))
        rec = f.get("recurrence_of")
        if rec and str(rec) in candidates:
            edges.append((fid, str(rec), f"{fid} recurs {rec}"))
    for a, group in anchors.items():
        for other in group[1:]:
            edges.append((group[0], other, f"same symbol {a}"))
    for path, group in files.items():
        for other in group[1:]:
            edges.append((group[0], other, f"surfaced in {path}"))
    roots, why = union_find(candidates, edges)
    groups: Dict[str, List[str]] = {}
    for fid in candidates:
        groups.setdefault(roots[fid], []).append(fid)
    aggregates = []
    for root, members in groups.items():
        members = sorted(members, key=_fnd_num)
        stages = [finding_stage(by_id[m]) for m in members]
        rank = min((stage_rank(s) for s in stages if s), default=len(PIPELINE) + 1)
        aggregates.append({"findings": members, "located": [], "write_set": [],
                           "modes": {m: "?" for m in members}, "decisions": [],
                           "possible_duplicates": [],
                           "rank": rank, "stage": _stage_name(rank),
                           "merged_because": why.get(root, [])})
    return _assemble("queue", closable, [], owed, aggregates, [])


def load_localize_reports(directory: Path) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    reports: Dict[str, Dict[str, Any]] = {}
    problems: List[str] = []
    for path in sorted(directory.glob("*.yaml")):
        try:
            doc = yaml_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as e:
            problems.append(f"{path.name}: unreadable ({e})")
            continue
        if not isinstance(doc, dict) or not FND_RE.match(str(doc.get("fnd_id") or "")):
            problems.append(f"{path.name}: no fnd_id - not a localize report")
            continue
        if not doc.get("located_stage") and not doc.get("located"):
            problems.append(f"{path.name}: names no located stage or artifact")
            continue
        reports[str(doc["fnd_id"])] = doc
    return reports, problems


def write_set(report: Dict[str, Any]) -> List[Tuple[str, bool]]:
    out: List[Tuple[str, bool]] = []
    for loc in report.get("located") or []:
        if isinstance(loc, dict) and loc.get("artifact"):
            out.append(_norm_docs(loc["artifact"]))
    for p in report.get("write_set") or []:
        out.append(_norm_docs(p))
    seen: set = set()
    uniq = []
    for item in out:
        if item not in seen:
            seen.add(item)
            uniq.append(item)
    return uniq


def _located_paths(report: Dict[str, Any]) -> List[str]:
    return [_norm_docs(loc["artifact"])[0] for loc in (report.get("located") or [])
            if isinstance(loc, dict) and loc.get("artifact")]


def _stage_name(rank: int) -> str:
    if rank == 0:
        return "brief"
    if 1 <= rank <= len(PIPELINE):
        return PIPELINE[rank - 1]
    return "unknown"


def _decide_links(reports: Dict[str, Dict[str, Any]], kept: List[str]) -> List[Tuple[str, str, str]]:
    """(declaring finding, linked finding, why) for every `decide_with` pair the
    localizers asserted. A report that names a finding it shares a decision or an
    edit with lists it under `decide_with: [FND-NNN]`. Anything else - a value
    that is not a list, an id that is not a kept finding in this plan, the
    finding itself - is no link. One link per pair, ordered by the pair's ids."""
    keep = set(kept)
    seen: Dict[Tuple[str, str], Tuple[str, str]] = {}
    for fid in kept:
        raw = reports[fid].get("decide_with")
        if not isinstance(raw, list):
            continue
        for other in raw:
            other = other.strip().upper() if isinstance(other, str) else ""
            if other in keep and other != fid:
                pair = tuple(sorted((fid, other), key=_fnd_num))
                seen.setdefault(pair, (fid, other))
    return [(a, b, f"{a} decides with {b}")
            for _pair, (a, b) in sorted(seen.items(), key=lambda kv: (_fnd_num(kv[0][0]), _fnd_num(kv[0][1])))]


def aggregates_from_reports(reports: Dict[str, Dict[str, Any]], closable: List[str],
                            kinds: Optional[Dict[str, str]] = None
                            ) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]], List[Dict[str, str]]]:
    """(aggregates, duplicates, unhonored_links): union-find over write sets,
    plus a `decide_with` link as an edge. Only a report's own `duplicate_of`
    (the localizer's judgment) folds a finding away. Two reports on one located
    symbol WITH THE SAME KIND are never inferred to be one defect - a coarse
    kind on a busy symbol names two defects as easily as one, and a false fold
    silently drops a finding - so the later id stays, flagged in its
    aggregate's `possible_duplicates` (the fix worker checks it after the
    earlier fix). A group over PLAN_CAP is cut by located stage, then packed by
    the symbols its findings locate; a flagged pair and a linked unit (up to
    PLAN_CAP + 1) are never cut. A link a bigger set cannot keep is listed as
    unhonored."""
    kinds = kinds or {}
    ids = sorted((i for i in reports if i not in closable), key=_fnd_num)
    duplicates: List[Dict[str, str]] = []
    possible: List[Dict[str, str]] = []
    by_symbol: Dict[str, str] = {}
    kept: List[str] = []
    for fid in ids:
        rep = reports[fid]
        dup = rep.get("duplicate_of")
        if dup and str(dup) in reports and str(dup) != fid:
            duplicates.append({"fnd": fid, "of": str(dup), "why": "the worker found the same defect"})
            continue
        key = None
        for loc in rep.get("located") or []:
            if isinstance(loc, dict) and loc.get("symbol"):
                key = f"{_norm_docs(loc.get('artifact'))[0]}#{loc['symbol']}#{kinds.get(fid) or rep.get('kind') or ''}"
                break
        if key and key in by_symbol:
            possible.append({"fnd": fid, "of": by_symbol[key],
                             "why": f"same symbol {key.split('#')[1]}, same kind"})
        elif key:
            by_symbol[key] = fid
        kept.append(fid)
    sets = {fid: write_set(reports[fid]) for fid in kept}
    links = _decide_links(reports, kept)
    edges: List[Tuple[str, str, str]] = []
    for i, a in enumerate(kept):
        for b in kept[i + 1:]:
            shared = [x[0] for x in sets[a] for y in sets[b] if _overlap(x, y)]
            if shared:
                edges.append((a, b, f"{a} and {b} both write {shared[0]}"))
    edges += links
    roots, why = union_find(kept, edges)
    groups: Dict[str, List[str]] = {}
    for fid in kept:
        groups.setdefault(roots[fid], []).append(fid)
    aggregates: List[Dict[str, Any]] = []
    unhonored: List[Dict[str, str]] = []
    for root, members in groups.items():
        members = sorted(members, key=_fnd_num)
        parts = _split(members, reports, [(d["of"], d["fnd"]) for d in possible],
                       [l for l in links if l[0] in members])
        where = {m: i for i, part in enumerate(parts) for m in part}
        for a, b, reason in links:
            if a in where and b in where and where[a] != where[b]:
                unhonored.append({"fnd": a, "with": b,
                                  "why": f"{reason}, but the linked set would hold more than "
                                         f"{PLAN_CAP + 1} findings"})
        for index, part in enumerate(parts):
            located = sorted({p for m in part for p in _located_paths(reports[m])})
            ws = sorted({p[0] for m in part for p in sets[m]})
            rank = min((_report_rank(reports[m]) for m in part), default=len(PIPELINE) + 1)
            mine = [{"fnd": a, "with": b, "why": reason} for a, b, reason in links
                    if a in part and b in part]
            if len(parts) == 1:
                because = [w for w in why.get(root, []) if w not in {l["why"] for l in mine}]
            else:
                because = [f"part {index + 1} of {len(parts)} of a {len(members)}-finding group "
                           f"(shared write set)"]
            aggregates.append({"findings": part, "located": located, "write_set": ws,
                               "modes": {m: str(reports[m].get("proposed_mode") or "?") for m in part},
                               "decisions": _decisions(part, reports, mine),
                               "rank": rank, "stage": _stage_name(rank),
                               "possible_duplicates": [d for d in possible if d["fnd"] in part],
                               "linked": mine, "merged_because": because,
                               # the parts of one split group hold the same artifacts, so
                               # they run one after another - never side by side
                               "chain": root if len(parts) > 1 else None, "chain_index": index})
    return aggregates, duplicates, unhonored


def _decisions(part: List[str], reports: Dict[str, Dict[str, Any]],
               mine: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """The decisions an aggregate needs. Findings joined by a `decide_with`
    link are decided together, so their entries become one - `fnd` a list, the
    first entry's question - and the gate asks it once."""
    head = {m: m for m in part}

    def find(x: str) -> str:
        while head[x] != x:
            x = head[x]
        return x

    for l in mine:
        head[find(l["with"])] = find(l["fnd"])
    entries: Dict[str, Dict[str, Any]] = {}
    for m in part:
        md = reports[m].get("missing_decision")
        if not (isinstance(md, dict) and md.get("question")):
            continue
        group = find(m)
        if group in entries:
            first = entries[group]
            first["fnd"] = (first["fnd"] if isinstance(first["fnd"], list) else [first["fnd"]]) + [m]
        else:
            entries[group] = {"fnd": m, **{k: v for k, v in md.items() if k in ("question", "proposal", "basis")}}
    return sorted(entries.values(), key=lambda d: _fnd_num(d["fnd"][0] if isinstance(d["fnd"], list) else d["fnd"]))


def _report_rank(report: Dict[str, Any]) -> int:
    """One report's pipeline rank: its located_stage, else the most upstream of
    ITS OWN located artifacts, else last. The aggregate rank and the split into
    stage parts both use it - two ranks for one report put a chain's order and
    the rank order in contradiction."""
    if report.get("located_stage"):
        return stage_rank(report["located_stage"])
    own = [stage_rank(p) for p in _located_paths(report)]
    return min(own) if own else len(PIPELINE) + 1


def _features(report: Dict[str, Any]) -> set:
    """What a report locates: each artifact, and each symbol within it. A
    shared symbol counts for more than a shared artifact, as it should."""
    out: set = set()
    for loc in report.get("located") or []:
        if isinstance(loc, dict) and loc.get("artifact"):
            art = _norm_docs(loc["artifact"])[0]
            out.add(("artifact", art))
            if loc.get("symbol"):
                out.add(("symbol", art, str(loc["symbol"])))
    return out


def _split(members: List[str], reports: Dict[str, Dict[str, Any]],
           linked: Optional[List[Tuple[str, str]]] = None,
           decide: Optional[List[Tuple[str, str, str]]] = None) -> List[List[str]]:
    """Parts of at most PLAN_CAP, one located stage at a time. A `linked` pair
    (a possible duplicate) is one unit: it lands in one part, the earlier id
    first, even when that part runs past the cap. A `decide` link joins units
    too, but only while the unit stays within PLAN_CAP + 1: the link that would
    grow it past that is not honoured (the caller reports it). Within a stage a
    part is a seed - the unit that overlaps the others most in located symbols
    and artifacts - grown by the units that overlap the seed most; FND number
    only breaks a tie."""
    if len(members) <= PLAN_CAP:
        return [members]
    head = {m: m for m in members}
    size = {m: 1 for m in members}

    def find(x: str) -> str:
        while head[x] != x:
            x = head[x]
        return x

    def join(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            head[rb] = ra
            size[ra] += size[rb]

    for a, b in linked or []:
        if a in head and b in head:
            join(a, b)
    for a, b, _why in decide or []:
        if a in head and b in head and find(a) != find(b) and size[find(a)] + size[find(b)] <= PLAN_CAP + 1:
            join(a, b)
    units: Dict[str, List[str]] = {}
    for m in members:
        units.setdefault(find(m), []).append(m)
    by_stage: Dict[int, List[List[str]]] = {}
    for unit in units.values():
        by_stage.setdefault(min(_report_rank(reports[m]) for m in unit), []).append(unit)
    feats = {m: _features(reports[m]) for m in members}
    parts: List[List[str]] = []
    for rank in sorted(by_stage):
        bucket = sorted(by_stage[rank], key=lambda u: _fnd_num(u[0]))
        fs = [set().union(*(feats[m] for m in u)) for u in bucket]
        todo = set(range(len(bucket)))
        made: List[List[str]] = []
        while todo:
            seed = min(todo, key=lambda i: (-sum(len(fs[i] & fs[j]) for j in todo if j != i), i))
            todo.discard(seed)
            cur = list(bucket[seed])
            for j in sorted(todo, key=lambda j: (-len(fs[seed] & fs[j]), j)):
                if len(cur) + len(bucket[j]) > PLAN_CAP:
                    break
                cur += bucket[j]
                todo.discard(j)
            made.append(sorted(cur, key=_fnd_num))
        parts += sorted(made, key=lambda p: _fnd_num(p[0]))
    return parts


def order_waves(aggregates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Waves of equal effective rank, upstream first. An aggregate whose located
    artifact is downstream of another aggregate's write set waits for it even
    when the two are disjoint - a downstream stamp must see final upstream
    bytes. Stable tie-break: the lowest finding id.

    A located list that spans several stages can put two aggregates each
    downstream of the other's write set (a mutual wait). Inside such a cycle
    the aggregate that sorts first on (rank, chain position, lowest id) goes
    first: the edges that point the other way are dropped, only inside the
    cycle, so every input without a mutual wait orders exactly as before. A
    chain edge (the parts of one split group) is never dropped - it already
    agrees with that sort."""
    aggs = sorted(aggregates, key=lambda a: (a["rank"], _fnd_num(a["findings"][0])))
    size = len(aggs)
    max_loc = [max((stage_rank(p) for p in a["located"]), default=-1) for a in aggs]
    min_ws = [min((stage_rank(p) for p in a["write_set"]), default=len(PIPELINE) + 2) for a in aggs]

    def sort_key(i: int) -> Tuple[int, int, int]:
        return (aggs[i]["rank"], aggs[i].get("chain_index", 0), _fnd_num(aggs[i]["findings"][0]))

    # waits[i] = {j: is_chain_edge} - aggs[i] runs after aggs[j]
    waits: List[Dict[int, bool]] = [dict() for _ in range(size)]
    for i, a in enumerate(aggs):
        for j, b in enumerate(aggs):
            if i == j:
                continue
            if max_loc[i] > min_ws[j]:
                waits[i][j] = False
            if a.get("chain") and a.get("chain") == b.get("chain") \
                    and a.get("chain_index", 0) > b.get("chain_index", 0):
                waits[i][j] = True
    reach: List[set] = []
    for i in range(size):
        seen: set = set()
        todo = list(waits[i])
        while todo:
            j = todo.pop()
            if j not in seen:
                seen.add(j)
                todo.extend(waits[j])
        reach.append(seen)
    for i in range(size):
        for j in list(waits[i]):
            mutual = j in reach[i] and i in reach[j]
            if mutual and not waits[i][j] and not sort_key(j) < sort_key(i):
                del waits[i][j]
    effective = [a["rank"] for a in aggs]
    for _ in range(size + 1):    # the edges are acyclic now, so size passes settle it
        changed = False
        for i in range(size):
            for j in waits[i]:
                if effective[i] <= effective[j]:
                    effective[i] = effective[j] + 1
                    changed = True
        if not changed:
            break
    else:
        raise RuntimeError("order_waves: the wave order did not settle after removing mutual waits")
    waves: Dict[int, List[Dict[str, Any]]] = {}
    for i, a in enumerate(aggs):
        waves.setdefault(effective[i], []).append(a)
    out = []
    for n, rank in enumerate(sorted(waves), start=1):
        members = sorted(waves[rank], key=lambda a: (a["rank"], _fnd_num(a["findings"][0])))
        for k, a in enumerate(members):
            a["id"] = f"A{sum(len(waves[r]) for r in sorted(waves) if r < rank) + k + 1}"
        out.append({"wave": n, "stage": _stage_name(min(a["rank"] for a in members)),
                    "aggregates": members})
    return out


def _assemble(source: str, closable: List[str], duplicates: List[Dict[str, str]],
              owed: List[Dict[str, Any]], aggregates: List[Dict[str, Any]],
              unplaced: List[Dict[str, str]], unhonored: Optional[List[Dict[str, str]]] = None,
              skipped: Optional[List[str]] = None) -> Dict[str, Any]:
    waves = order_waves(aggregates)
    # the most aggregates any one stage-wave holds: how wide a fix wave COULD
    # run. Fixes run one at a time (orchestration.md, "Choosing N"); this is
    # the measurement, copied into the run's metrics, never a dispatch width.
    width = max((len(w["aggregates"]) for w in waves), default=0)
    return {"source": source, "planned_at": _iso_utc_now(), "close_first": sorted(closable, key=_fnd_num),
            "duplicates": duplicates, "owed": owed, "waves": waves,
            "max_wave_width": width, "unplaced": unplaced,
            "unhonored_links": unhonored or [], "skipped_reports": skipped or []}


def render_plan(plan: Dict[str, Any]) -> str:
    n_agg = sum(len(w["aggregates"]) for w in plan["waves"])
    n_open = (len(plan["close_first"]) + len(plan["duplicates"]) + len(plan["owed"])
              + len(plan["unplaced"]) + sum(len(a["findings"]) for w in plan["waves"] for a in w["aggregates"]))
    tag = "from: localize reports" if plan["source"] == "localize" else \
        "provisional: from queue fields - exact after wave 1"
    lines = [f"Repair plan - {n_open} open finding(s): {len(plan['close_first'])} close first, "
             f"{n_agg} aggregate(s) in {len(plan['waves'])} stage-wave(s), "
             f"{len(plan['duplicates'])} duplicate(s)  [{tag}]"]
    for fid in plan["close_first"]:
        lines.append(f"CLOSE FIRST  {fid}  every artifact its re-runs rewrite was rebuilt after the fix")
    for w in plan["waves"]:
        lines.append(f"WAVE {w['wave']} - {w['stage']}")
        for a in w["aggregates"]:
            where = ", ".join(a["located"]) if a["located"] else "(located after wave 1)"
            extra = len(a["write_set"]) - len(a["located"])
            if extra > 0:
                where += f" + {extra} downstream"
            asked = {m for d in a["decisions"] for m in (d["fnd"] if isinstance(d["fnd"], list) else [d["fnd"]])}
            modes = ", ".join(a["modes"][m] + ("*" if m in asked else "") for m in a["findings"])
            lines.append(f"  {a['id']:<4} {', '.join(a['findings']):<34} {where:<48} {modes}")
            for d in a["decisions"]:
                who = ", ".join(d["fnd"]) + " need" if isinstance(d["fnd"], list) else f"{d['fnd']} needs"
                lines.append(f"       * {who} one decision: {d.get('question')} - proposal: {d.get('proposal')}")
            for why in a["merged_because"]:
                lines.append(f"       ({why})")
            for l in a.get("linked") or []:
                lines.append(f"       ({l['why']}; planned together)")
            for d in a.get("possible_duplicates") or []:
                lines.append(f"       ({d['fnd']} may be {d['of']} - {d['why']}; kept apart, "
                             f"checked after {d['of']}'s fix)")
    for u in plan.get("unhonored_links") or []:
        lines.append(f"UNHONORED  {u['fnd']} with {u['with']}  {u['why']}; planned in separate aggregates")
    for d in plan["duplicates"]:
        lines.append(f"DUPLICATE  {d['fnd']} = {d['of']} ({d['why']})")
    if plan["owed"]:
        for o in plan["owed"]:
            first = o["downstream_rerun"][0] if o["downstream_rerun"] else "(no command recorded)"
            lines.append(f"Handed off already  {o['fnd']}  first: {first}")
    else:
        lines.append("Handed off already: none")
    for u in plan["unplaced"]:
        lines.append(f"UNPLACED  {u['fnd']}  {u['why']}")
    if plan.get("skipped_reports"):
        shown = ", ".join(plan["skipped_reports"][:8]) + (", ..." if len(plan["skipped_reports"]) > 8 else "")
        lines.append(f"Skipped {len(plan['skipped_reports'])} localize report(s): the finding is no longer "
                     f"open or triaged ({shown})")
    if plan["waves"]:
        lines.append("NEXT: answer the plan gate; each stage-wave starts after the previous one drains.")
    elif n_open:
        lines.append("NEXT: nothing to dispatch - close the close-first findings and record the owed ones.")
    else:
        lines.append("NEXT: nothing open - the queue is clean.")
    return "\n".join(lines)


def cmd_plan(args) -> int:
    path = _queue_path(args)
    data = _load_for_read(path)
    if data is None:
        data = empty_queue()
    if data == 2:
        return 2
    closable = list(args.close_first or []) + _closable_from_doctor(args.doctor_json)
    if args.from_dir:
        directory = Path(args.from_dir)
        if not directory.is_dir():
            print(f"[FAIL] cannot plan - {directory} is not a directory of localize reports.",
                  file=sys.stderr)
            return 2
        reports, problems = load_localize_reports(directory)
        if problems:
            print(f"[FAIL] {len(problems)} localize report(s) cannot be read - re-dispatch those "
                  f"findings before planning:")
            for p in problems:
                print(f"  - {p}")
            return 1
        try:
            history = load_all(path)["findings"]   # an archived finding is not open work
        except (OSError, yaml.YAMLError, ValueError) as e:
            print(f"[FAIL] cannot plan - the findings archive cannot be read: {e}", file=sys.stderr)
            return 2
        status_of = {str(f.get("fnd_id")): f.get("status") for f in history if isinstance(f, dict)}
        skipped = sorted((i for i in reports if i in status_of and status_of[i] not in OPEN_STATUSES),
                         key=_fnd_num)
        for i in skipped:
            del reports[i]
        open_ids = [str(f.get("fnd_id")) for f in (data.get("findings") or [])
                    if isinstance(f, dict) and f.get("status") in OPEN_STATUSES]
        owed = []
        unplaced = []
        for fid in sorted(open_ids, key=_fnd_num):
            f = next(x for x in data["findings"] if str(x.get("fnd_id")) == fid)
            res = f.get("resolution") or {}
            if fid in reports or fid in closable:
                continue
            if f.get("status") == "triaged" and isinstance(res, dict) and res.get("mode") == "re-invoke":
                owed.append({"fnd": fid, "downstream_rerun": list(res.get("downstream_rerun") or [])})
            else:
                unplaced.append({"fnd": fid, "why": "no localize report"})
        kinds = {str(f.get("fnd_id")): str(f.get("kind") or "") for f in (data.get("findings") or [])
                 if isinstance(f, dict)}
        aggregates, duplicates, unhonored = aggregates_from_reports(reports, closable, kinds)
        plan = _assemble("localize", [c for c in closable if c in open_ids or c in reports],
                         duplicates, owed, aggregates, unplaced, unhonored, skipped)
    else:
        plan = provisional_plan(data, closable)
    if args.as_json:
        print(json.dumps(plan, indent=2, ensure_ascii=False, default=str))
    else:
        print(render_plan(plan))
    return 0


# =============================================================================
# cluster - the findings still to localize, grouped by what they share.
#
# Phase 2 used to send one read-only worker to every such finding, and
# findings that cluster on the same few work units each paid the same cold read
# of the same 40-60k-character slices. A cluster is a READING convenience: one
# worker walks its members together and still writes one report per finding.
# Seed-and-grow, deliberately not transitive: connected components over shared
# tokens put 256 of one consumer run's 266 findings into a single component,
# because identifier tokens chain (A shares with B, B with C ...). So a cluster
# is the seed plus the findings that share tokens with THE SEED, never with a
# member's member.
# =============================================================================

CLUSTER_CAP = 6   # findings per localize worker: a context bound, not a policy
SHARED_TOKENS_SHOWN = 8
# Identifier tokens: CamelCase, snake_case and the requirement/task id families.
CLUSTER_IDENT_RE = re.compile(
    r"\b(?:[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*|[a-z0-9]+_[a-z0-9_]+|(?:FR|NFR|TSK|TST|OPR|WKF)-[A-Z0-9-]+)\b")


# The artifact schemas' own field names. A finding quotes them to say WHERE its
# defect sits (`work_unit`, `interface_contract`), never WHAT it is, so two
# findings sharing only these are no closer than two in one artifact. Pinned by
# hand: this script cannot import the validators from a consumer install, and
# findings_selftest holds every entry to a name some schema carries.
FIELD_VOCABULARY = frozenset({
    "work_unit", "work_units", "interface_contract", "family_contract", "work_unit_family_contracts",
    "test_spec", "touches_entities", "touches_operations", "implements",
    "implements_requirements", "targets_work_units", "target_files", "target_symbol", "summary",
    "inputs", "output", "raises", "signature", "description", "acceptance", "acceptance_criteria",
    "satisfies_acceptance", "traces_data_entities", "operation_contract", "entity_slice",
    "design_spec", "config_keys", "unit_kind", "unit_summary", "depends_on", "component_ref",
    "failure_modes", "validation_rules", "exit_codes", "exit_conditions", "field_path"})


def finding_tokens(f: Dict[str, Any]) -> set:
    """The identifier tokens of a finding: its summary, its evidence and the
    places it surfaced at (symbol, task, file, field path), minus the artifact
    field names (FIELD_VOCABULARY)."""
    parts = [str(f.get("summary") or "")] + [str(e) for e in (f.get("evidence") or [])]
    sa = f.get("surfaced_at")
    if isinstance(sa, dict):
        parts += [str(v) for v in sa.values() if v]
    return set(CLUSTER_IDENT_RE.findall(" ".join(parts))) - FIELD_VOCABULARY


def _to_localize(f: Dict[str, Any]) -> bool:
    if f.get("status") not in OPEN_STATUSES:
        return False
    res = f.get("resolution")
    return not (isinstance(res, dict) and res.get("located_stage"))


def cluster_findings(data: Dict[str, Any], cap: int = CLUSTER_CAP) -> List[Dict[str, Any]]:
    """[{id, members, shared_tokens}] for the open/triaged findings that carry no
    located_stage. The seed is the unclustered finding with the most token
    overlap with the other unclustered findings (ties: the lower FND number);
    it grows by up to cap-1 members ranked by overlap WITH THE SEED
    (descending; the lower FND number breaks ties), each sharing at least one
    token. Repeat until none remain; a finding that shares nothing is alone."""
    pool = {str(f.get("fnd_id")): f for f in (data.get("findings") or [])
            if isinstance(f, dict) and FND_RE.match(str(f.get("fnd_id") or "")) and _to_localize(f)}
    toks = {fid: finding_tokens(f) for fid, f in pool.items()}
    by_token: Dict[str, List[str]] = {}
    for fid, ts in toks.items():
        for tok in ts:
            by_token.setdefault(tok, []).append(fid)
    overlap: Dict[str, Dict[str, int]] = {fid: {} for fid in pool}
    for members in by_token.values():
        for a in members:
            for b in members:
                if a != b and b not in overlap[a]:
                    overlap[a][b] = len(toks[a] & toks[b])
    remaining = set(pool)
    score = {fid: sum(overlap[fid].values()) for fid in pool}
    out: List[Dict[str, Any]] = []
    while remaining:
        seed = min(remaining, key=lambda i: (-score[i], _fnd_num(i)))
        ranked = sorted((j for j in overlap[seed] if j in remaining),
                        key=lambda j: (-overlap[seed][j], _fnd_num(j)))
        members = [seed] + ranked[:max(cap - 1, 0)]
        shared: List[str] = []
        if len(members) > 1:
            counted = [(sum(1 for m in members if tok in toks[m]), tok) for tok in toks[seed]]
            shared = [tok for n, tok in sorted(counted, key=lambda c: (-c[0], c[1])) if n > 1][:SHARED_TOKENS_SHOWN]
        for m in members:
            remaining.discard(m)
        for m in members:
            for o, n in overlap[m].items():
                if o in remaining:
                    score[o] -= n
        out.append({"id": f"C{len(out) + 1}", "members": sorted(members, key=_fnd_num),
                    "shared_tokens": shared})
    return out


def cmd_cluster(args) -> int:
    path = _queue_path(args)
    if path.is_file():
        data = _load_for_read(path)
        if data == 2:
            return 2
    else:
        data = empty_queue()
    clusters = cluster_findings(data)
    if args.as_json:
        print(json.dumps({"cap": CLUSTER_CAP, "clusters": clusters}, indent=2, ensure_ascii=False))
        return 0
    if not clusters:
        print("[OK] no open finding without a located stage - nothing to cluster.")
        return 0
    for c in clusters:
        print(f"{c['id']} ({len(c['members'])}): {' '.join(c['members'])}  "
              f"shared: {' '.join(c['shared_tokens']) or '-'}")
    return 0


def cmd_reopen(args) -> int:
    vf = validator_module()
    path = _queue_path(args)
    fnd_id = str(args.fnd_id).strip().upper()
    if not FND_RE.match(fnd_id):
        return _reject(f"{fnd_id!r} is not an FND-NNN id.")
    try:
        data = load_findings(path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"[FAIL] cannot read {path}: {e}", file=sys.stderr)
        return 2
    # An archived finding comes back into the queue first; its bucket copy goes
    # only after the queue is written (the queue wins if that step is lost).
    from_bucket: Optional[Path] = None
    if not any(_entry_id(f) == fnd_id for f in data["findings"]):
        bucket = bucket_path(path, _fnd_num(fnd_id))
        try:
            hit = next((f for f in load_bucket(bucket) if _entry_id(f) == fnd_id), None)
        except (OSError, yaml.YAMLError, ValueError) as e:
            print(f"[FAIL] cannot read {bucket}: {e}", file=sys.stderr)
            return 2
        if hit is not None:
            data["findings"] = merge_history(data["findings"], [hit])
            data["last_ids"]["FND"] = next_fnd(data) - 1
            from_bucket = bucket
    # The candidate write is judged against what the queue ALREADY has wrong,
    # same rule as append_findings: only what THIS call introduces can reject
    # it (line 477).
    _doc, pre_errors, _warns = vf.validate_raw(data, str(path), queue_path=path)
    updated, problems = reopen_finding(data, fnd_id)
    if problems:
        return _reject_all(problems)
    _doc, errors, _warns = vf.validate_raw(data, str(path), queue_path=path)
    new_errors = [e for e in errors if e not in pre_errors]
    if new_errors:
        print(f"[FAIL] not reopened - the result would not validate against "
              f"FINDINGS.schema.yaml:", file=sys.stderr)
        for e in new_errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    try:
        dump_findings(data, path)
    except OSError as e:
        print(f"[FAIL] cannot write {path}: {e}", file=sys.stderr)
        return 2
    if from_bucket is not None:
        try:
            rest = [f for f in load_bucket(from_bucket) if _entry_id(f) != fnd_id]
            if rest:
                write_bucket(from_bucket, rest)
            else:
                from_bucket.unlink()
        except (OSError, yaml.YAMLError, ValueError) as e:
            print(f"  note: the archive copy of {fnd_id} stays behind ({e}) - the queue's copy wins.")
    if updated.get("resolution"):
        detail = f"resolution kept (mode={updated['resolution'].get('mode')})"
    else:
        detail = "resolution stripped, walk recorded as a new evidence line"
    print(f"[OK] {fnd_id} reopened -> status={updated['status']} ({detail})")
    _refresh_statusboard(_owner_root(path, resolve_project_root(getattr(args, "project_root", None))))
    return 0


def cmd_validate_upgrade(path: Path) -> int:
    """Raise this queue's OWN findings_file_version to NEW_FILE_VERSION - but
    only when it already validates with ZERO errors AND zero warnings, gated
    or not (ledger IMP-196: "the floor gets a way up"). Today nothing ever
    raises an existing queue: a fresh queue is born at NEW_FILE_VERSION, but
    an older project's queue sits below it forever, so every gated check on
    it stays a warning nobody has to fix. This is the one sanctioned writer of
    findings_file_version besides a fresh `empty_queue()` - never a partial
    raise, never on a queue that still owes a fix."""
    vf = validator_module()
    try:
        data = load_findings(path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"[FAIL] cannot read {path}: {e}", file=sys.stderr)
        return 2
    doc, errors, warnings = vf.validate_raw(data, str(path), queue_path=path)
    current = str(data.get("findings_file_version") or "1")
    if doc is None or errors:
        print(f"[FAIL] not upgraded - {path} does not pass validation yet "
              f"({len(errors)} problem(s)); run `findings.py validate` for the detail, fix them, "
              f"then retry --upgrade.", file=sys.stderr)
        return 1
    if warnings:
        print(f"[FAIL] not upgraded - {path} validates but still carries {len(warnings)} warning(s); "
              f"raising findings_file_version from {current!r} to {NEW_FILE_VERSION!r} needs ZERO, "
              f"not just no errors - every gated check must actually be clean, not merely "
              f"not-yet-blocking. First: {warnings[0]}", file=sys.stderr)
        return 1
    if vf.file_version_major({"findings_file_version": current}) >= \
            vf.file_version_major({"findings_file_version": NEW_FILE_VERSION}):
        print(f"[OK] {path} is already at findings_file_version {current!r} "
              f"(>= {NEW_FILE_VERSION!r}) - nothing to raise.")
        return 0
    data["findings_file_version"] = NEW_FILE_VERSION
    try:
        dump_findings(data, path)
    except OSError as e:
        print(f"[FAIL] cannot write {path}: {e}", file=sys.stderr)
        return 2
    print(f"[OK] {path} raised from findings_file_version {current!r} to {NEW_FILE_VERSION!r} - "
          f"every gated check passed with zero warnings.")
    return 0


def cmd_validate(args) -> int:
    path = _queue_path(args)
    if getattr(args, "upgrade", False):
        return cmd_validate_upgrade(path)
    validator = None
    for cand in _validator_candidates():
        if cand.is_file():
            validator = cand
            break
    if validator is None:
        print("ERROR: validate_findings.py is not reachable from findings.py.", file=sys.stderr)
        return 3
    r = subprocess.run([sys.executable, str(validator), "--path", str(path)],
                       env={**os.environ, "PYTHONUTF8": "1"})
    return r.returncode


def _bump(table: Dict[str, int], key: Any) -> None:
    k = str(key) if key is not None else "-"
    table[k] = table.get(k, 0) + 1


def print_stats(data: Dict[str, Any]) -> None:
    """Counts by status / kind / mode / raiser, then the suspected-stage vs
    located-stage matrix per raiser. Counts only - this travels in
    `lessons.py export` reports, and a count never leaks project content."""
    findings = [f for f in (data.get("findings") or []) if isinstance(f, dict)]
    by_status: Dict[str, int] = {}
    by_kind: Dict[str, int] = {}
    by_mode: Dict[str, int] = {}
    by_raiser: Dict[str, int] = {}
    matrix: Dict[str, Dict[Tuple[str, str], int]] = {}
    recurrences = 0
    for f in findings:
        _bump(by_status, f.get("status"))
        _bump(by_kind, f.get("kind"))
        _bump(by_raiser, f.get("raised_by"))
        res = f.get("resolution") if isinstance(f.get("resolution"), dict) else None
        if res:
            _bump(by_mode, res.get("mode"))
            located = res.get("located_stage")
            if located:
                raiser = str(f.get("raised_by") or "-")
                cell = (str(f.get("suspected_stage") or "-"), str(located))
                matrix.setdefault(raiser, {})
                matrix[raiser][cell] = matrix[raiser].get(cell, 0) + 1
        if f.get("recurrence_of"):
            recurrences += 1

    def _fmt(table: Dict[str, int]) -> str:
        return ", ".join(f"{k}={v}" for k, v in sorted(table.items(), key=lambda kv: (-kv[1], kv[0]))) or "none"

    print(f"Findings: {len(findings)} recorded, {recurrences} of them a defect that came back.")
    print(f"  by status:    {_fmt(by_status)}")
    print(f"  by kind:      {_fmt(by_kind)}")
    print(f"  by fix mode:  {_fmt(by_mode)}")
    print(f"  by raiser:    {_fmt(by_raiser)}")
    if not matrix:
        print("  suspected vs located: no resolved finding names a located_stage yet.")
        return
    print("  suspected stage -> located stage (resolved findings; a cell off the "
          "diagonal is a raiser whose guess was wrong):")
    for raiser, cells in sorted(matrix.items()):
        total = sum(cells.values())
        right = sum(n for (s, l), n in cells.items() if s == l)
        print(f"    {raiser}: {right} of {total} guesses matched the located stage")
        for (s, l), n in sorted(cells.items(), key=lambda kv: (-kv[1], kv[0])):
            mark = "  " if s == l else "->"
            print(f"      {s:<8} {mark} {l:<8} {n}")


def cmd_stats(args) -> int:
    path = _queue_path(args)
    data = _load_for_read(path, history=True)
    if data is None:
        return 0
    if data == 2:
        return 2
    print_stats(data)
    return 0


# =============================================================================
# archive - closed findings leave the live queue, whole
# =============================================================================

def cmd_archive(args) -> int:
    path = _queue_path(args)
    if path.name != QUEUE_REL.name:
        print(f"[FAIL] nothing archived - only {QUEUE_REL.name} has an archive, not {path.name}.",
              file=sys.stderr)
        return 1
    busy = live_run(path)
    if busy:
        print(f"[OK] nothing archived - {busy}.")
        return 0
    if not path.is_file():
        print("[OK] nothing to archive - no findings queue yet.")
        return 0
    vf = validator_module()
    try:
        data = load_findings(path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"[FAIL] nothing archived - cannot read {path}: {e}", file=sys.stderr)
        return 2
    # a copy: the validator rewrites legacy spellings in place, and entries move unchanged
    _doc, errors, _warns = vf.validate_raw(copy.deepcopy(data), str(path), queue_path=path)
    if errors:
        print(f"[FAIL] nothing archived - the queue fails validation ({len(errors)} problem(s)); "
              f"fix it first. First problem: {errors[0]}", file=sys.stderr)
        return 1
    moving = movable(data["findings"])
    if not moving:
        print("[OK] nothing to archive - no closed finding is ready to move.")
        return 0
    buckets: Dict[Path, List[Dict[str, Any]]] = {}
    for f in moving:
        buckets.setdefault(bucket_path(path, _fnd_num(_entry_id(f))), []).append(f)
    folder = archive_dir(path)
    if not _inside(folder, path.parent) or not all(_inside(b, folder) for b in buckets):
        print(f"[FAIL] nothing archived - {folder} or one of its buckets is a link that leads "
              f"elsewhere.", file=sys.stderr)
        return 1
    try:
        merged: Dict[Path, List[Dict[str, Any]]] = {}
        for bucket, entries in buckets.items():   # every bucket is read before the first write
            rows = {_entry_id(f): f for f in load_bucket(bucket)}
            rows.update({_entry_id(f): f for f in entries})
            merged[bucket] = sorted(rows.values(), key=lambda f: _fnd_num(_entry_id(f)))
        for bucket, rows_out in merged.items():
            write_bucket(bucket, rows_out)
        for bucket, entries in buckets.items():
            back = {_entry_id(f): f for f in load_bucket(bucket)}
            if any(back.get(_entry_id(f)) != f for f in entries):
                raise ValueError(f"{bucket}: what reads back differs from what was written")
        data["last_ids"]["FND"] = next_fnd(data) - 1   # counted before the entries leave
        gone = {_entry_id(f) for f in moving}
        data["findings"] = [f for f in data["findings"] if _entry_id(f) not in gone]
        dump_findings(data, path)
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"[FAIL] not archived - no finding left the queue: {e}", file=sys.stderr)
        return 2
    print(f"[OK] archived {len(moving)} closed finding(s) to {folder} - {len(data['findings'])} "
          f"stay in the queue; `findings.py list --id FND-NNN` still finds each.")
    _refresh_statusboard(_owner_root(path, resolve_project_root(getattr(args, "project_root", None))))
    return 0


# =============================================================================
# prune-run - an ended repair run's reports go; anything else is only listed
# =============================================================================

def _git(cwd: Path, *args: str) -> Optional[str]:
    """git's stdout, or None when git is missing or refuses."""
    try:
        r = subprocess.run(["git", "--no-optional-locks", *args], cwd=str(cwd), capture_output=True)
    except OSError:
        return None
    return r.stdout.decode("utf-8", "surrogateescape") if r.returncode == 0 else None


def git_view(folder: Path) -> Tuple[set, set]:
    """(tracked, safe) paths below `folder`, '/'-separated: what the index
    tracks, and what HEAD holds exactly as it is on disk. No git, no repository
    or no commit: nothing is safe."""
    prefix = _git(folder, "rev-parse", "--show-prefix")
    listed = _git(folder, "ls-files", "-z", "--full-name", "--", ".")
    if prefix is None or listed is None:
        return set(), set()
    prefix = prefix.strip()

    def below(paths) -> set:
        return {p[len(prefix):] for p in paths if p.startswith(prefix)}

    head = _git(folder, "ls-tree", "-r", "-z", "--name-only", "--full-name", "HEAD", "--", ".")
    status = _git(folder, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                  "--no-renames", "--", ".")
    tracked = below(listed.split("\0"))
    if head is None or status is None:
        return tracked, set()
    dirty = below(entry[3:] for entry in status.split("\0") if len(entry) > 3)
    return tracked, below(head.split("\0")) - dirty


def _strings(value: Any):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


def citing_texts(findings: List[Any]) -> List[Tuple[str, str]]:
    """(fnd_id, all its text, '/'-separated) for every finding that still needs
    what it names."""
    return [(_entry_id(f), "\n".join(_strings(f)).replace("\\", "/")) for f in findings
            if isinstance(f, dict) and f.get("status") in CITING_STATUSES]


def cited_by(texts: List[Tuple[str, str]], *patterns: str) -> str:
    return _join_ids([fid for fid, text in texts if any(re.search(p, text) for p in patterns)], 3)


def _report_patterns(folder: str, name: str) -> Tuple[str, str, str]:
    """How a finding names one report: by folder and name, by name alone, or by
    naming the whole folder."""
    n = re.escape(name)
    return (rf"(?<![\w-]){folder}/{n}(?![\w-])",
            rf"(?<![\w./-]){n}(?![\w-])",
            rf"{RUN_DIRNAME}/{folder}(?![\w-])(?!/\w)")


def _files_below(top: Path) -> List[Path]:
    out: List[Path] = []
    for root, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if _inside(Path(root) / d, Path(root))]
        out += [Path(root) / f for f in files]
    return out


def _size(n: int) -> str:
    return f"{n} B" if n < 1024 else (f"{n / 1024:.1f} KB" if n < 1024 ** 2 else f"{n / 1024 ** 2:.1f} MB")


def _list_other(run_dir: Path, shown: str, texts: List[Tuple[str, str]], tracked: set) -> List[str]:
    """One line per name under sdlc-repair/ that the skill did not write. Listed
    only: the command that removes a folder is the user's to run."""
    lines: List[str] = []
    for entry in sorted(run_dir.iterdir()):
        own = PRUNABLE.get(entry.name) or RUN_OWN.get(entry.name)
        if own is not None and entry.is_dir():
            if _inside(entry, run_dir):
                others = [p.name for p in sorted(entry.iterdir())
                          if not (p.is_file() and own.fullmatch(p.name))]
                if others:
                    lines.append(f"{entry.name}/: {len(others)} name(s) the skill did not write - "
                                 f"{_join_ids(others, 6)}")
            else:
                lines.append(f"{entry.name}/: a link - not followed")
            continue
        if not _inside(entry, run_dir):
            lines.append(f"{entry.name}: a link - not followed")
            continue
        if entry.is_file() and RUN_FILES.fullmatch(entry.name):
            continue
        files = _files_below(entry) if entry.is_dir() else [entry]
        held = sum(1 for p in files if p.relative_to(run_dir).as_posix() in tracked)
        label = entry.name + ("/" if entry.is_dir() else "")
        line = (f"{label}: {len(files)} file(s), {_size(sum(p.stat().st_size for p in files))}, "
                f"{held} tracked, {len(files) - held} untracked")
        who = cited_by(texts, rf"(?<![\w-]){re.escape(entry.name)}(?![\w-])")
        if who:
            line += f" - kept: cited by {who}"
        elif held and entry.is_dir():
            line += f" - to remove: git rm -r {shlex.quote(f'{shown}/{entry.name}')}"
            if held < len(files):
                line += " (delete the untracked ones by hand)"
        elif not held:
            line += " - git holds no copy: delete by hand if unwanted"
        lines.append(line)
    return lines


def cmd_prune_run(args) -> int:
    path = _queue_path(args)
    state_dir = path.parent
    run_dir = state_dir / RUN_DIRNAME
    busy = live_run(path)
    if busy:
        print(f"[OK] nothing pruned - {busy}.")
        return 0
    if not run_dir.is_dir():
        print("[OK] nothing to prune - no repair run folder yet.")
        return 0
    if not _inside(run_dir, state_dir):
        print(f"[OK] nothing pruned - {run_dir} is a link that leads elsewhere.")
        return 0
    try:
        findings = load_all(path)["findings"]
    except (OSError, yaml.YAMLError, ValueError) as e:
        print(f"[FAIL] nothing pruned - the findings queue or its archive cannot be read: {e}",
              file=sys.stderr)
        return 2
    status_of = {_entry_id(f): str(f.get("status")) for f in findings if isinstance(f, dict)}
    texts = citing_texts(findings)
    tracked, safe = git_view(run_dir)
    removed = 0
    kept: List[str] = []
    for folder_name, pattern in PRUNABLE.items():
        folder = run_dir / folder_name
        if not folder.is_dir() or not _inside(folder, run_dir):
            continue
        for report in sorted(folder.iterdir()):
            m = pattern.fullmatch(report.name)
            if not m or not report.is_file() or not _inside(report, folder):
                continue
            rel = f"{folder_name}/{report.name}"
            fid = m.group(1)
            who = cited_by(texts, *_report_patterns(folder_name, report.name))
            if who:
                kept.append(f"{rel}: cited by {who}")
            elif rel not in safe and status_of.get(fid) not in PRUNE_CLOSED:
                kept.append(f"{rel}: git does not hold this copy and {fid} is "
                            f"{status_of.get(fid, 'not in the queue')}")
            elif args.dry_run:
                removed += 1
            else:
                try:
                    report.unlink()
                    removed += 1
                except OSError as e:
                    kept.append(f"{rel}: could not be removed ({e})")
    root = _owner_root(path, resolve_project_root(getattr(args, "project_root", None)))
    try:
        shown = run_dir.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        shown = run_dir.as_posix()
    listed = _list_other(run_dir, shown, texts, tracked)
    head = ("[OK] prune-run (dry run): would remove" if args.dry_run else "[OK] prune-run: removed")
    print(f"{head} {removed} run report(s), kept {len(kept)} - a committed one stays in git: "
          f"git log --all -- {shown}")
    for line in kept[:20]:
        print(f"  kept   {line}")
    if len(kept) > 20:
        print(f"  kept   (+{len(kept) - 20} more)")
    for line in listed:
        print(f"  listed {line}")
    return 0


def _add_global_opts(p: argparse.ArgumentParser, *, sub: bool = False) -> None:
    # On a subparser the default is SUPPRESSED so `findings.py --path X add ...`
    # and `findings.py add ... --path X` both work: a subparser default would
    # otherwise overwrite the value the top-level parser already parsed.
    default = argparse.SUPPRESS if sub else None
    p.add_argument("--project-root", default=default,
                   help="Consumer project root (default: $CLAUDE_PROJECT_DIR, then cwd).")
    p.add_argument("--path", default=default,
                   help=f"Queue path override (default: <root>/{QUEUE_REL.as_posix()}).")


def _refresh_statusboard(project_root=None) -> None:
    """Best-effort: keep the generated statusboard in step with this queue.

    An entry recorded here is one of the things the ambient board carries
    verbatim, so a board drawn before the append stays wrong until the next
    docs/ edit happens to trigger the index hook. Silent and never fatal - the
    board is a convenience, and failing to draw it must not fail a capture.
    """
    import subprocess
    from pathlib import Path as _Path

    root = _Path(project_root) if project_root else _Path.cwd()
    script = root / ".claude" / "sdlc" / "statusboard.py"
    if not script.is_file():
        return
    try:
        subprocess.call([sys.executable, str(script), "--path", str(root)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


def build_parser(argv=None) -> argparse.ArgumentParser:
    """The CLI's parser - its own function so findings_selftest can read the
    flags the repair prose names against what is really accepted."""
    ap = argparse.ArgumentParser(
        description="Record and inspect FND-NNN findings (.claude/skills-state/sdlc-findings.yaml).")
    _add_global_opts(ap)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add", help="Record one finding (validated before it lands).")
    p.add_argument("--raised-by", default=None,
                   help="sdlc-<skill> or user (default: derived from $CLAUDE_SKILL_DIR, else user).")
    p.add_argument("--kind", required=True, help=kind_help(argv))
    p.add_argument("--severity", default=None, help=severity_help(argv))
    p.add_argument("--summary", required=True, help="One line: what is wrong.")
    p.add_argument("--evidence", action="append", default=None,
                   help=f"Repeatable, 1..{MAX_EVIDENCE} lines, each <= {MAX_EVIDENCE_LEN} chars.")
    p.add_argument("--suspected-stage", default=None, help=stage_help(argv))
    p.add_argument("--suspected-source", default=None, help="docs/ path you suspect.")
    p.add_argument("--symbol", default=None, help="The smallest thing implicated (work_unit, TST, entity).")
    p.add_argument("--qualified-task", default=None, help="<cid>/TSK-NNN that hit it, if any.")
    p.add_argument("--file", default=None, help="docs/ file where it became visible.")
    p.add_argument("--field-path", default=None, help="Dotted path inside that file.")
    p.add_argument("--detected-by", default=None,
                   help="Check or phase that saw it (e.g. arch/validate_schema, ux/phase-2). Used to dedupe.")
    p.add_argument("--related", action="append", default=None, help="FND-NNN, repeatable.")
    p.add_argument("--session-id", default=None,
                   help="Raiser's session id (default: read from the raiser's state file).")
    p.add_argument("--allow-duplicate", action="store_true",
                   help="Record even when an open finding has the same detected_by + summary.")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="Print findings.")
    p.add_argument("--open", action="store_true", help="Only open + triaged.")
    p.add_argument("--status", action="append", default=None, help="Repeatable status filter.")
    p.add_argument("--stage", default=None, help="Suspected OR located stage.")
    p.add_argument("--raised-by", default=None)
    p.add_argument("--owed-by", default=None, metavar="ARTIFACT",
                   help="Only the open re-invoke findings that still owe this docs/ file, with the "
                        "handoff notes repair left for it - what a --reconcile run reads. "
                        "Ignores the other filters.")
    p.add_argument("--id", action="append", default=None, metavar="FND-NNN", dest="ids",
                   help="Only these finding ids (repeatable) - what a --reconcile run reads when "
                        "an upstream changelog line the delta quotes cites a finding: a resolved "
                        "finding's resolution is that item's decision, offered first (IMP-101). "
                        "Combines with the other filters.")
    p.add_argument("--json", action="store_true", dest="as_json")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("plan", help="The open set grouped into aggregates and ordered into "
                                    "stage-waves, upstream first - the table /sdlc:repair's "
                                    "plan gate shows. Provisional from the queue alone; exact "
                                    "with --from <dir of localize reports>.")
    p.add_argument("--from", dest="from_dir", default=None, metavar="DIR",
                   help="Directory of wave-1 localize reports (<FND>.yaml); the aggregates are "
                        "then the write sets that share an artifact.")
    p.add_argument("--doctor-json", default=None, metavar="PATH",
                   help="The doctor's provenance snapshot (its --provenance --json output, written "
                        "at Phase 2); its resolvable hints become the close-first list.")
    p.add_argument("--close-first", action="extend", nargs="+", default=None, metavar="FND-NNN",
                   help="Ids to close before any wave (adds to the doctor's hints).")
    p.add_argument("--json", action="store_true", dest="as_json")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("cluster", help="The findings still to localize (open/triaged, no "
                                       "located stage) grouped into bounded clusters that share "
                                       "identifier tokens - one localize worker per cluster.")
    p.add_argument("--json", action="store_true", dest="as_json")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_cluster)

    p = sub.add_parser("reopen", help="Flip a resolved/wontfix/deferred finding back into "
                                      "scope, mode-aware (the doctor sweep's --provenance report "
                                      "names the id when one is owed a reopen).")
    p.add_argument("fnd_id", metavar="FND-NNN")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_reopen)

    p = sub.add_parser("validate", help="Run validate_findings.py on the queue.")
    p.add_argument("--upgrade", action="store_true",
                   help="Instead of just reporting, raise findings_file_version to the current "
                        "floor (NEW_FILE_VERSION) when the queue already passes every gated check "
                        "with ZERO warnings; a no-op if already there, refused (exit 1) while any "
                        "warning remains.")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("stats", help="Counts + suspected-vs-located matrix per raiser.")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("archive", help="Move resolved findings out of the live queue into "
                                       "sdlc-archive/ (whole, still found by list --id and reopen).")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_archive)

    p = sub.add_parser("prune-run", help="Remove an ended repair run's reports (git keeps the "
                                         "committed ones); list every other name, delete none.")
    p.add_argument("--dry-run", action="store_true", help="Say what would go; change nothing.")
    _add_global_opts(p, sub=True)
    p.set_defaults(func=cmd_prune_run)
    return ap


def main(argv=None) -> int:
    _force_utf8_stdio()
    parsed = build_parser(argv).parse_args(argv)
    return parsed.func(parsed)


if __name__ == "__main__":
    sys.exit(main())
