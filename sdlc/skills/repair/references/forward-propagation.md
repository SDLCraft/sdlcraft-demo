# Forward-propagation — fixing at the source and carrying it downstream (sdlc-repair)

Read by the wave-2 fix worker (SKILL.md Phase 4), and by the session when it
runs a fix inline. Back-propagation found *where* the defect lives; this file
covers *how* to fix it there and how far the fix has to travel.

---

## Blast radius is computed, never guessed

Before editing anything, ask the index who depends on the symbol you are about
to change:

```bash
python .claude/sdlc/docs_index.py --refs <symbol>
```

`setup` wires this graph precisely so an edit's inbound sites can be reconciled
in the same pass (CLAUDE.md, Phase 2 of the canonical flow). The `referenced_by`
set **is** the forward-propagation scope: every artifact in it either changes
with the source or is checked and found unaffected. Nothing outside it needs to
change.

**What `--refs` sees.** The index scans the canonical files AND every
`docs/*__*` shard, and treats *named* symbols as edges beside `PREFIX-NNN`
tokens: DATA-MODEL entities (`--refs User`), ARCH work_units
(`--refs <cid>/<component>/<unit>`, or the bare name when unique), tests
(`--refs TST-NNN`), API operations and design assets. Named references are
matched only inside anchored fields (`touches_entities`, `via_entity`,
`target_symbol`, `targets_work_units`, `reads_outputs_of`, `via_unit`,
`component_ref`, `depends_on`, `entity_slice.entity`, …), never as bare prose words, so the
`--refs` set is authoritative for ids and named symbols alike. A name the
index cannot resolve lands in its `dangling_warnings` block — treat one of
those on the symbol you are editing as an inbound site the graph could not
place, and resolve it by hand before trusting the radius.

If the project never ran `/sdlc:setup` there is no index at all. Fall back to
`crosscheck_artifacts.py`'s own reference walk plus the same grep, and say in
the resolution record that the radius was derived without the index.

**The checklist.** Print the radius grouped by artifact, one line per inbound
site, and carry it through Phase 4 as a checklist — then PERSIST it as
`resolution.sites_considered`, one entry per artifact, instead of only
printing a line the transcript throws away (a finding closed
having edited one producer while two siblings restated the same field's shape
in prose and a renderer guessed a fourth shape, because nothing required
recording that those sites were even looked at). A site leaves the list in
exactly one of four ways — *edited*, *re-sliced* (a task embed moved by
`reslice_embeds.py`), *unaffected* with a `how` clause saying why (a sweep
that found nothing stands in for the reason; a file a swept token hits says
`sweep <token>: N hits - why`), or *deferred*
with a `reason` saying why it stays untouched on purpose. A site that is none
of the four at the end of Phase 4 is an incomplete propagation, and the
finding does not close — SKILL.md Phase 6 says which state it waits in, per
mode: a `re-invoke` stays `triaged` carrying its block, a `surgical` fix is
left `open` with its progress on one evidence line. `sites_considered` is
REQUIRED non-empty, from `findings_file_version` 3 (the same floor
`artifacts_touched`'s own re-invoke check uses — one shared floor, not a
second one), whenever `resolution.symbols_changed` is non-empty or `mode` is
`re-invoke`; a surgical fix that changed no named symbol is exempt.

## Three modes

The choice turns on two questions: **does the fix change the SET of downstream
items, or only their CONTENT?** And when the set: **is the change purely
additive and fully determined by the walk just performed?**

| | `surgical` | `additive` | `re-invoke` |
|---|---|---|---|
| **When** | content of existing items changes: a field added to a contract, a threshold corrected, a statement disambiguated, a stale embed re-sliced, a null REQUIRED field filled | items are ADDED and nothing else, and every field the new items need follows from the walk: a TST for a branch the contract already states plus its test task, a work_unit the summary already names plus its impl task and test, an entity trace | the set changes in a way the walk cannot determine: a removed/renamed component, work_unit, entity, operation, surface, TST or task; a restructured boundary; a new item whose content needs an interview |
| **Who edits** | this skill, directly — scripted below | this skill, directly — the source per surgical, the new items by hand in their own artifacts, proven by the validators | the owning skill, re-invoked by the user (`--reconcile` first) |
| **Cost** | minutes, no interview | minutes, no interview | a scoped reconcile per downstream stage; a full interview only when the reconcile form is not enough |
| **Risk** | none if the radius was computed and every checklist site closed | none if the four-part criterion holds — the validators prove the result | none — the skills' own gates apply |

When in doubt between `surgical` and the set modes, prefer a set mode: a
surgical edit that *should* have changed the set leaves a downstream artifact
internally consistent but missing an item, and no validator will catch it —
coverage gates only check the items that exist. Between `additive` and
`re-invoke`, "in doubt" means one of the four criteria actually fails, not that
the change feels big — one fully-determined TST routed to re-invoke cost two
downstream interviews and discarded the walk. A finding
stamped `recurrence_of` (repaired before, came back) starts with `re-invoke`
in position 1 — never a refusal of the in-run modes, just a changed default.
When such a finding's fix also meets the four-part criterion, `additive` leads
anyway: the recurrence default changes which mode leads, never which modes are
offered (SKILL.md Phase 3).

## Surgical mode — scripted

Order matters: source first, then outward along the reference graph, then
verify. Editing a downstream copy before its source leaves a window where the
two disagree and a concurrent doctor run reports a defect that is mid-repair.
Nothing in this sequence is a hand edit to a task JSON.

1. **Edit the source artifact.** Make the smallest change that records the
   missing or corrected fact. Read and edit by `INDEX.yaml` line range. A
   contract field states today's behaviour only: when the field you edit
   carries change history (a version tag, an FND id, a "Through vN" line), the
   tag's fact moves to `metadata.changelog` in this same edit (step 2's bump),
   and the fix adds none of its own. A whole stock of such fields is not this
   edit's job: it is one finding of its own ("History sweep" below).
2. **Bump its metadata in the same write** — one call:

   ```bash
   python "${CLAUDE_SKILL_DIR}/bump_artifact.py" --file docs/<SOURCE> --summary "FND-NNN: <what changed and why>" --by sdlc-repair
   ```

   The summary starts with the finding's id: that changelog line is the
   durable mark a resumed run reads to tell a landed edit from one that never
   got its bump (orchestration.md, "Resume"). Every other `bump_artifact.py`
   call in this sequence does the same.

   It bumps `metadata.<name>_version` (minor), prepends the canonical
   changelog line (`"<version> (<YYYY-MM-DD>): <summary>"`, newest first,
   append-only), refreshes `last_updated`, and keeps every comment. It
   **refuses** (exit 1) when the on-disk version is already above the newest
   changelog line — that is a bump somebody made without a line, or lines out
   of order (the ARCH 1.36 / changelog 1.25 shape). Fix the changelog by hand
   first; `--force` is for the case where you have already done so and the
   tool cannot tell. A repair that leaves no changelog trace is
   indistinguishable from a hand-edit later.
3. **Re-derive any prose the change invalidated** (CLAUDE.md §8): if the source
   carries a sentence restating a count you just changed, fix the sentence or
   delete it in the same write.
4. **Walk the rest of the checklist by hand — every inbound site that is not a
   task embed.** For each, apply the corresponding edit (a TST acceptance that
   quotes the old contract, an entity trace, a UX shard) with its own
   `bump_artifact.py` call, or record why it is unaffected — and record the
   disposition as a `sites_considered` entry either way ("The checklist"
   above). Task embeds are
   not edited here — step 6 moves them. **Token sweep:** when the fix
   REMOVES, RENAMES, or ADDS a named token (an input parameter, a CLI flag, a
   field, an enum member, a literal), changes a member's SHAPE (its type,
   arity, optionality), or REPLACES a value other text may quote (a command, a
   message, a number, a path), the reference graph cannot see every
   site that restates or should restate it — a removed/renamed name is
   referenced by nothing (it no longer exists to point at), and an ADDED
   field's shape is typically restated in prose by its siblings and readers
   before any of them declares it as a structured reference `--refs` can
   follow (one added field ended up as three disagreeing
   prose tuples and a renderer's own fourth guess, because nothing swept for
   the field's own name) — so sweep the corpus for it with a plain text
   search - `grep -rn <token>
   docs/` (Grep over `docs/`; the index's `--find` matches symbols, not
   prose, so it is not this sweep). An ADDED token exists nowhere yet, so
   its own grep finds only your edit: also grep one existing sibling (the
   most distinctive), and the parent type's name when every sibling is
   generic; a hit whose enclosing block (the YAML list, mapping or sentence
   it sits in — a block list puts one member per line) names two or more
   siblings is an enumeration the new member is missing from, and a changed
   SHAPE is swept on the old shape's own words — the rule is back-propagation.md
   "Token sweep". A REPLACED value is swept on the OLD value, in its most
   distinctive form; the new text may contain it, so a hit count alone does
   not tell old from new: read every hit. Every hit joins the checklist — and
   becomes its own `sites_considered` entry — leaving it the same four ways,
   changelog lines excepted; an unaffected file a swept token hits says
   `sweep <token>: N hits - why`. The typical miss is a sibling test or a
   sibling prose restatement in the very file you just edited — one run
   reconciled five artifacts and shipped a test that still passed the removed
   parameter.
   A fix worker edits only inside its write boundary, and records every key it
   grepped in the report's `swept_tokens`: a hit in an artifact outside the
   boundary is never edited and never `unaffected` for lying outside it — name
   it in the report's `out_of_boundary` (`{artifact, token, hits}`). It is an
   incomplete propagation, so the finding stays `open` with its progress on one
   evidence line until the session routes the hit.
   The close card names every token swept, each hit count and each hit's
   disposition.
5. **Stamp every artifact you reconciled by hand, upstream-first.** A hand
   edit moves an artifact's content but not its `upstream_provenance`, so the
   next `docs_index.py --stale` (and every validator's provenance warning)
   reads the change you just reviewed as unreviewed drift. Record the review:

   ```bash
   python .claude/sdlc/docs_index.py --stamp docs/<artifact> --upstream docs/<reviewed-upstream> --hold-upstream docs/<every-other-recorded-upstream>
   # one flag per file - each flag takes exactly one: --upstream for what this run reviewed,
   # --hold-upstream for every other entry in the artifact's metadata.upstream_provenance
   ```

   Run it through the copy
   `${CLAUDE_SKILL_DIR}/../setup/references/helper-resolution.md` picks:
   `--hold-upstream` needs `docs_index.py` capability 6, an older install
   rejects it with exit 2, and the plugin's form is
   `"${CLAUDE_SKILL_DIR}/../setup/docs_index.py" --docs-dir docs --stamp …`.
   Order matters twice. A
   stamp rewrites the stamped file's metadata and therefore its own hash, so
   stamp in pipeline order (ARCH before TEST-STRATEGY before a task shard) and
   never before the last hand edit to that file. And stamp BEFORE step 6: the
   re-slice stamps the task shard against the upstream bytes it sees, so a
   stamp that lands after it moves those bytes and puts the shard behind
   again for a metadata-only write — stale rows 23 → 28 on artifacts the run
   had just reconciled, then a delta review over nothing. A shard that
   consumed a hand-reconciled upstream the re-slice
   does not touch gets its own `--stamp` after step 6.

   **What a stamp claims.** `upstream_provenance` records "this artifact was
   reviewed against upstream@hash" — every delta between the recorded hash
   and the current one, not only the one this run made. A repair reviews one
   finding's change, so it may stamp a pair only when that change IS the
   whole delta: the pair was fresh before the run's first write. Phase 2's
   `doctor.py --provenance --json` (`.claude/skills-state/sdlc-repair.doctor.json`,
   key `provenance.stale`) is that pre-run snapshot. A pair it lists already
   owed an older, unreviewed delta to `/sdlc:<skill> … --reconcile`: stamping
   it now forges that review, and leaving it is not a missed stamp. Hold it
   (`--hold-upstream docs/Y`), name the pair on the close card (`Attention:
   pre-existing: docs/X vs docs/Y, owed to /sdlc:task <cid> --reconcile`) and
   route the reconcile in `Next:`. An artifact with no fresh reviewed pair is
   not stamped at all. A pair the snapshot lacks, on a file no aggregate
   edited, is no fixer's stamp either: the session's last drain reviews it
   (`orchestration.md`, "Between waves" step 9). The reconcile skills stamp freely because they review
   the whole `--drift` delta; that is the difference — a `ci_integration` fix
   landed in a TASKS.json that already owed a TEST-STRATEGY reconcile:
   following the step would have forged it, skipping it drew the "missed
   stamp" label.

   **Open the marked cites before the stamp.** Run
   `docs_index.py --drift docs/<artifact>` first: an artifact in which `--drift`
   marks a changed item `[referenced here]` or `[cited in prose xN]` gets an
   `--upstream` stamp only after those cites were opened, and its
   `sites_considered` disposition says so.

   **Hold every recorded upstream this run did not review.** `--stamp`
   re-hashes EVERY upstream the artifact already records, not only the ones
   named: `--upstream` adds to that set, it never narrows it. A stamp for the
   one pair this run reviewed would otherwise mark every other recorded
   upstream reviewed too, a pre-existing pair's owed delta included, and
   `--drift`, `--stale` and the statusboard would stop showing it.
   `--hold-upstream docs/<file>` keeps that entry byte-identical.
   So: `--upstream` for each pair this run reviewed that was fresh before its
   first write, `--hold-upstream` for every other entry in the artifact's
   `metadata.upstream_provenance`.

   **Read what the stamp printed.** For each upstream it re-hashed that had
   moved since the last stamp, `--stamp` prints `re-stamped <upstream>: <what
   moved> since the last stamp - reviewed by this run?`. For an upstream this
   run reviewed, that is expected. For any other, a hold is missing: restore
   the artifact's old record of that upstream from git (`git diff
   docs/<artifact>` shows the old lines), confirm `--drift docs/<artifact>`
   names that upstream again, and stamp again with the hold. The printout
   catches a missing hold after the fact; the holds are what prevent the
   forgery.

   The re-slice of step 6 refreshes
   a shard's stamp the same way, so for such a pair it takes `--hold-stamp
   docs/<upstream>`: the embed moves (a mechanical copy is not a review), the
   stamp stays, the owed reconcile still sees the whole delta.
6. **Re-slice every embed copied from the changed symbol — LAST.** One call,
   never a hand edit (demo edition, no `${CLAUDE_SKILL_DIR}/../task/SKILL.md`:
   skip this step and step 8 and say so — SKILL.md Phase 4). Last, because the
   re-slice stamps the shard against the upstream bytes as they are *now* —
   after every hand edit of step 4 and every stamp of step 5:

   ```bash
   python "${CLAUDE_SKILL_DIR}/../task/reslice_embeds.py" --docs-dir docs --symbol <cid>/<component>/<work_unit>   # edition-ok: demo edition skips step 6 (SKILL.md Phase 4)
   python "${CLAUDE_SKILL_DIR}/../task/reslice_embeds.py" --docs-dir docs --tst TST-NNN                              # edition-ok: demo edition skips step 6 (SKILL.md Phase 4)
   python "${CLAUDE_SKILL_DIR}/../task/reslice_embeds.py" --docs-dir docs --entity <Name>                            # edition-ok: demo edition skips step 6 (SKILL.md Phase 4)
   python "${CLAUDE_SKILL_DIR}/../task/reslice_embeds.py" --docs-dir docs --operation <operation_id>                 # edition-ok: demo edition skips step 6 (SKILL.md Phase 4)
   python "${CLAUDE_SKILL_DIR}/../task/reslice_embeds.py" --docs-dir docs --component <cid>/<component>              # edition-ok: demo edition skips step 6 (SKILL.md Phase 4)
   ```

   A component-level entity change (an ARCH component's `traces_data_entities`
   moved) routes through `--component`: it is the only selector that reaches
   a component-scoped test task (`component_ref` set, no `target_symbol` —
   an integration/system-tier test with no declared subject) that `--symbol`
   and `--tst` cannot both cover in one call.

   Pass `--by "sdlc-repair FND-NNN"` to each call, so the shard's changelog
   line names the finding.

   It rewrites only the compared embed fields (`interface_contract`,
   `unit_kind`, `unit_summary`, `test_spec`, `family_contract`,
   `operation_contract`, `entity_slice`, `design_spec`, `cli_contract`,
   `fixture_briefs.fixture_strategy`) from the *current* upstream, preserves
   every other key, re-derives seeded prose (a description or acceptance line
   that equals the *previous* upstream text, leading and trailing whitespace
   ignored, follows it — the unit's
   `satisfies_acceptance` and the TST's `description` ride along from 1.7 for
   exactly this; a test task's `<its TST id>: ` line follows too; any other
   line still holding the old text is printed as `prose_unfollowed` — edit
   each by hand in the same pass) and each impl task's test line from `targets_work_units`
   when a re-target made it wrong, bumps the
   shard's `tasks_container_version` with a changelog line, refreshes the
   shard's `upstream_provenance` hash for the changed upstream (so the next
   `/sdlc:task` does not re-run a delta review for a change repair already
   handled), and prints `qid  <fingerprint before> -> <fingerprint after>` per
   moved task. It never touches `config_keys` or authored `fixture_briefs`.
   This does **not** contradict CLAUDE.md §9 — that rule forbids patching an
   embed *instead of* its source. Fixing the source and re-slicing in the same
   pass is exactly what it asks for. Patching only the embed is what it forbids.
7. **Verify** — see below. `reslice_embeds.py --check` must be silent for the
   container(s) touched.
8. **Name the stale tasks.** The handback needs no new mechanism, but the
   resolution names what moved. This is the one pricing step, run in place
   on the real tree and never on a copy: run the `--scope <cid>` call once
   before the first edit and again here, and list only the newly stale tasks
   (orchestration.md, "Pricing"):

   ```bash
   python "${CLAUDE_SKILL_DIR}/../code/topo_order.py" --scope <cid> --state .claude/skills-state/sdlc-code.state.yaml   # edition-ok: demo edition skips step 8 (SKILL.md Phase 4)
   python "${CLAUDE_SKILL_DIR}/../code/topo_order.py" --affected FR-012 FR-013     # after a PRD change; edition-ok: demo edition skips step 8 (SKILL.md Phase 4)
   ```

   `stale` (build-relevant content moved), `ring_recheck` (a provider's
   contract moved, consumers re-run their ring) and `--affected` (done tasks
   whose `implements` / `test_spec.covers` name the changed requirement) go
   into `resolution.stale_tasks`, each with the reason `topo_order` gives.
   `refreshed` tasks (only the whole-hash moved) are not stale and are not
   listed.

## History sweep — clearing a stock of change history

A contract field states today's behaviour only. A corpus that already carries
version tags, FND ids and "Through vN" narrative in its text (task embeds copy
it, so every code worker reads it) is cleared by ONE finding, raised once with
`findings.py add` and fixed as a surgical aggregate — never by a script and
never as a side effect of editing one field. A regex strip cannot do it: almost
every hit is fused to substance (a sentence subject, an obligation after the
tag), so a stripped line loses meaning.

1. **List the stock.** `python "${CLAUDE_SKILL_DIR}/history_scan.py" --docs-dir docs --census`
   counts per family, document and field; without `--census` it names every
   field by owner and token (never the text), and `--check` exits 1 while any
   remains. `doctor.py --provenance` prints the same count. Both walk every
   string outside `metadata.changelog`, deferrals, `*_warnings`, open
   questions, retired ids and accepted warnings.
2. **Rewrite each field to what holds today.** The fact the tag carried goes to
   `metadata.changelog` through `bump_artifact.py` (step 2), a why-sentence to
   the field's `<field>_rationale` sibling. Leave no tag behind and add none.
3. **Review independently.** A read-only reviewer that did not write the
   rewrites reads each one against the original text and names every rewrite
   that dropped an obligation or a subject; fix those before step 4. An
   unreviewed rewrite is where a requirement is lost.
4. **Carry it downstream.** Source first, then the surgical sequence above
   from step 4 on: stamp what you reconciled (step 5), re-slice the embeds
   copied from each changed symbol (step 6), verify (step 7). The built tasks
   this leaves stale are meant to have moved only in their text or context.
   Price them (step 8), then hand code the evidence per task: write
   `.claude/skills-state/sdlc-repair/adopt-<FND>.json` as
   `{qid: {verdict, evidence}}`, `verdict` being `adopt` or `regenerate`. Each
   task gets one `evidence` line naming every moved key and entity/enum its
   stale row lists, the rewritten field and the reviewer's verdict from step 3;
   where the reviewer found an obligation that moved, or did not read the field,
   the verdict is `regenerate`. Name the file in `resolution.summary`; the code
   plan gate applies it with `topo_order.py --adopt-manifest <file>`. <!-- edition-ok: demo edition skips step 8 (SKILL.md Phase 4) -->

Re-run `history_scan.py --check` last: zero fields, or each remaining one named
on the resolution with the reason it is correct.

## Additive mode — author the determined item

The criterion, all four required (SKILL.md Phase 4 states the same list):
**purely additive** (nothing removed, renamed or re-scoped), **fully
determined** (every schema-required field of the new item follows from the
source slice, its siblings and the walk — no decision left), **validator-
provable** (Phase 5 green afterwards) and **the obligation chain closes in
this run** (a TST obliges its `kind: test` task; a work_unit obliges its impl
task and a test or a structured deferral; an entity obliges its traces).

The sequence, for the canonical case — a contract states a branch no test
exercises, so the strategy is missing one TST:

1. Steps 1–2 of surgical on the source (here `TEST-STRATEGY__<cid>.yaml`):
   add the TST — `tst_id` = next id in the shard's sequence, `tier`,
   `component_ref` and `targets_work_units` from the work_unit, `covers` from
   the impl task's `implements`, `directives` / `acceptance` restating the
   contract's `raises` line — then `bump_artifact.py`.
2. Author the realizing `kind: test` task in `TASKS__<cid>.json`: next `TSK`
   id, `implements_tests: [TST-NNN]`, `test_spec` copied from the TST
   (tier / targets_work_units / directives / acceptance / covers), `depends_on` the subject's impl
   task, the impl task of each `reads_outputs_of` producer the TST names, and
   the container's `test_infrastructure` task when one exists
   (checks 27/43/28), `target_files` under the container's test root, one
   acceptance line; then `bump_artifact.py --patch` the shard. A TASKS file
   always takes a patch bump: its minor version gates checks (check 18 from
   1.4), and a minor bump would switch them on for tasks this edit never
   touched — turning a consumable graph red.
3. **Stamp what you authored into, upstream-first**, under the surgical
   checklist's step 5 rules above — here `docs_index.py --stamp docs/TASKS__<cid>.json --upstream
   docs/TEST-STRATEGY__<cid>.yaml --hold-upstream docs/<every-other-recorded-upstream>`,
   the source stamped before the shard that copies it. This mode may claim the
   pair because it WROTE the whole delta between the recorded upstream and the
   current one, which is exactly what a stamp asserts; every other recorded
   upstream still takes `--hold-upstream`, a pair the Phase 2 snapshot already
   listed is still held and named on the close card, and the `re-stamped …`
   printout is read exactly as that step 5 says. Skip it and the shard you just
   authored into is left behind its own upstream and routed to the
   `/sdlc:task <cid> --reconcile` this mode exists to avoid: the TST you wrote
   the task for is an added upstream item the shard already references, so
   the helper marks it `[referenced here]` and never `re-stamp only`.

   When the same walk also EDITED existing TSTs, re-slice each of them after
   this stamp, never before (surgical step 6, still last): `reslice_embeds.py
   --docs-dir docs --tst TST-NNN`. Before the mint's task exists that call
   holds the shard's provenance and prints a `/sdlc:task <cid> --reconcile`
   this mode never owes. `--tst` on the mint itself only checks it, and its
   "nothing to re-slice" is not a provenance refresh: the stamp above is, and
   step 4's `--all --check` is the proof.
4. Refresh the index; verify (below): `reslice_embeds.py --docs-dir docs
   --container <cid> --all --check`, both validators, `doctor.py --quick` —
   bare, exit codes captured. `topo_order.py --scope <cid>` now lists the
   new task as pending; the ledger is not touched.
5. Close `resolved`, `mode: additive`, `artifacts_touched` both files, a
   `source` hop for the strategy and a `downstream` hop for the task shard,
   `downstream_rerun: []`.

A new work_unit follows the same shape one stage earlier (ARCH shard → TST →
test task → impl task with its `interface_contract` copied from the unit),
and it is exactly the case where criterion 4 most often fails — then the mode
is `re-invoke`, and `/sdlc:test <cid>` runs before `/sdlc:task <cid>`.

## Re-invoke mode

This skill does not run other skills. It produces the **exact command
sequence** for the session to print once at close, because those skills are
interviews and the user owns them. A re-invoke never ends the run: the source
is fixed here, the sequence is recorded on the finding, and the next
aggregate starts (`orchestration.md`, "The consolidated handoff chain").

The shape of a sequence, rooted in one artifact:

```
# rooted in docs/API__tasks.yaml; a fix rooted in ARCH__demo-api.yaml starts at /sdlc:test demo-api --reconcile
/sdlc:arch demo-api --reconcile   then   /sdlc:test demo-api --reconcile   then   /sdlc:task demo-api --reconcile
(fallback when a reconcile stops at a structural question: the same skills without --reconcile)
```

- Order the sequence by pipeline position (`prd → ux → design → data → api →
  arch → test → task`), including only the stages the radius actually touches.
- Print the **`--reconcile` forms first** — every consumer stage has one
  (`/sdlc:ux --reconcile`, `/sdlc:design --reconcile`, `/sdlc:data
  --reconcile`, `/sdlc:api --reconcile`, `/sdlc:arch <cid> --reconcile`,
  `/sdlc:test <cid> --reconcile`, `/sdlc:task <cid> --reconcile`: no
  interview, the exact item delta, one confirmation card per class of
  change). Name the container on arch/test/task: `downstream_rerun` is matched
  to files by its commands, and a bare sharded `--reconcile` maps to the
  system file only. When the owed file IS the system one, write
  `/sdlc:task --system --reconcile` rather than the bare form — that is the
  spelling the skill defines for a single named file, and the bare form means
  "walk every stale file". The full interview form comes
  second, as the fallback when a reconcile stops at a structural question.
- **Write `resolution.handoff`** — the walk's conclusion per downstream item,
  for a session that never saw the walk:

  ```yaml
  handoff:
    - artifact: docs/TEST-STRATEGY__demo-api.yaml   # a file an owed command rewrites
      key: demo-api/api/archive-task                # the item as --drift prints it; null = whole file
      note: "now raises NotFound for an unknown id; that branch needs a unit TST covering FR-014"
      basis: measured                               # REQUIRED per note: measured = read
                                                    #   off the artifacts it names;
                                                    #   inferred = the reconcile verifies
                                                    #   it there before it writes
  ```

  Each reconcile reads its notes with `findings.py list --owed-by docs/<file>`
  and offers them as the matching card's position-1 proposal — a candidate the
  user confirms, never a silent write. The `bump_artifact.py --summary` line
  is the other half of the handoff: every reconcile's `--drift` quotes the
  upstream's changelog since its stamp as the "why" — so write that summary
  for the reader who lacks this session.

  **Say how each note was reached.** `basis: measured` means you read it off
  the artifacts the note names (a call site checked against the caller's
  declared order, a field read from the entity); `basis: inferred` means an
  analogy or a precedent you did not verify there. A measured note states
  only the window it measured — its finding's own change — and never claims
  the receiving file's whole delta: write `expect re-stamp only` only when
  that measured window IS the file's whole stamp window, never as shorthand
  for "nothing else moved". A cold reconcile offers a measured note as read
  and VERIFIES an inferred one against the cited artifact before writing —
  one siting recommendation written by analogy was wrong against the very
  files its note cited, and nothing marked it as a guess. Never mix the two
  registers in one note.

  **A note for a held file is a re-invoke.** A surgical or additive fix that
  determines something a held downstream file must still author (a case for a
  TST it holds, a wire in a task graph it holds) owes that file's reconcile,
  so it is not a relabel to record it `re-invoke`: run the surgical steps as
  usual, then write `mode: re-invoke` with the command that file's reconcile
  runs and `sites_considered`, and put the notes in `handoff`. A command
  another open finding already owes joins the same chain once, deduplicated,
  and both findings' notes reach that reconcile. The finding stays `triaged`
  until the reconcile verifies. When the held file only needs to KNOW, name it
  in the `bump_artifact.py --summary` line (its `--drift` quotes it) and leave
  `handoff` unset; `resolution.summary` is for reasoning no downstream file
  needs.

  **Retiring or renaming a token: put the token, never an authored consumer
  list.** When the fix removes or renames a named token, add
  `retired: [<token>, ...]` to the handoff entry — `note` explains WHY, never
  WHICH items still use the old name. `FND-104` named five tests that did not
  contain the retired token and missed five that did, two of them live
  assertions; `FND-107` repeated the pattern for a different token. An
  authored enumeration is a guess dressed as a fact; the literal
  token is a fact, and the reconcile's own sweep of its artifact family
  (`upstream-reconciliation.md` step 3) is what finds the real consumers —
  the same "Token sweep" convention this skill's own surgical mode uses above,
  run on the other side.
- **`/sdlc:test <cid>` before `/sdlc:task <cid>` whenever the fix minted a
  work_unit** (or any new subject): task wires a test task's `depends_on` to
  the impl task of the subject the *test* names (`targets_work_units`, CLAUDE.md
  §12) and of each producer it reads (`reads_outputs_of`). Run task first and the new unit gets an impl task with no test task,
  then test names it, then task has to run again — the double hop.
- Say what each stage will do: every downstream skill already carries the §7
  **upstream-change reconciliation** contract, so on re-invocation it detects
  the changed content hash, classifies the delta (added / removed / modified,
  by id family and by name), and runs a delta-review before its interview.
  That machinery is why repair does not need to drive those edits itself.
- Fix the source artifact first (steps 1–3 of surgical mode) so the
  re-invocations have something correct to reconcile against.
- **Always** record the sequence in the finding's
  `resolution.downstream_rerun` (the queue validator refuses a `re-invoke`
  without one from `findings_file_version: "2"`, and warns below it — so
  compute the sequence before the write and never park an empty one),
  together with the `artifacts_touched` so far, and leave the
  finding `triaged` — not `resolved` — until the user reports the
  re-invocations done or `doctor.py --provenance` prints its
  `can be marked resolved` hint for it. A finding marked resolved while its
  downstream stages are still stale is a lie the next doctor sweep will catch
  anyway.

**There is no `--propagate`.** A flag that walks the chain and re-runs
interviews on the user's behalf would be a chain walker, and it is rejected on
purpose: the interviews are the user's. The most `--propagate` could ever mean
is "reslice + refresh provenance + print the residual re-invoke list" — which
is what the sequence above already is. Nor does the user have to walk it by
hand: each reconcile's `Next:` is the next row of `docs_index.py --stale`, so
the printed sequence walks itself, and the last reconcile routes back to
`/sdlc:repair FND-NNN`, which verifies the hops and closes the finding.

## Verification (every mode, every time)

Run each command **bare** and record the captured numeric exit code — never read
an exit status after a pipe (CLAUDE.md §11). Pass the **system file** of every
touched family: the validators glob their own `__<slug>` siblings, and a shard
path (`--path docs/ARCH__demo-api.yaml`) is refused.

```bash
python "${CLAUDE_SKILL_DIR}/../arch/validate_schema.py" --path docs/ARCH.yaml
python "${CLAUDE_SKILL_DIR}/../test/validate_schema.py" --path docs/TEST-STRATEGY.yaml                  # edition-ok: runs only where test/task ship (below)
python "${CLAUDE_SKILL_DIR}/../task/validate_schema.py" --path docs/TASKS.json                           # edition-ok: runs only where test/task ship (below)
python "${CLAUDE_SKILL_DIR}/../task/reslice_embeds.py" --docs-dir docs --container <cid|TASKS> --all --check   # edition-ok: runs only where test/task ship (below)
python "${CLAUDE_SKILL_DIR}/../task/crosscheck_artifacts.py" --docs-dir docs                             # edition-ok: runs only where test/task ship (below)
python .claude/sdlc/docs_index.py                 # regenerate the index - the PROJECT's copy only; the SESSION's line
                                                  # (a fixer never writes docs/INDEX.yaml); absent -> skip and say so,
                                                  # never the plugin's copy (SKILL.md Phase 5)
python .claude/sdlc/docs_index.py --check         # dangling-reference gate
python "${CLAUDE_SKILL_DIR}/doctor.py" --docs-dir docs --artifact <touched file> [--artifact <touched file> ...] --provenance --json   # validator exits for exactly the touched files (keys as in baseline_checks), never the full sweep; diff its stale PAIRS against `provenance_drift`, pair by pair - never the row count below
python .claude/sdlc/docs_index.py --stale         # human read-out + each row's `re-stamp only` pairs (step 5) and the last drain's pair list (`--json`) - a pair the snapshot already held (checked above) is pre-existing, owed to its own --reconcile - named on the close card, never stamped; never counted against the snapshot itself
```

The `test` and `task` lines run only where those skills ship (demo edition:
skip them, and say so).

Validate **every artifact touched**, not just the source. A surgical edit that
fixes the source and breaks a downstream coverage gate is a worse state than the
one you started in.

Compare against the Phase-2 `baseline_checks`: a validator that was already red
before this repair, and is still red for an unrelated reason, is reported with
its before/after exit codes and explicitly not claimed. Record both numbers.

## Propagation hops in the resolution

Every place the fix had to land is one `resolution.propagation` hop, verified
on disk before the finding closes:

| hop | what it is | how it is verified |
|---|---|---|
| `source` | the artifact whose content was wrong | its skill validator exit 0 |
| `embed` | a task embed copied from the changed symbol | `reslice_embeds.py --check` exit 0 for the container |
| `code` | generated source that `/sdlc:code` will regenerate | the task is listed as `stale` by `topo_order.py` (the regeneration itself is code's job; the hop is verified when the ledger shows it) |

`resolved` requires every listed hop to carry `verified_at` (queue version 2).
This is the rule the FND-016 → FND-023 → FND-034 sequence taught: a fix whose
propagation stopped one hop short came back twice under new ids.

## The resolution write

The session writes each finding's `resolution` block from the worker's
report (SKILL.md Phase 6). The queue's validator enforces rules the example
there does not show, and each one costs a rejected round-trip when learned
by trial (canonical: `FINDINGS.schema.yaml`):

- `hop` is one of `source` (the artifact whose content was wrong), `embed` (a
  write-time copy re-sliced from it), `downstream` (any other artifact the fix
  propagated into — a TST acceptance, an entity trace, a UX shard) or `code`
  (generated source the build re-made). Nothing else — an index refresh is
  not a hop.
- `duplicate_of` is present exactly when `status: duplicate`, and a duplicate
  carries NO `resolution` block. A fix report with `status: duplicate` (the
  CHECK FIRST outcome) is written exactly so; a plan-level duplicate is
  written the same way. A `wontfix` never carries `duplicate_of`;
  say which finding it repeats in `resolution.summary` instead.
- `resolved`, `wontfix` and `deferred` all carry a `resolution` block
  (`deferred` with a `reason`).
- A `resolved` finding stays in the live queue until the next run's Phase 1,
  where `findings.py archive` moves it, whole, to
  `.claude/skills-state/sdlc-archive/findings-NNN.yaml`; `list --id` and
  `reopen` reach it there. One a live finding names in `duplicate_of` or
  `recurrence_of` stays.
- `handoff` (re-invoke only; a note for a held file makes the fix a re-invoke,
  see "A note for a held file is a re-invoke") is `{artifact: docs/<file>,
  key, note, basis, retired}` — `retired` carries the literal token(s), never which items use
  them; `artifact` is a file an owed command rewrites. Warns only on a
  misplaced note or a malformed `retired`.
- `sites_considered` (`{artifact, disposition: edited | resliced | unaffected
  | deferred, reason, how}`, one per checklist artifact) is REQUIRED when
  `symbols_changed` is non-empty or `mode` is `re-invoke`
  (`findings_file_version: "3"`).
- **Raise the floor when clean:** `python "${CLAUDE_SKILL_DIR}/findings.py"
  validate --upgrade` at close instead of hand-stamping `findings_file_version`
  — a no-op already at the floor, refused while any warning remains.

## Handback to codegen

There is no bespoke handback mechanism, and there should not be. Editing a task
artifact changes each affected task's build-relevant content, which changes its
`build_fingerprint`, which `/sdlc:code` already classifies as **`stale`** and
gates at its plan approval (regenerate / keep); a moved provider contract marks
its consumers `ring_recheck`; a PRD or DATA change restales the tasks that
consumed the changed slice through their `context_fingerprint`. The chain closes
itself.

Then the close report's next step is a plain command:

```
Next:  /sdlc:code <cid>          ← in a NEW session
       2 tasks are now stale and will be offered for regeneration.
```

Fresh session for the same reason it always is: `/sdlc:code`'s handoff is its
ledger, not a transcript, as the `code` skill's session-and-limits reference
explains.

## Batching — the recommended loop

Findings arrive in batches, and the cheapest loop treats them that way:

1. `/sdlc:repair --check --no-emit` — pre-flight; nothing recorded.
2. `/sdlc:code <cid>` to a **component boundary**. Findings batch there.
   Continue to the *container* boundary when the blocked cascade is confined
   to the component; stop when a finding blocks later components or two
   findings name one symbol.
3. ONE `/sdlc:repair` over the whole batch — every open finding, in
   stage-wave order, through the localize and fix workers. Surgical and
   additive findings are fixed and re-sliced in-run; set changes fix the
   source and leave their `--reconcile` commands for the close, printed once
   (test before task).
4. The `--reconcile` runs — only when printed: run the first, each names the
   next, and the last routes back to `/sdlc:repair FND-NNN` to close the
   finding.
5. `/sdlc:code <cid>` in a NEW session; at its plan gate: regenerate
   `stale` / `affected`, ring-check `ring_recheck`, silently keep `refreshed`.

Never repair mid-component: the ledger and the breadcrumbs assume the artifact
chain is still while a component is in flight.

When a run's latent rate stays above 1 for two consecutive rounds
(`orchestration.md`, "Convergence"), this loop is the recommendation: stop at
that drain, `/sdlc:code <cid>` in a NEW session, and let the build surface the
findings that matter.
