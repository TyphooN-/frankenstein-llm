# Model-family replacement runbook

Use this for a family-wide retirement, including a planned reduction in
supported roles. Follow [ADR 0010](../decisions/0010-model-family-replacement.md).
[ADR 0011](../decisions/0011-retire-qwen3.md) records the first case and the
hidden dependencies the inventory found. This runbook does not authorize a
service change, new downloads, benchmarks or deletion on its own.

## 1. Freeze scope and collect the inventory

Name the retiring lineage, explicitly preserved families, workloads that must
stay available, migration and rollback owners, maintenance window, and allowed
storage and downtime. Save one before/after ledger in the migration's proof
directory, such as `proofs/manual/model-family-replacement-<id>/`. Start with:

```text
run: decision | host and boot | baseline config and runtime | owner | rollback window
artifact: source@revision | lineage proof | exact paths, bytes and digests | consumers | disposition
consumer: role and caller | old target | replacement or approved withdrawal | gate | owner
stage: input generation | command and exit | receipt location | outstanding blocker
```

Use `keep`, `retire`, or `hold` for each artifact, with a reason. Start with
manifest and configuration reads and a bounded, metadata-only walk of the
actual model roots. Search by old aliases, source repository IDs and literal
filenames. Join verified base lineage and file identity rather than trusting
names, a shared architecture tag, or a publisher's marketing label. Record
unaliased folders, snapshots, all shards, auxiliary weights, partial downloads
and links separately. Leave unknown or shared artifacts in place until their
consumers and ownership are resolved. Count aliases, distinct checkpoints and
physical bytes separately.

| Surface | Check |
| --- | --- |
| Serving | [Router presets](../../llama-models.ini), [catalog](../../config/model-catalog.json), [run defaults](../../config/model-runs.json), wrappers, sidecar env files, and tracked as well as installed user units and drop-ins. Capture the live `/models` IDs, actual service generation/runtime, and active sidecars; the checkout need not describe the running process. Include any directory scanned for models or fallback service. |
| Acquisition | [Artifact inventory](../../config/artifact-inventory.json), [candidate research](candidate-research-inventory.json), download/restore/slot manifests, their builders and ad hoc scripts, installed timers and active transfer jobs. Trace each destination to every writer and completion consumer. |
| Clients and dependencies | Inspect Hermes profiles and local endpoints, client defaults and scheduled consumers, embedding indexes, media graphs, programmatic gates and sidecars. Follow each primary weight, projector, tokenizer, template, draft, adapter and encoder back to all roles using it. Include clients outside this checkout without copying secrets into the ledger. |
| Qualification | [Supervisor](../../verification/qualification-supervisor/run_qualification.py), gate selectors and policy, frozen fixtures, [capability ledger builder](../../verification/local-coverage-foundation/build_capability_ledger.py) and receipt keys. Separate historical evidence from what the next run can select or reuse. |

## 2. Prepare the smallest viable replacement

- Pause new admission for the retiring family; do not requalify sunk-cost
  variants. For each required role, choose an exact source revision, artifact
  set, license, runtime and context. Budget placement per device including KV,
  workspaces and companions, and disk for staging plus rollback.
- Match the client's contract. Chat/tool/vision checks must use the actual
  template, parser and projector; FIM and repository-agent work have separate
  fixtures. For embeddings, build a versioned index with the new model, query
  the matching index and verify retrieval. Equal dimension does not make old
  vectors compatible. Exercise reranking and the ASR/TTS round trip separately
  where affected. For a shared media component, validate the exact graph and
  the role it is intended to retain, not just the presence of the primary weight.
- Admit acquisition and run changed-role qualification through the maintained
  serialized paths. Reuse only receipts that still bind the exact inputs.
  Finish with one of three outcomes per role: replacement passed, withdrawal
  approved, or held. A required role on hold blocks its cutover. Do not point a
  retired name at a new model with different semantics or silently switch to a
  hosted fallback. If the replacement needs a runtime update, verify that
  runtime separately before making it a dependency of the cutover.

## 3. Prepare the cutover and rehearse the checks

- Save the effective config, runtime identity, unit enablement, role routes and
  indexes needed for backout, plus access to the exact known-good weights. Set a
  bake window and an owner who can restore the last authorized serving state.
  If storage cannot hold both sets, plan smaller batches or a verified backup;
  do not assume re-downloading from a mutable source is a rollback strategy.
- Stage the dependent edits together. Retire executable acquisition and restore
  paths first, preserving non-target queue rows and dated source records.
  Reconcile queue totals, state/stamp semantics and supervisor prerequisites;
  regenerate or invalidate stale state by the supported path. Never forge a
  completion stamp. Update serving/sidecar config, callers and scheduled gate
  selectors. A withdrawn capability should say unavailable or retired, not
  pass or runnable against missing weights.
- Compare exact before/after sets and effective values. Non-target routes and
  artifact identities stay the same except for explicitly reviewed dependency
  migrations. Confirm that neither active manifests nor wrappers can still
  select or reacquire retired artifacts. Run the relevant offline checks in
  [Repository checks](../REPOSITORY-CHECKS.md). A documentation link check does
  not validate live routes.
- Inspect the acquisition and qualification plans before execution, from the
  intended checkout. The acquisition plan shows service-owned queue paths; it
  does not validate those manifests or cover independent launchers. Review the
  selected gate set, including specialist roles: passing `--model` can remove
  independent gates from the supervisor's selection.

```bash
python3 verification/local-coverage-foundation/download_service.py --plan
python3 verification/qualification-supervisor/run_qualification.py --plan
```

## 4. Switch, verify and roll back if needed

1. In the approved window, drain affected clients and stop or fence only the
   authorized, identified writers and workloads. Check their units and locks;
   a quiet GPU does not mean a queue or an inference slot has no owner. Hold
   the appropriate exclusion through publication, and recheck the inputs if
   the host rebooted or another owner changed them.
2. Apply the reviewed configuration and follow [service control](OPERATIONS.md#service-control)
   for the affected units. Read back their actual runtime and effective paths.
   Use [checking the backend](OPERATIONS.md#checking-the-backend) for health
   and live inventory: exact expected replacements/preserved IDs present,
   retired IDs absent. Verify sidecars and exercise the approved consumer
   smokes with the actual clients, including a preserved role and a refusal
   for a retired alias. Health and `/models` alone do not prove inference.
3. Compare role outcomes and service observations against the baseline for the
   bake window. Roll back on health failure, an unexpected or missing alias,
   a broken non-target consumer, or thresholds exceeded for errors, latency
   or resource pressure. Record thresholds and window before switching.
   Restore the matched runtime, configuration, index and required weights, then
   read back routes and smoke-test them again. If the old family is no longer
   authorized to serve, use the agreed reduced-service state instead.

## 5. Reclaim storage and close

After successful verification and expiration of the rollback window, recheck
that nothing can load or re-create the retired artifacts. Review an explicit
path/inode allowlist. Resolve links and shared stores, check that no kept
consumer still needs a file, and check for open holders. If staging or retaining
artifacts for backout, keep them outside every model discovery root; moving a
file on the same filesystem does not free its blocks. Never delete by model-name
glob or remove a whole mixed-family cache. Permanently remove only the approved
set, with a recoverable copy if required by the decision.

Read back artifact and link presence and measure free space on the affected
filesystem before and after. File lengths are not freed bytes: hard links,
shared extents, snapshots and open files can retain blocks. Keep the final
ledger with the observed alias sets, role receipts, retired queue identities,
rollback outcome, deleted paths, free-space delta and any held items. After an
interruption resume from the last evidenced stage; a prepared plan, old stamp
or interrupted verdict is not a completed stage.
