# Opt-in bounded Hermes tool-free role gate

This implementation is separate from default qualification. `STEPS`, default
scope, candidate-policy and the 32 GiB/two-quiet-poll resource floor are unchanged.
Strict unwaived admission remains the default. The only opt-in exception described
below is the user-authorized `kernel-build` class for this role gate alone.
The gate does not load, unload, restart, select another resident model, offer tools,
read Hermes configuration/credentials, or activate any helper route.

## Safe preview

From the checkout containing this implementation:

```sh
python3 -B verification/qualification-supervisor/run_qualification.py --plan --gate hermes-tool-free-roles --model heretic
```

Preview only reads the configured alias and versioned case file. It performs no
HTTP requests, reservation, preflight waits, state/cache writes or inference.
Exactly one model and only this gate must be selected. It cannot join the default
scope, migrate legacy passes or request multiple stability runs.

## Admission and future authorized execution

Do not execute while another qualification owns the canonical primary checkout's
`verification/qualification-supervisor/qualification.lock`. A worktree resolves
that same cooperative lock via Git's common directory, rather than locking its
own unrelated path. Lock ownership/path identity is rechecked around every case.

Managed-router membership requires an exact `llama-router.service` cgroup path
component in well-formed v1/v2 records, including legitimate descendants; unit
prefixes/suffixes and malformed records cannot hide an inference conflict. The
shared membership implementation is a pinned role source: missing or changed
bytes invalidate admission/reuse, including changes during responses.
Signal/fatal shared-state publication requires the currently owned lease.
Publication authority is cleared before deterministic descriptor closure on
normal return, interruption and errors, even when a traceback is retained.

The operator must arrange **idle clients for the entire run** and separately
review a sanitized `hermes-role-admission/1` JSON document. The required fields are:

- `schema`: `hermes-role-admission/1`
- `model`: the exact selected alias (initial candidate: `heretic`)
- `endpoint`: `http://127.0.0.1:8080`
- `hermes_source`: absolute path to the reviewed source checkout, not Hermes home
- `idle_clients`: literal `true`, reflecting an actual operator handoff
- `expires_at`: integer Unix timestamp; must remain unexpired through completion
- `case_sha256`: SHA256 of the current `hermes-role-cases-v4.json`
- `expected_identity`: the exact JSON identity returned by
  `hermes_role_runtime.observe_serving(canonical_root, hermes_source, model, get)`

### Recovered-base source and harness binding

The v4 fixture binds current Hermes base
`71d34bad1045610252eda02ee79549436896e784`, the restored bounded-helper
overlay, and the conservative 348-file in-repository import closure. The guarded
current-base actual-caller proof observes no new production imports outside that
closure. Only `agent/codex_headers.py` and `hermes_cli/config_defaults.py` caller
hashes changed from v3; upstream changes are preserved. Tests and gate modules
are not caller sources; gate implementation sources are bound separately. This
is not a claim about arbitrary future plugin code. V1, v2 and v3 remain immutable
historical inputs. The 12 v4 case contents are identical to v3, including the
actual sorted profile requests; schema, wire ABI, model, sampling parameters and
budgets are unchanged. V1/v2/v3 receipts cannot authorize this source contract.

Every caller file still undergoes its declared content-hash check and stable
before/open/after stat checks. Admission stores its content SHA256 plus a
canonical SHA256 commitment to the complete identity (absolute path, device,
inode, size, mtime and ctime). This avoids repeating long absolute paths across
the closure without dropping identity fields or raising the 131072-byte
admission limit. Same-content inode replacement and another hardlinked root
still invalidate the identity.

The integration harness retains real public `call_llm`/`async_call_llm`, real
config loading, and real title/profile/CLI consumers. It guards lower ordinary
provider, credential and relay boundaries, checks guard installation, and tracks
hits outside consumer exception handlers. Injected ordinary-path controls must
fail the harness even when a consumer catches the sentinel and returns a refusal.
Wire and refusal proof runs through the maintained runner/home guard in a private
offline network namespace with source-bound run receipts; it is not live model
qualification or permission to activate a route.

### Kernel-compile-only exception (separate admission version)

The unchanged `hermes-role-admission/1` schema has exactly the fields above and
permits no conflict exceptions. It cannot be used with `--allow-kernel-compile`.
For an independently authorized kernel compile exception, review a separate
`hermes-role-admission/2` document with **all the same fields and constraints**,
except that `schema` is `hermes-role-admission/2`, plus exactly this additional field:

```json
"allowed_conflicts": ["kernel-build"]
```

That list must contain exactly the one literal string, once. Missing/empty lists,
other names, duplicates, wildcard permissions, wrong shapes and extra fields
refuse. Version 2 requires the explicit CLI flag; the flag requires version 2.
Neither can silently upgrade version 1 or infer permission from the environment.
Every nonempty inherited `WAIVED_CONFLICTS` set still refuses, including one
containing only `kernel-build`; the implementation never changes that global set.

The exception admits only `kernel-build` records whose kernel task name is in the
explicit `KERNEL_COMPILE_COMMANDS` allowlist. A kernel-named cwd alone is never
compile proof: downloads, package managers, unknown tasks and shell/python drivers
remain blockers. Role preflight and both supervisor quiet polls share the same
predicate; the legacy cwd-based classification and ordinary gates remain unchanged.
`inference`, `download-queue`, the 32 GiB memory floor, two consecutive admitted
polls, candidate-policy, input readiness, idle-client handoff, exclusive canonical
lock, exact serving/caller identity, case criteria and bounded wire/deadlines all
remain required. The kernel build is user-owned and must not be signaled.
The policy is labeled `kernel-build-only-exception` in role state and receipts,
including raw evidence; candidate-policy records `allowed_conflicts`. Its quiet
polls and role claims explicitly do **not** establish clean/unwaived-host proof,
even if no kernel task is observed. `--plan --allow-kernel-compile` only reports
the requested policy; it is not contract validation, permission or admission.

Identity preparation is an independently authorized **read-only metadata** step,
not admission or qualification. `get` must use the bounded transport's GET paths
(`/models`, `/props?model=ALIAS&autoload=false`) and strict JSON decoding. No actual
identity or idle handoff is fabricated by this checkout. Review the resulting
identity and the complete contract bytes, then independently retain the digest.
Passing a freshly calculated digest without reviewing the document is not an
independent acceptance step.

The identity binds the actual loopback listener owner, managed router and sole
child PID/start time, executable SHA256 and mapped library SHA256, exact child
argv digest, effective canonical preset, actual mapped weight artifacts, served
sampling defaults/template, and the frozen real caller sources. Necessary missing,
deleted, replaced, inaccessible or ambiguous provenance refuses admission.
Only the selected resident text-only single-slot model can run. Alias/path,
sampling, template, case, source, lease, contract-expiry and admission checks occur
before and after each request and on cache reuse.

Only after independent source review, natural release of the current owner,
positive maintained preflights, a reviewed unexpired contract, resident candidate,
and explicit execution authorization:

```sh
python3 -B verification/qualification-supervisor/run_qualification.py \
  --gate hermes-tool-free-roles --model heretic \
  --role-contract /absolute/path/to/reviewed-role-admission.json \
  --role-contract-sha256 "$REVIEWED_ROLE_CONTRACT_SHA256" \
  --confirm-idle-clients --requalify
```

The digest variable must hold the exact reviewed 64-character lowercase SHA256.
This is a future execution command, not evidence that execution occurred. Do not
use a supervisor-free custom router command. Candidate-policy and maintained input
and quiet-host checks still run inside owned locking. Refusal is not a waiver.

For the kernel-only exception, after the same authorization/review/handoff steps,
use the separately reviewed **version 2** document and its independently retained
digest, adding only the explicit flag:

```sh
python3 -B verification/qualification-supervisor/run_qualification.py \
  --gate hermes-tool-free-roles --model heretic \
  --role-contract /absolute/path/to/reviewed-role-admission-v2.json \
  --role-contract-sha256 "$REVIEWED_ROLE_CONTRACT_SHA256" \
  --confirm-idle-clients --allow-kernel-compile --requalify
```

The flag is rejected for every other/default gate, mixed scopes, legacy-pass
migration and multi-run role qualification. It is not a global host waiver or
permission to load weights, run another gate, change services or activate a route.

## Wire and receipt contract

The 12 immutable cases cover title JSON, profile description JSON, plain-text
extraction and drafting: three cases per role including grounded, missing/ambiguous
or malformed, and adversarial source text. The four caller source hashes pin the
older reviewed helper port; a newer port needs independent contract/version review,
not silent acceptance or changing live source to match this measurement.

The body matches the real helper: only `model`, text-only `messages`, `max_tokens`.
Title/extraction/drafting use 512 tokens; profile uses its real caller's 400-token
budget. No temperature, tools, response-format or reasoning overrides are added.
Served generation defaults are fingerprinted instead of silently changing them.
Qualification adds `?autoload=false` to the completion path as a residency safety
restriction; this query is not an identical URL to the helper's ordinary endpoint.
It prevents auto-load but is not an exclusive inference-slot reservation.

The standalone stdlib transport uses literal loopback, fixed paths, a single
15-second absolute deadline per request, bounded headers/body, no credentials,
proxy, redirect, retries, compression, background transport workers or cloud
fallback. Only content-length JSON framing is accepted. Unsupported framing fails
closed. Completion decoding rejects malformed/duplicate/nonfinite JSON, another
model, tool/function calls, refusal, unfinished/truncated, empty or oversized text.
The deterministic case criteria reject wrong schemas/facts and structured wrappers
for plain-text jobs; lexical criteria are not a general semantic or security judge.

The maintained `run_cached(admit=...)` API owns the per-model receipt. The separate
`hermes-tool-free-roles/1` namespace cannot reuse router-functional/legacy passes.
Raw bounded responses are stored separately with request digests and are marked
ineligible for qualification. Reuse requires all roles/cases/protocol verdicts,
unchanged inputs and the raw artifact content identity. A real retest revokes the
old reusable pass before dispatch; failed/inconclusive/crashed retests cannot
resurrect it. A refusal before dispatch preserves the prior receipt.
The explicit policy, pinned contract digest and source identities participate in
the role cache key; strict and kernel-exception passes cannot cross-promote.
Admission and contract/source bytes are rechecked after metadata observation and
after pass publication. Late changes refuse reuse or revoke a newly published
pass as inconclusive; raw/result integrity checks are not bypassed by the exception.

Exit codes: 0 role fixture pass/reuse; 1 role criteria/protocol failure (or failed
candidate policy); 75 no-dispatch admission/input/ownership refusal; 76 no model
verdict after dispatch, failed final publication (including cached-result terminal
publication), transport timeout, late conflict/input change or cancellation.
Cleanup closes only the owned flock/receipt fd/socket. It never unloads, signals a
router process, or issues a shared HTTP stop request. Receipt writes first fsync a
persistent `.pending` reuse fence. The fence stays through the post-publication
checks and terminal supervisor-state publication, under both receipt lock and
canonical lease. Failed fsync/rename, failed demotion, cancellation or terminal
publication failure leaves the fence in place: another Store or restarted process
cannot reuse the physical `passed` record. `Store.read()` exposes that record for
diagnostics; only `Store.reuse()` decides eligibility. An existing fence is synced
again before a retry can write or dispatch. A pre-dispatch refusal preserves the
old receipt and any prior failure fence; `last_pass` remains historical only.
Only a completed lifecycle unlinks the fence, as its last IO operation. The unlink
is deliberately not followed by a directory fsync: a crash that restores the fence
merely requires a safe retest, while no fallible sync can follow eligibility release.
Storage failure can prevent progress; no successful demotion-write cleanup is assumed.
Socket close cannot prove that remote server computation has already ceased; an
operator must re-establish idle clients.

## Offline proof and limitations

```sh
python3 -B -m unittest discover -s verification/qualification-supervisor -p 'test_hermes_role*.py'
python3 -B -m unittest discover -s verification/qualification-supervisor -p 'test_*.py'
git diff --check
```

Tests use real disposable files/locks and synthetic bounded completion bytes,
disposable proc metadata, and a real UNIX socketpair for HTTP fragmentation/cleanup.
They do not perform model inference or certify a real model. Runtime identity
intentionally over-invalidates across process restarts. Large weights retain the
maintained trusted-filesystem metadata identity, not a new full GGUF checksum.
Mapped libraries are content-hashed on observations; this can add CPU/I/O cost.

A healthy router, no recorded step, zero GPU activity, idle `/props`, successful
metadata GET, or matching receipt is **never a reservation**. `flock` excludes only
cooperative supervisors, not arbitrary HTTP clients; observation cannot detect every
client request between polls. Operator idle-client handoff remains necessary.
A fixture pass is not load/coherence/unload proof, ranking/best-model evidence,
security/approval/vision/tool authority, broader prompt-injection safety, or helper
activation. No integration, inference, commit or push is part of offline delivery.
