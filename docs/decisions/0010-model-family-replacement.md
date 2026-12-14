# ADR 0010: Replace model families by lineage and capability

- Status: Accepted as the operating procedure; enforcement is per migration.
- Date: 2026-12-04
- Scope: Frankenstein model acquisition, serving, clients, qualification and storage.
- Procedure: [Model-family replacement runbook](../reference/MODEL-FAMILY-REPLACEMENT.md)
- First application: [ADR 0011: Retire Qwen3-derived models](0011-retire-qwen3.md)

## Context

We expect to replace entire families again. One checkpoint can have several
aliases, no alias at all, or an unrelated display name. A workload can also load
another family's encoder, projector or draft model. The INI, download queues,
installed units, client defaults and qualification gates are separate surfaces.
Cleaning up just one of them leaves broken consumers or a way to reacquire the
old weights.

## Decision

1. Scope each retirement by verified checkpoint lineage and exact component
   identities. Record unresolved lineage as a hold. Match names to find leads,
   never to authorize deletion. Keep a preservation list for families and
   capabilities outside the decision.
2. Use one migration inventory to join acquisition paths, installed artifacts,
   active routes, consumers and gate receipts. Give each affected role a
   qualified replacement, an explicitly approved withdrawal, or a blocker.
   Preserve non-target components even when their workflow needs a migration.
3. Stop adding new work for the retiring family. Qualify only the replacement
   roles and changed dependencies, plus smoke checks for preserved consumers.
   Keep [ADR 0002](0002-serialized-functional-qualification.md) in force. A
   download, a router listing or an old pass cannot qualify a changed role.
4. Separate the reversible cutover from storage reclamation. Capture a usable
   backout before publishing the new generation. Remove retired routes and
   reacquisition paths; verify the effective service before reclaiming any
   weights. Keep dated research and receipts, but exclude them from active work
   and current verdicts. Follow [ADR 0001](0001-git-tracked-workspace-without-weights.md):
   track policy and manifests, not weights.

## Alternatives and consequences

- Alias-only cleanup is quick but misses sidecars, renamed derivatives and
  shared components. A filesystem name sweep can delete unrelated weights and
  leave an enabled downloader that restores the old family.
- Full parallel qualification of both families maximizes comparison coverage,
  but spends storage and GPU time on variants already slated for retirement.
  Take a baseline for preserved roles and rollback; do not make requalification
  of discarded variants a prerequisite.
- The staged approach needs a short rollback window and may require temporary
  storage. When there is no compatible, approved replacement, service continuity
  is a separate decision. Removing a gate from the schedule does not count as
  qualifying its capability.
