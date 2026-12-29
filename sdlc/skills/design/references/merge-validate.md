# Merge, validate, and closing out

Detailed rules for Phase 7 (write & validate) and Phase 8 (pointer + close).
Read on entering Phase 7.

## Pre-write design review (Phase 7, first step)

A designer reviews their own work before handing it over. Run this on the
drafted state, before writing anything, so a defect is fixed in the
conversation instead of becoming a warning nobody reads.

1. **Measure.** Write the drafted token set to a scratch file (or to
   `docs/DESIGN__tokens.yaml` as `status: draft`) and run
   `python "${CLAUDE_SKILL_DIR}/design_lint.py" --path <that file> --json`.
   It reports blocker, quality and polish findings: contrast per pair and mode,
   hue families, pure black or white, font-family count, off-grid spacing,
   radius count, a missing `state` group or `contrast_pairs`.
2. **Judge.** Then work through what a script cannot see:
   - Do the `bold_dimensions` actually read as bold in the tokens? (Bold type
     needs a scale with a real jump at the top.) Does everything else stay
     quiet?
   - Would a stranger reading the palette and type tokens guess the
     `mood_keywords`?
   - Does every colour or size a surface override names exist as a token?
   - Did any house-style default arrive unchosen
     (`aesthetic-direction.md` → "House-style guard")?
   - Do `motion_character`, the `motion` group and the `state` transitions
     agree?
3. **Sort and act.** Ask ONE `AskUserQuestion` for the whole review:
   - **Blockers** (a contrast failure, an unresolvable pair, an unchosen
     house-style default): each is one question, with your fix at position 1
     ("darken `color.muted` one step: 3.9 → 4.8:1 in dark mode"). A contrast
     failure the user insists on keeping follows `edge-cases.md` → "Token
     edge cases" (`draft` + `WRN-NNN`).
   - **Quality findings the user should see:** batch them into one question,
     with "apply all my fixes" at position 1. Whatever the user declines
     becomes a typed `WRN-NNN` (`kind: decision`, `impact: local`) carrying
     their reason.
   - **The assumptions you made on their behalf** (`_confidence:
     assumption`, `designer-stance.md` → "Question discipline"): list them
     in that question's preview so they can overturn any in one place (no
     preview: in the question text, one line each -
     `../../prd/references/importance-flows.md`, "The channel rule").
   - **Polish findings:** fix them silently when the fix is mechanical.
     Otherwise drop them.
4. Re-run `design_lint.py` after the fixes. Write `contrast_notes` from its
   output, never from memory. Then write the files and run the validator
   (below).

## What Phase 7 writes

Always `docs/DESIGN.yaml`. Plus, conditionally:

- `docs/DESIGN__tokens.yaml` — iff `token_based_ui` ∈ `functional_structure`.
- `docs/DESIGN__assets.yaml` — iff `asset_pipeline` ∈ `functional_structure`
  OR `aesthetic_direction.requires_custom_assets`.

Set `DESIGN.yaml.sub_artifacts.tokens` / `.assets` to the file paths you wrote
(and only when the composition rule holds — a stray pointer is an orphan the
validator rejects). A pure-headless product writes only `DESIGN.yaml` with
`aesthetic_direction: null` and both sub_artifacts null.

If a sub-file's content is still a draft at write time (the user EXIT'd mid-token
or mid-asset), write what exists with that file's `metadata.status: draft`; the
parent `DESIGN.yaml.metadata.status` is forced to `draft` too.

## Merging into existing files

If `docs/DESIGN.yaml` (or a sub-file) already exists:

- Load as baseline. Overwrite a key **only if the user changed it this session**;
  otherwise keep the existing value. Add new keys.
- Keys the session would remove → ask the user to confirm before deleting
  (especially dropping an asset, which orphans its brief).
- User-edited-on-disk vs state conflict on the same key → surface it, never
  auto-resolve:
  > "Conflict on `DESIGN.yaml.<key>`: file has `<a>`, interview state has `<b>`
  > (set <timestamp>). Which should I keep?"
- Preserve unrelated keys you don't recognise (`extra="allow"` tolerates them).

If `functional_structure` changed such that a sub-file is no longer needed (e.g.
the user dropped `asset_pipeline` and `requires_custom_assets` is false), ask
before deleting `DESIGN__assets.yaml` — don't silently remove a file with work
in it.

## Writing the files

- Inline YAML comments on top-level keys (use the `*.schema.yaml` files as
  templates). Updated `metadata.last_updated` + `session_id` on every file.
- **IDs**: assign `AST-NNN` to every asset (persist `state.last_ids.AST`); prefix
  every `design_warnings` entry `"WRN-NNN: <message>"` (persist
  `state.last_ids.WRN`). Store all upstream refs as ID strings only.
- **changelog** (append-only): in update mode, prepend ONE
  `"<version> (<YYYY-MM-DD>): <one-line summary>"` to each file changed. Never
  rewrite/reorder. Fresh write may omit it or seed `"<version> (<date>): initial."`.
- **upstream_provenance** (replace-on-write, DESIGN.yaml only): a snapshot for
  each upstream consumed — `docs/PRD.yaml` and `docs/UX.yaml` — each
  `{file, session_id, last_updated, sha256}`. `sha256` from
  `docs/INDEX.yaml.generated_from[<file>]`, or
  `python .claude/sdlc/docs_index.py --hash docs/<file>` (the copy
  `${CLAUDE_SKILL_DIR}/../setup/references/helper-resolution.md` picks), else the text-level
  hash `sha256(read_text(encoding='utf-8').encode()).hexdigest()[:16]` —
  never raw bytes (a byte hash differs between CRLF and LF checkouts). See
  CLAUDE.md §7 and `${CLAUDE_SKILL_DIR}/../ux/references/upstream-reconciliation.md`.
- **status**:
  - `complete` only when all required fields are filled, the validator passes
    `[OK]`, composition is consistent, and every `to_be_generated` asset is
    covered (brief or deferral).
  - `draft` on EXIT, any null required field, composition mismatch, or an
    uncovered asset.

## Version stamp (new writes)

- `metadata.design_version` (DESIGN.yaml): a NEW write stamps `"2.1"` or
  higher. The prose-only deferral fallback (a bare `design_warnings` mention,
  reported as `[deferral hygiene]`) retires at/after 2.0, and the
  `bold_dimensions` warning starts at 2.1. An older stamp silently keeps the
  fallback live and the warning off (CLAUDE.md §10).
- `metadata.design_tokens_version` (DESIGN__tokens.yaml): a NEW write stamps
  `"1.1"`. From 1.1 the validator warns on a missing `state` group, missing
  `contrast_pairs`, and any pair below its minimum.

The update flow on an existing artifact bumps the version's minor number and
never crosses a floor by itself — moving 1.x → 2.0 needs an explicit reason,
not an automatic edit. Crossing 2.0 → 2.1 (or tokens 1.0 → 1.1) is expected
the first time a re-run fills the new direction fields or the `state` group
and `contrast_pairs`; stamp it in the same write.

## Running the validator

```bash
python "${CLAUDE_SKILL_DIR}/validate_schema.py" --path docs/DESIGN.yaml
```

One pass does six things: schema-validate `DESIGN.yaml`; discover + schema-
validate `DESIGN__*.yaml` siblings; required-field checks; ID-prefix formats
(AST/WRN/FR-or-NFR/SCR/ENT); **composition consistency**; **asset-brief
coverage** (trace-or-defer). It also prints warnings that never block
`complete`: an `asset_type` not in `asset_taxonomy`, and, from design 2.1 /
tokens 1.1, the designer-quality floors (more than two `bold_dimensions`, a
missing `state` group or `contrast_pairs`, a contrast pair below its
minimum).

| Code | Meaning | Agent action |
|---|---|---|
| 0 `[OK]` | complete, composition consistent, every asset covered | ✓ Proceed to Phase 8. |
| 0 `[DRAFT]` | draft — schema valid, maybe missing fields / coverage | Inform user; proceed to Phase 8. |
| 1 `[FAIL]` | schema invalid, OR `complete` with missing fields / composition error / id-prefix violation / uncovered asset | Show errors verbatim. Offer via `AskUserQuestion`: fix now, or accept `draft`. Re-validate after re-entry. |
| 2 | Cannot read/parse a file | Surface to user (missing file, bad YAML, permissions). Don't retry silently. |
| 3 | Missing dependency | Validator prints `pip install`. Ask user to install; don't auto-install. |

### Composition rules the validator enforces (per product scope)

- `headless` is exclusive — it can't co-occur with `token_based_ui`/`asset_pipeline`.
- `token_based_ui` selected ⟺ `sub_artifacts.tokens` set AND a tokens file on disk.
- `asset_pipeline` OR `requires_custom_assets` ⟺ `sub_artifacts.assets` set AND
  an assets file on disk.
- `aesthetic_direction` present unless `functional_structure == [headless]`.

### Coverage rule

Every asset with `source == to_be_generated` has a non-null `generation_brief`
OR is deferred via the owning scope's structured `deferrals: [{id, reason}]`
list (top level; `products.<slug>.deferrals` in monorepo mode — AST id spaces
are per product). A deferred asset counts as covered (CLAUDE.md §6
trace-or-defer). A `design_warnings` entry naming the AST id still defers it
for one more version, pooled across products, and is reported as deprecated.

## CLAUDE.md is not this skill's to write (Phase 8)

**This skill never writes `CLAUDE.md`.** The project-root `CLAUDE.md` is owned by
`/sdlc:setup`, which writes one static `## SDLC Documents` block — no per-skill
bullets, no timestamps, byte-identical on every run. Never add a section, a
bullet, a note, an id, a status, a caveat or a resolution there.

Those have homes that a machine reads and that nothing has to remember to
update:

| What you noticed | Where it goes |
|---|---|
| A caveat about this artifact | a typed `WRN-NNN` entry in the artifact itself |
| A defect in an upstream spec | `FND-NNN`, via `.claude/sdlc/findings.py` |
| A defect in an sdlc SKILL | `LSN-NNN`, via `/sdlc:lesson` |
| Something the user should see now | the close card's `Attention:` row |

All of them surface, generated and never stale, in
`.claude/rules/sdlc-statusboard.md` (loaded into every session) and
`.claude/sdlc/STATUS.md` (the full text). Refresh both at the end of Phase 8:

```bash
python .claude/sdlc/docs_index.py     # the navigation index
python .claude/sdlc/statusboard.py    # the statusboard
```

Both are harmless no-ops when the project has not run `/sdlc:setup`.

## Refresh the index + close

If `.claude/sdlc/docs_index.py` exists, run `python .claude/sdlc/docs_index.py`
so `docs/INDEX.yaml` reflects the new DESIGN files immediately (the setup hook
also does this, but a mid-session hook only activates next session). Then set
state `status: complete`, keep the file, and tell the user:

> "Design spec written: `docs/DESIGN.yaml`" + the sub-files. "Index and
> statusboard refreshed. Downstream coding agents (and `sdlc:task`)
> can now style every surface and scaffold the asset pipeline from these."

## Downstream-agent contract

Downstream skills/agents MUST reject the design artifacts if
`DESIGN.yaml.metadata.status != "complete"` OR the validator exits non-zero.
The one exception is to the exit code, never to the status: a failure every
check of which `doctor.py --artifact docs/DESIGN.yaml` reports as accepted
deviance does not reject (`${CLAUDE_SKILL_DIR}/../repair/references/accepted-deviance.md`).

> **Field-level errors are the one thing you show verbatim** — the field path
> *is* the fix, so paraphrasing it costs the user the answer. Everything else
> the validator prints gets translated, not pasted: coverage gaps, warnings and
> cross-check findings become one plain sentence each (what happened, why it
> matters, what to do). See CLAUDE.md section 14 and
> `${CLAUDE_SKILL_DIR}/../prd/references/reporting-to-the-user.md`.
