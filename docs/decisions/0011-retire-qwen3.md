# ADR 0011: Retire Qwen3-derived models

- Status: Accepted decision; migration and reclamation are not evidenced here.
- Date: 2026-12-04
- Decider: TyphooN (operator direction)
- Process: [ADR 0010](0010-model-family-replacement.md) and the
  [model-family replacement runbook](../reference/MODEL-FAMILY-REPLACEMENT.md)

## Decision

Retire Qwen3-based models, including verified derivatives and components across
Qwen3 variants. Use Qwen4 or newer for new Qwen selections, subject to source,
license, runtime, fit and role qualification. Stop spending qualification time
and storage on Qwen3 candidates that will be discarded. A Qwen4 intake record is
not proof of a working replacement for any role.

Preserve Gemma and every other non-Qwen3 family. Existing Qwen2.5 models are
outside this retirement; the Qwen4-or-newer direction is not authorization to
remove them. Apply the same lineage check to similarly named Qwen image models.
If a non-target workflow depends on a Qwen3 component, preserve its non-target
weights. Validate a compatible replacement for the shared component, or record
the affected capability as blocked until the operator approves how to handle it.

## Lessons from the first inventory

| Finding | Apply next time |
| --- | --- |
| `signal` and `qwopus` were identified as Qwen3.8 derivatives by their preset records, although neither alias says `qwen3`. The `obliterated` and `obliterated-vision` presets shared weights; the vision preset also declared a projector. See the [router presets](../../llama-models.ini). | Join aliases to weight sets and companions. Keep alias counts separate from the number of distinct weight sets and reclaimable bytes. |
| The [RAG store](../../verification/local-coverage-foundation/rag/rag_store.py) and [answerer](../../verification/local-coverage-foundation/rag/rag_answer.py) have model-specific defaults. The [TTS gate](../../verification/tts-local/gate_tts.py) uses Qwen3-ASR to judge generated speech. | Search callers and validators as well as the router. Embeddings may require a new index; speech synthesis and its intelligibility check both need an explicit disposition. |
| The [media policy](../../verification/generative-media/media_policy.py) declares that FLUX.2 Klein reuses Z-Image's Qwen3-4B text encoder. | Follow shared components to all consumers. Removing one encoder can break a different family's workflow even when its primary weights survive. |
| The [pinned WeMM code review](../../verification/candidate-qualification/wemm_remote_code_review.py) records a Qwen3.5 model class under a different publisher's name. | Treat architecture and code inheritance as leads. Surface that dependency and verify checkpoint lineage before assigning the WeMM weights a deletion disposition. |
| The [core queue](../../verification/local-coverage-foundation/download-queue.json), [phase 4 queue](../../verification/local-coverage-foundation/download-queue-phase4.json) and [restore queue](../../verification/local-coverage-foundation/download-queue-restore-router.json) carry Qwen3 entries. The [supervisor](../../verification/qualification-supervisor/run_qualification.py) also expects specific foundational queue totals. | Reconcile mixed-family queues, generated state and gate prerequisites together. Dropping a queue or hand-editing a stamp can strand preserved work or misreport completion. |

These are source findings from planning. At closeout, record the actual alias
and capability dispositions, the proof that preserved workloads still work,
any approved exceptions, and measured storage reclaimed. Keep those results in
the migration's closeout record; this ADR records the decision and why it was made.
