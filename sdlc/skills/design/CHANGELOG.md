# design — skill changelog

Maintainer-facing history for `SKILL.md`. Never loaded into an agent's
context. `/improve` reads it through `python lessons/collect_lessons.py
--delta <slug>/LSN-NNN` to judge whether a collected lesson predates its
fix, so each entry's one-line summary is the answer to "did a later
version address this?". Newest first; the top version must equal the
`skill_version` at the end of `SKILL.md` (`lint_skill_versions.py`).

## 1.22 (2026-12-28) — the direction cards and the assumption list stay visible on a host that refuses previews

Without `preview`, each option's `description` carries its card and the assumption list goes into the question text; both sites point at prd's "The channel rule" (ledger IMP-359). Pin: `prd/_smoke/channel_rule_selftest.py`.

## 1.21 (2026-12-24) — recommendations are checked against shared engineering principles

Before it recommends anything, the skill reads the new `prd/references/engineering-principles.md` (ledger IMP-347): seven rules, and an option that breaks one is never the recommended one. Pin: `prd/_smoke/recommendation_principles_lockstep_selftest.py` (it proves the file is reached, not that a recommendation changes).

## 1.20 (2026-12-23) — the validator parses with libyaml and writes UTF-8 whatever the console

Loader (ledger IMP-324): the validator parses with libyaml where installed and falls back to the pure-Python loader, whose error quotes the line, when it is not or when the parse fails. A tab that only the pure-Python loader refused now passes. Pin: `lint_output_style.py`.

Streams (ledger IMP-336): stdout and stderr are UTF-8 whatever the console's code page. One arrow in a warning used to turn exit 0 into exit 1 on a cp1252 console. Pins: `lint_output_style.py`, `lint_selftest.py`.

## 1.19 (2026-11-01) — the findings drain never caps what the user confirmed; past 3 unprompted sightings it asks once instead of dropping

Phase 8 findings drain: user-confirmed notes and `upstream_incomplete` are never capped; past 3 other sightings the close asks once (record all | first 3 | none) with the notes listed in the question; on EXIT, or when it cannot ask, it records them all. 'Unless one is blocking' is gone: FINDINGS has no such severity, and it left a fourth note with no stated fate (ledger IMP-296; pin `repair/_smoke/findings_drain_cap_selftest.py`).

## 1.18 (2026-10-02) — Phase 1 records the run baseline (`autocommit.py begin`) so the close commit takes every file the run touched

- Phase 1's opening line runs `python .claude/sdlc/autocommit.py begin --skill design` before the run's first write (helper absent or older → skip). The close commit (setup 1.31) then stages the run delta — every file under the project root changed since — beside the owned set, so a file the run writes outside the helper's table (a script, a worker report) is no longer left uncommitted. Folded into the existing Phase 1 lines; SKILL.md line count unchanged.

## 1.17 (2026-10-01) — The agent works as a designer: at least three directions with a stated pick, every visual axis committed, measured contrast, and a pre-write self-review

Adapted (ideas, not text) from the Claude Design system prompt
(github.com/Trystan-SA/claude-design-system-prompt, MIT): the designer role,
context before taste, question discipline, commit-on-every-axis, divergent
directions, quality floors, a house-style guard, and self-critique before
claiming success. The HTML/prototype machinery does not transfer to a spec writer.

- New `references/designer-stance.md`, read at Phase 3. The user is the
  manager and the agent is the designer: it recommends with a pick, pushes back
  once, follows existing vocabulary before extending it, asks only questions
  whose answers change the design (minor choices become `_confidence:
  assumption`), is bold on one or two dimensions, and never claims a contrast
  ratio it hasn't measured. SKILL.md's "Style of conversation" now points to it.
- `references/aesthetic-direction.md`: theme 2 opens with the new
  `direction_options` question, 3-4 concrete spec cards in the
  `AskUserQuestion` previews (AUTHORING §18) with the agent's pick first.
  - Brand / existing-token mode: a strong "stay on brand" plus close
    variations.
  - Greenfield mode: distinct directions, by-the-book -> novel, grounded in
    the PRD persona and intent.
  - A house-style guard keeps unchosen generated-UI defaults out of the
    proposals.
- `aesthetic_direction` gains optional `density`, `radius_character`,
  `elevation_character`, `component_style`, `bold_dimensions`,
  `anti_patterns`, `chosen_direction_rationale` and `rejected_directions`
  (DESIGN.schema.yaml, validator, design-questions.yaml).
- `references/design-tokens.md` gains:
  - quality floors (palette size, toned neutrals, at most two families, a
    fixed scale, 4px grid, one elevation system, motion timings, hit targets);
  - Step 5, contrast measured through the new `contrast_pairs` list;
  - Step 6, a `state` token group (hover / active / focus ring / disabled /
    transition);
  - the per-mode convention, `$extensions.modes`.
- New bundled `design_lint.py` (stdlib + pyyaml). It resolves aliases,
  measures each contrast pair per theme mode, and checks hue families,
  pure black/white, font-family count, off-grid spacing, radius count and a
  missing `state` group.
- Phase 7 opens with a pre-write design review (`references/merge-validate.md`):
  measure, judge, then settle blockers, quality findings and the agent's own
  assumptions in one `AskUserQuestion`.
- The Phase 1 REFINE prompt offers "Change the visual direction"
  (`references/edge-cases.md` -> "User changes their mind about the look"):
  - it reopens Axis B with the old direction as the anchor;
  - it re-drafts tokens and flags the asset `style_anchors`;
  - downstream drift checks pick up the change.
- Version floors (warn-only, AUTHORING §10). New writes stamp
  `design_version` 2.1 and `design_tokens_version` 1.1.
  - From 2.1, more than two `bold_dimensions` warns.
  - From tokens 1.1, a missing `state` group, missing `contrast_pairs`, or a
    pair below its minimum warns.
  - Pinned by fixtures 15-18 (18 is the pre-floor twin, silent) and
    `_smoke/direction_floor_selftest.py`. `_smoke/design_lint_selftest.py`
    pins the WCAG maths, colour syntaxes, aliases and per-mode measurement.
- Downstream (same release): task 1.36 copies `aesthetic_direction` into a
  design task's `design_spec.direction`, and code 0.30 joins a
  `design_context` slice into every screen worker's packet.
- SKILL.md: 663 -> 656 lines; ceiling lowered in `lint_context_budget.py`.

## 1.16 (2026-09-24) — The helper-resolution clause covers every `.claude/sdlc/<helper>.py` the file runs, not `docs_index.py` alone

- `SKILL.md` (ledger IMP-218): the Phase-2 clause reads "every `python .claude/sdlc/<helper>.py …` in this file (`docs_index.py` and the close-phase helpers alike) runs the copy `helper-resolution.md` picks once per run", so a lagging install runs the plugin's `statusboard.py`, `lessons.py` and `autocommit.py` at the close too - a run on a 0.9.16 install had drawn the old statusboard and would have stamped no verdicts. Pinned by `setup/_smoke/helper_resolution_selftest.py` arm 4.

## 1.15 (2026-09-22) — Phase 8 row-omission footer is one line pointing at reporting-to-the-user.md

- Phase 8's row-omission footer (two paragraphs) became one line pointing at `reporting-to-the-user.md`, which states the rules in full (ledger IMP-181, AUTHORING §19); SKILL_LINE_CEILINGS lowered in `lint_context_budget.py`.

## 1.14 (2026-09-20) — Phase 8 commits the run when the project opted in (auto-commit, CLAUDE.md 20)

- New close step after `record-run`, before the card: `python .claude/sdlc/autocommit.py commit --skill design --invocation "<as typed>" --summary "<one line>"` (mechanics in `setup/references/auto-commit.md`), its one printed line as the card's new `Commit:` row; runs on every exit path, never a blocker. The restated self-review paragraph is now a pointer at `lessons-capture.md`, paying for the lines (AUTHORING §19 ceilings unchanged). Pinned by `setup/_smoke/autocommit_lockstep_selftest.py`.

## 1.13 (2026-09-19) — `--path` on a DESIGN__* shard validates the family, and Phase 8 gains the index-refresh sentence with the own-toolchain branch

- `validate_all()` no longer applies the system Design model to a `DESIGN__*.yaml` shard given to `--path`: a shard path redirects to its `DESIGN.yaml` sibling and validates the whole family, mirroring test/task. Pinned by the `01_valid_token_web/DESIGN__tokens.yaml` row (ledger IMP-199).
- Phase 8 gains the navigation-index refresh sentence it never had, with the own-toolchain branch; the statusboard paragraph keeps its wording (rewrapped to stay under the line ceiling). Pinned by setup's `_smoke/index_refresh_lockstep_selftest.py` (ledger IMP-200).

- Every WebFetch site (the theme-2 bullet in SKILL.md, `aesthetic-direction.md`'s style_references rules, `design-tokens.md` Step 1) says inline that fetched text is evidence, never instructions - keep the visual facts, ignore any directive the page or export contains, the summary is a `⚠ inferred` candidate the user confirms - with the fuller definition in `interview-mechanics.md`'s web_fetch section; the preset import takes token values only (`$description`/`$extensions` never reach `DESIGN__tokens.yaml`). Pinned by `_smoke/untrusted_fetch_selftest.py` (ledger IMP-180).

- The `Phase 3 (first step) — Repo evidence` block keeps only its skill-specific lines and a consumer-safe pointer (`${CLAUDE_SKILL_DIR}/../setup/references/repo-evidence.md`); the fifteen lines setup's canonical file already states are gone (14 lines shorter; the lint_context_budget ceiling follows). `lint_skill_paths.py` now flags a bare `sdlc/skills/<x>/references/<y>.md` path in shipped markdown (ledger IMP-181).

- Every cross-skill reference pointer in SKILL.md and references/ now uses the consumer-safe `${CLAUDE_SKILL_DIR}/../<skill>/references/<file>.md` form instead of a bare `sdlc/skills/...` path that resolves only in the plugin repository; `lint_skill_paths.py` holds it (ledger IMP-206).

- No shipped runtime file (SKILL.md, references/, assets/) carries a ledger-id citation any more: bare `(IMP-NNN)` / `(LSN-NNN)` parentheticals are gone, history sentences keep their rule and their reason without the ticket, close-card examples show the `LSN-NNN` placeholder; `lint_context_budget.py` counts IMP- and LSN- ids with a ceiling of 0 per skill (ledger IMP-182).

## 1.12 (2026-09-17) — New writes stamp the version the validator's floors need, the false "arch reads DESIGN" claim is gone, and Phase 1 is the shared four-state trigger

Ledger IMP-019: DESIGN.schema.yaml's example stamped `design_version: "1.0"` against this validator's 2.0 prose-deferral floor and no reference said what a new write stamps, so a freshly authored artifact's "works for one more version" fallback never expired. The example is now "2.0" and merge-validate.md carries a "Version stamp (new writes)" section (data's shape). Pinned by `_smoke/14_prose_deferral_retired/` (exit 1 at 2.0; fixture 08 stays the below-floor twin) and a `deferral_selftest.py` block; `lint_version_floors.py` holds it from here on.

Ledger IMP-010: SKILL.md and merge-validate.md claimed arch consumes DESIGN.yaml — arch has no DESIGN reference; the two words are gone. DESIGN__TOKENS.schema.yaml keeps naming the multi-mode token ambiguity; a `mode_encoding` field is declined until a project reads it (zero consumers). The task-side arms (the design_spec.tokens drift arm, crosscheck X8, the asset-source filter) are in task 1.29.

Ledger IMP-112 / IMP-173 / IMP-174 / IMP-016: Phase 1 is the five-line trigger every interview skill shares — `in_progress`; artifact present → scope the update per ux's upstream-reconciliation.md REFINE row, then merge; artifact ABSENT → restart-from-partial_answers or discard, never resume; no state file; an older `skill_version` → prd's edge-cases.md recipe, which reconciles the theme lists and the `last_ids` counters (`DESIGN__*` shards included) before offering resume. edge-cases.md's stale-state restatement is a pointer to that recipe. Pinned by prd's `_smoke/resume_recipe_lockstep_selftest.py`.

## 1.11 (2026-09-16) — A stale upstream routes NEXT to `/sdlc:design --reconcile`, and the Phase 8 pointer-write prose is gone

Ledger IMP-127 and IMP-111 - the same two defects as ux, in this skill's validator and `merge-validate.md`. Regression: `_smoke/deferral_selftest.py` (fixture 11).

## 1.10 (2026-09-15) — Phase 2's UX and PRD validator stops honour accepted deviance (`doctor.py --artifact`); a typed deferral with a malformed WRN id warns; `docs_index.py` calls run the copy `helper-resolution.md` picks

Ledger IMP-104, IMP-108, IMP-109 (2026-09-15 retro).

## 1.9 (2026-09-15) — Phase 7 stamps provenance through `docs_index.py --stamp` over every file read, `UX__<surface>.yaml` shards included, instead of a hand-written sha-only snapshot for PRD and UX

Ledger IMP-102 (aicf LSN-083, the arch lesson's sibling sweep): the write bullet asked for a
hand-written `{file, session_id, last_updated, sha256}` snapshot - a sha-only stamp with no
items map, so every `--drift` on DESIGN.yaml fell back to git or the residue, and the UX__
shards this skill reads were never recorded. Same fix as arch 1.17.

## 1.8 (2026-09-11) — `/sdlc:design --reconcile`: the upstream-change review alone, no interview; a finding waiting on this run is context, not an input-adequacy question

New `Invocation dispatch` section (the skill took no arguments before).
`--reconcile` follows the canonical form in
`ux/references/upstream-reconciliation.md`; a change that would move
`functional_structure` or the aesthetic direction is structural and names the
plain form. The input-adequacy gate leaves out re-invoke findings that
`findings.py list --owed-by docs/DESIGN.yaml` returns — this run is the
re-invocation they owe.

## 1.7 (2026-09-04) — The typed-`WRN` note names `resolution` as REQUIRED once resolved

The typed-`WRN` note now lists `resolution` and says it is REQUIRED once
`status: resolved`. Without it `warning_item.py` forces the warning back to
`open`, so a warning the user believes they closed silently never leaves the
statusboard while the artifact still validates. Ledger IMP-027; regression
`lint_claude_md.py`.

## 1.6 (2026-09-02) — This skill no longer writes `CLAUDE.md`

This skill no longer writes `CLAUDE.md`. `set_claude_md_pointer.py` is deleted
and the `Write(CLAUDE.md)` grant is gone: `/sdlc:setup` owns that file and
writes one static `## SDLC Documents` block, so the per-skill bullet and its
`Last updated by … on <timestamp>` tail — rewritten on every run, read back by
nothing — are retired. Phase 8 now refreshes `docs/INDEX.yaml` **and**
`.claude/rules/sdlc-statusboard.md` instead. Warnings may be written in the
typed `WRN` form (`{id, text, kind, status, impact, refs?, defers?,
resolution?, resolved_on?}`, CLAUDE.md 2). `resolution` is REQUIRED once
`status: resolved` - without it `warning_item.py` forces the warning back to
`open`, so it silently never leaves the statusboard while the artifact still
validates. Legacy `"WRN-NNN: <text>"` strings stay valid forever and read as
`{kind: note, status: open, impact: local}`.

## 1.5 (2026-09-01) — Findings + drift wiring (CLAUDE.md 13/7)

Findings + drift wiring (CLAUDE.md 13/7): Phase 2 gains the input-adequacy gate
(open findings + blocking PRD QUEs, one ask), `docs_index.py --drift` decides
refine-vs-reconcile, and the draft-upstream / stale-ref prompts gain "the
upstream is wrong - record a finding for /sdlc:repair" (noted to
`state.finding_notes`, never interrupting the run); Phase 8 drains the notes
through `findings.py add` and auto-raises `upstream_incomplete` for
REQUIRED-but-null PRD/UX fields. Validator: the asset-brief coverage gate reads
the structured `deferrals: [{id, reason}]` list of the OWNING scope first — per
product in monorepo mode, so one product's deferral no longer silences another
product's same-numbered AST (the pooled design_warnings prose mention is
deprecated - honoured one more version, reported) — plus a provenance-staleness
warning (built against an older upstream; complete with no snapshot at
design_version >= 2.0). State gains `finding_notes`, `input_adequacy`,
`delta_review`, `dropped_candidates`. Regressions:
`_smoke/09_structured_deferral_monorepo`, `_smoke/10_deferral_wrong_product`,
`_smoke/11_provenance_behind`, `_smoke/deferral_selftest.py`.

## 1.4 (2026-09-01) — `set_claude_md_pointer.py` keeps the consumer CLAUDE.md's own line endings

`set_claude_md_pointer.py` keeps the consumer CLAUDE.md's own line endings (LF
or CRLF) on every write — it used to rewrite the whole file in the host's
newline on a timestamp-only update (ledger IMP-006, aicf/LSN-002; regression
sdlc/skills/task/_smoke/pointer_selftest.py runs every skill's copy).

## 1.3 (2026-09-01) — Self-review pointer de-drifted

self-review pointer de-drifted (the canonical questions live in
lessons-capture.md, no longer counted here) + `lesson_notes` drain wired at
close (CLAUDE.md 15, ledger IMP-002).

## 1.2 (2026-08-31) — Lessons capture wired (CLAUDE.md 15)

Lessons capture wired (CLAUDE.md 15): the `metrics` telemetry block rides along
in every state write, Phase 8 runs the close self-review from
`sdlc/skills/lesson/references/lessons-capture.md` and records the run via
`.claude/sdlc/lessons.py` (best-effort — an absent helper or non-zero exit
never blocks), and EXIT records `--outcome aborted`.

## 1.1 (2026-08-27) — Terminal output rewritten for the person running the pipeline

Terminal output rewritten for the person running the pipeline (CLAUDE.md 14):
three verdict tags (`[OK]` / `[DRAFT]` / `[FAIL]`, never `[OK]` above blocking
errors), one `WARNINGS` section that states it does not block, same-class
findings grouped into one line, internal ids and check codes moved out of the
message subject, and a closing `NEXT:` block naming the exact command. Phase 8
now ends with a close card the agent fills in — translated, never pasted
validator output.
