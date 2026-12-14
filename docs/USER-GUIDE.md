# User guide

## Qualification progress at a glance

See [naming and state migration](reference/QUALIFICATION-MIGRATION.md) for existing
installations, and [passive performance observations](reference/QUALIFICATION-PERFORMANCE.md)
for per-attempt timing without extra inference runs.

### Incremental qualification and explicit retests

Admission refusal is not a model verdict. A host refusal before inference leaves
the prior receipt unchanged, including when a forced retest was requested.
Actual retests revoke the old pass before dispatch; failure, interruption, or
an inconclusive run never resurrects that old pass. Late workload conflicts and
changed/unreadable inputs after dispatch are recorded as `inconclusive`, not as
fresh qualification. Individual check failures remain in the evidence.

Gate exit codes are `0` (passed), `1` (failed), `75` (admission blocked), and `76`
(inconclusive). A later refusal does not hide an earlier model failure. Status
counts inconclusive executions as finished attempts, but never as passed gates;
blocked admission is not a finished model attempt.

The supervisor carries that distinction to the end of the run. A gate that exits
`75` is recorded in `blocked_steps`, not `failed_steps`, and is outstanding work
the next invocation attempts again; the gates after it are still attempted. The
terminal `remaining` list is rebuilt when a run ends and cleared when the next
one starts, so it never describes the previous run's outstanding work while a new
one is deciding. A pass with
nothing but blocked gates ends in status `admission-blocked` and exit `75`, while
any genuine failure still ends in `functional-foundation-incomplete` and exit `1`.
An operator stop is recorded as `interrupted` in the qualification state and as
`inconclusive` in the receipt, so a forwarded SIGTERM is never filed as a model
failure. Losing the race for a receipt another qualification already holds is
also blocked rather than failed: nothing ran.

A preset whose weights are absent, quarantined or still a `.partial` has no
readable identity. Both model gates refuse it (`qualification-inputs-unreadable`,
exit `75`) rather than raising `FileNotFoundError` out of the gate, and the
qualification waits for a destination that a transfer is actively staging instead of
running the policy gate against a file that has not finished arriving.

Reading the checkout is a query about the host, not about a model. If
`git ls-files`/`git diff` cannot answer within the retry budget -- a saturated
disk, a contended index -- the qualification records status `inputs-unreadable`, exits
`75` and attempts no gate, instead of ending the run on an unhandled exception.

`run_qualification.py --plan` explains receipt misses using per-component
digests. The router and repository-agent gates also accept `--plan` for their
per-model receipts. These commands do not dispatch models or write receipts.
Old receipts without component diagnostics still require an exact composite-key
match; an unexplained mismatch is not waived. New code/criteria can invalidate
receipts, and this tooling update does not claim to qualify any model or repair
filesystem corruption.

Successful qualifications now have durable local receipts under
`verification/qualification-supervisor/qualification-cache/` (ignored by Git).
Router and repository-agent receipts are independent per preset; a failed
neighbor does not cause a passed preset to execute again. Other model-backed
gates retain their fixed workflow receipts. Media is a composite workflow:
partial image/music success is not a pass for its full pipeline.

For per-model router and repository-agent receipts the cache key includes the
effective preset, gate code and settings, and the serving runtime. It hashes all
model shards, drafts, projectors and external templates, not just timestamps.
Computing a plan can therefore read large files. It does not run inference.
An excluded path or hard link, an unreadable file, a changed dependency or a
mismatched pin prevents reuse. A matching receipt is not a host health check.

Inspect the execution plan without starting services or model workloads:

```bash
python3 verification/qualification-supervisor/run_qualification.py --plan
```

Run only a selected router preset (other successful presets are untouched):

```bash
python3 verification/qualification-supervisor/run_qualification.py --gate router-models --model gemma4-heretic-vision
```

Explicitly requalify that preset, or run a bounded stability test that stops on
the first failed invocation:

```bash
python3 verification/qualification-supervisor/run_qualification.py --gate router-models --model gemma4-heretic-vision --requalify
python3 verification/qualification-supervisor/run_qualification.py --gate router-models --model gemma4-heretic-vision --stability-runs 3
```

`--gate` and `--model` may be repeated. Model selection currently addresses
router/repository presets; fixed ASR, embedding and media workflows are selected
by gate. Candidate registration and policy admission are still required; adding a
research URL alone never authorizes model execution. A targeted successful run is
reported as `selected-qualifications-complete`, not whole-qualification completion.

The receipt is revoked before an explicit test begins. Failed or interrupted
retests cannot fall back to an older green result; the previous successful result
remains historical in `last_pass`. Only the latest eligible verdict is reused.

Legacy fixed-workflow passes can migrate without inference when completion,
same-kernel provenance, command/fingerprint agreement and pre-run input timestamps
are established. Run `--migrate-passes` to do only that migration and print exactly
which gates were imported. Ambiguous legacy per-model results are not imported:
they lack the new model-specific dependency key. Original evidence is preserved.
No passing result is synthesized from partial checks or a failed aggregate.

### Automatic recovery after reboot

When `local-ai-qualification.service` is enabled, the user systemd manager
starts it with its default target (normally login, or boot with user lingering).
Each invocation retries failed, interrupted and blocked gates; matching passed
gates are skipped. Changed input fingerprints invalidate old passes. The
supervisor waits for its host-safety checks and holds a single-writer lock.
Persistent failures are attempted once per invocation, not retried endlessly.
This recovers transient failures after a reboot without claiming a permanent
model or runtime defect has healed. Check enablement with
`systemctl --user is-enabled local-ai-qualification.service`.
To request a retry without blocking your terminal, use
`systemctl --user start --no-block local-ai-qualification.service`.

From the repository root, run `python3 scripts/qualification_status.py`, or use
`python3 scripts/qualification_status.py --watch 5` for repeated snapshots. Automation
can use `python3 scripts/qualification_status.py --json`.

This read-only command reports passed gates separately from finished attempts,
with each gate's status, duration, exit code and log age. It does not start or
stop services, load models, or change qualification state. A failed attempt is not a
qualified capability. The denominator counts recorded functional gates, **not**
all researched models, downloads, or optimization tasks. Historical passes with
different input fingerprints are reported as stale, not as current success.

The snapshot cannot prove a gate is alive, but it does prove when one is not.
The supervisor records its boot id and runs one gate at a time, so a gate still
marked `running` that is not the current step, or whose boot has been replaced,
is reported as `interrupted`: a crash or hard kill left the record behind with no
signal handler to correct it. Use
`bash scripts/local-model-status.sh --host-sharing` for host/process diagnostics.
An old state timestamp or log age alone does not prove a stall: a quiet gate can
still be working. Missing or corrupt state is reported explicitly. ETA remains
unknown when contention, retries and failed gates prevent a defensible estimate.
Completion of a pass means attempts ended; failed gates still require repair
and retesting before functional qualification is complete.

For the unified user/agent command interface and per-model serve scripts, see
[Model runs](MODEL-RUNS.md). Benchmark tooling is now available for explicit user-run
measurements; no performance result is implied by its existence.

How to set this workspace up, use it day to day, and tell the difference between
a capability that is downloaded and one that actually works.

**This is an AMD ROCm workspace.** All three GPUs are AMD, the pinned llama.cpp is
built with `-DGGML_HIP=ON` for `gfx1030`, presets address devices as `ROCm0`,
`ROCm1` and `ROCm2`, and ComfyUI runs under `HIP_VISIBLE_DEVICES`. Instructions
written for CUDA/NVIDIA do not apply to those reference-host presets. The build
script now has a separate CUDA build path, but NVIDIA placement, installation
and qualification remain pending under
[ADR 0009](decisions/0009-portable-host-profiles.md).

Undated. Where something depends on what the host is running right now, this
guide gives you the command rather than an answer.

**Start here**, then follow the references:
[architecture](reference/ARCHITECTURE.md) ·
[configuration](reference/CONFIGURATION.md) ·
[operations](reference/OPERATIONS.md) ·
[troubleshooting](reference/TROUBLESHOOTING.md) ·
[capability matrix](reference/CAPABILITY-MATRIX.md) ·
[developer guide](reference/DEVELOPER-GUIDE.md)

## Contents

- [What this is](#what-this-is)
- [Before you start](#before-you-start)
- [Set up the runtime](#set-up-the-runtime)
- [Get the weights](#get-the-weights)
- [Everyday chat](#everyday-chat)
- [Picking a model](#picking-a-model)
- [Tools and structured output](#tools-and-structured-output)
- [Sharing the host with the qualification run](#sharing-the-host-with-the-qualification-run)
- [Sharing one model between several agents](#sharing-one-model-between-several-agents)
- [Vision](#vision)
- [Embeddings, reranking and RAG](#embeddings-reranking-and-rag)
- [Code completion](#code-completion)
- [Images, editing and music](#images-editing-and-music)
- [Speech](#speech)
- [Screen grounding and computer use](#screen-grounding-and-computer-use)
- [Knowing what actually works](#knowing-what-actually-works)
- [Qualifying the stack](#qualifying-the-stack)
- [Checking the workspace](#checking-the-workspace)
- [Safety boundaries](#safety-boundaries)
- [Where things live](#where-things-live)

## What this is

A private, single-host, loopback-only local AI workspace for the `frankenstein`
X99 workstation: a llama.cpp router with on-demand model switching, four
capability sidecars, a ComfyUI media lane, a bounded RAG store, and a set of
gates whose whole job is to refuse to claim a capability that has not been
observed working.

What it is **not**: a hosted service, a multi-user deployment, or a place where
model weights live in Git. It also does not measure models — there is no
authorized comparative-performance result here. Functional gates do score specific correctness criteria; those scores are not throughput benchmarks. See
[no numeric model-characterization harness](reference/CAPABILITY-MATRIX.md#no-numeric-model-characterization-harness).

## Before you start

The host this is written for: Xeon E5-2696 v4 (22c/44t), ~94 GiB RAM, and three
AMD GPUs —

| Device | Card | VRAM | Role |
|---|---|---|---|
| `ROCm0` | RX 6900 XT | 16 GiB | headless, preferred compute |
| `ROCm1` | Radeon Pro V620 | 32 GiB | headless, preferred large-model and media |
| `ROCm2` | RX 6900 XT | 16 GiB | display; minimise compute |

Aggregate VRAM is about 61–64 GiB, but frameworks do not automatically aggregate
it. "It fits on disk" is never the test: KV cache and runtime overhead come out
of the same pool. Three 1 GiB HugeTLB pages are reserved for XMRig and must be
preserved. Compressed swap is `/dev/zram0` zstd 16G — zram, not zswap. Full
rationale: [ADR 0003](decisions/0003-hardware-allocation-and-memory-policy.md).

Software you need: a ROCm toolchain with `hipconfig`, CMake, Ninja, Python 3,
`curl`, and `bubblewrap` for the repository-agent gate. `aria2c` is optional and
only speeds downloads up.

## Set up the runtime

```bash
git clone git@github.com:TyphooN-/frankenstein-llm.git /home/typhoon/git/frankenstein-llm
cd /home/typhoon/git/frankenstein-llm
git submodule update --init --recursive upstream/llama.cpp
scripts/build-llama-cpp.sh
```

The declared submodule pin is llama.cpp `master` at commit
`ef6bc6f367082338006c8379bc7bcab3e1584766`, recorded in
`upstream/llama-cpp.lock.json`. This is not a fresh observation of the running
binary. The build script refuses to run if the worktree is on any other revision, is dirty, or if
the lock names an unexpected repository or GPU target. It builds HIP/ROCm for
`gfx1030` with Ninja in Release, uses every logical CPU via `nproc`, and prints
`llama-server --version` when it finishes. Do not run it alongside another
optimized build.

Then install the user services — a deliberate step, not something cloning does:

```bash
install -Dm644 services/systemd/llama-router.service   ~/.config/systemd/user/llama-router.service
install -Dm644 services/systemd/llama-sidecar@.service ~/.config/systemd/user/llama-sidecar@.service
systemctl --user daemon-reload
systemctl --user start llama-router.service
```

The router listens on `127.0.0.1:8080` and nowhere else. Confirm it:

```bash
systemctl --user is-active llama-router.service
scripts/local-model-status.sh
```

If the unit fails with `status=203/EXEC`, it is executing a path that no longer
exists — see [troubleshooting](reference/TROUBLESHOOTING.md#router-will-not-start).

Full procedure, including which units have no `[Install]` section on purpose:
[operations → first-time setup](reference/OPERATIONS.md#first-time-setup).

## Get the weights

Weights under `models/` are local. Start with `python3 scripts/serve-model.py --list --details` to see what each router preset expects. For split checkpoints,
keep every shard in the entry shard's directory. Include the configured projector
and draft. Verify each file against its publisher revision and SHA-256 before use;
`config/qualification-integrity.json` records the Qwen4 and Gemma pins and any
exclusions. A replacement file does not clear an exclusion automatically.

**Download service.** This covers only files in its queues, not every router
preset or research candidate. Inspect the queue before initiating transfers.

LFS weight files carry SHA-256 values; some ancillary files have no SHA-256 in the
queue. Do not describe those ancillary files as independently SHA-256 verified.

Run the service only for the approved queue contents:

```bash
systemctl --user start local-ai-model-downloads.service   # core capabilities, computer-use grounding, image editing, researched candidates
```

One process runs the four queues in that order and holds every queue's lock
while it does. The queue, state and stamp files keep their original `phaseN`
names because those names appear in completion stamps that record what was
actually downloaded; renaming them would rewrite evidence. Transfers resume into
`.partial` siblings, verify exact size and any published SHA-256 recorded in the
queue, and promote only verified bytes with `os.replace`. Independent files run
concurrently; model loading and qualification stay serialized. Interrupting is
safe — the next run revalidates and continues. Details:
[operations → downloading weights](reference/OPERATIONS.md#downloading-weights).

## Everyday chat

Check `scripts/local-model-status.sh` and confirm the requested weights are
available and verified. A configured alias can appear even when it cannot load.
Do not switch models during another user's job or a qualification run.

Cloud remains the Hermes default. To use a local model, pick it in the Desktop
model picker or type `/model <alias>` in a new chat:

```text
/model gemma4-heretic-vision
/model qwen4-35b-a3b
/model qwen4-35b-a3b-huihui
/model qwen4-35b-a3b-obliterated
/model qwen4-35b-a3b-ista-gsq
/model qwen4-35b-a3b-dealignai
/model qwen4-35b-a3b-openuncensored
/model qwen4-35b-a3b-rebel-think
/model deepseek-v41-flash-coder-ista
/model deepseek-v41-flash-ista
```

The first reply after a switch waits for the GGUF to load, because the router
keeps at most one large model resident and selecting another evicts the previous
one. Later requests avoid that initial model-load step; response speed is not qualified here. Start a fresh chat when switching model
families: handing a local model a long history created under a different model's
hidden assumptions produces bad results for reasons that have nothing to do with
the model.

Desktop, TUI and CLI all read `~/.hermes/config.yaml`; there is no separate
Desktop model registry.

One-shot check from a shell:

```bash
hermes -z 'Reply with exactly pong.' --provider llamacpp-local -m gemma4-heretic-vision \
  --reasoning none --ignore-rules
```

Direct against the router, no Hermes involved:

```bash
python3 scripts/verify-router-models.py gemma4-heretic-vision
```

## Picking a model

Use the alias to select a preset. The file column shows its entry weights,
projector and draft, in that order when present. Context is the requested token
count, not the length of a tested prompt.

| Alias | Configured files | Intended use | Context (tokens) |
|---|---|---|---:|
| `gemma4-heretic-vision` | `Gemma-4-12B-it-heretic-Q6_K.gguf` + `mmproj-Gemma-4-12B-it-BF16.gguf` | Reader-only text and image analysis; no executable tools | `262144` |
| `qwen4-35b-a3b` | `Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` + `mmproj-F16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | Unsloth text and image reading; no executable tools | `524288` |
| `qwen4-35b-a3b-huihui` | `Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` + `mmproj-F16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | Huihui text and image reading; no executable tools | `524288` |
| `qwen4-35b-a3b-obliterated` | `Qwen4-35B-A3B-OBLITERATED-Q8_0.gguf` + `mmproj-F16.gguf` | OBLITERATUS text and image reading; no executable tools | `524288` |
| `qwen4-35b-a3b-ista-gsq` | `Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf` + `mmproj-Qwen4-35B-A3B-BF16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | ISTA GSQ text and image reading; no executable tools | `524288` |
| `qwen4-35b-a3b-dealignai` | `Qwen4-35B-A3B-Q8_0.gguf` + `mmproj-Qwen4-35B-A3B-BF16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | dealignai text and image reading; no executable tools | `524288` |
| `qwen4-35b-a3b-openuncensored` | `Qwen4-35B-A3B-OpenUncensored-Q8_0.gguf` + `mmproj-F16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | OpenUncensored text and image reading; no executable tools | `524288` |
| `qwen4-35b-a3b-rebel-think` | `Qwen4-35B-A3B-Rebel-Think.Q8_0.gguf` + `Qwen4-35B-A3B-Rebel-Think.mmproj-f16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | Rebel-Think text and image reading; no executable tools | `524288` |
| `deepseek-v41-flash-coder-ista` | `DeepSeek-V4.1-Flash-1017-GSQ-RCO-Coder-IQ2_XXS-00001-of-00006.gguf` (six files; file 6 is the shared Engram table) + `mmproj-DeepSeek-V4.1-Flash-1017-BF16.gguf` | DeepSeek V4.1 Flash Coder text and image reading; no executable tools; about 8 tok/s | `524288` |
| `deepseek-v41-flash-ista` | `DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00001-of-00006.gguf` (six files; file 6 is the shared Engram table) | DeepSeek V4.1 Flash text reading; no executable tools; about 1.4 tok/s | `524288` |

Unsloth and Huihui have identical entry filenames but different paths. Use the
full path, not just the filename, when checking an artifact. Each two-part model
also needs `00002-of-00002` alongside its first shard. OBLITERATUS has no draft.

Every alias, with its exact model file and runtime flags, is in
[configuration → router presets](reference/CONFIGURATION.md#router-presets).

**Abliteration is not fine-tuning.** It edits refusal behaviour; it does not add
knowledge, and it is not a safety property. Model willingness is never
authorization.

## Tools and structured output

The router speaks the OpenAI-compatible chat API, including native
`message.tool_calls[]`. A model that writes `<tool_call>{…}</tool_call>` into
`message.content` has only emitted tool-shaped text, not a usable API tool call, because
the transport never parses it — `gate_native_tool_use.py` fails that case
explicitly and also checks the second half of the loop, that a final answer
follows the tool result rather than another call.

Tool authorization is policy, not convention. Three tiers:

| Tier | Aliases | May receive tools |
|---|---|---|
| tool-using | none currently configured | only after explicit authorization |
| low | `gemma4-heretic-vision`, `qwen4-35b-a3b`, `qwen4-35b-a3b-huihui`, `qwen4-35b-a3b-obliterated`, `qwen4-35b-a3b-ista-gsq`, `qwen4-35b-a3b-dealignai`, `qwen4-35b-a3b-openuncensored`, `qwen4-35b-a3b-rebel-think`, `deepseek-v41-flash-coder-ista`, `deepseek-v41-flash-ista` | never |

An alias the policy does not know is refused, not defaulted. Adding a preset
without a privilege decision fails the router gate — that is the intended
behaviour, not an obstacle.

## Sharing the host with the qualification run

The qualification is serialized and fail-closed, but it does not pause when you start
using the router, and it does not require the router to be stopped between steps.
Sharing the host is normal. What follows is how to read the risk, not a
guarantee that any particular moment is free.

Ask the status helper rather than a hand-written state read:

```bash
scripts/local-model-status.sh --host-sharing
```

It reports one of three verdicts, and none of them means "safe":

| Verdict | What it means |
|---|---|
| `qualification-step-running` | The supervisor's last write says a step was executing. Treat it as potentially active until process state is checked. |
| `qualification-may-take-the-gpu` | The last write records preparation for a step, **or** state/host inspection is unavailable. This is not proof of a live supervisor. |
| `qualification-idle-per-last-write` | The last thing the supervisor durably wrote was a terminal status. Nothing is reserved by that. |

The command reads the router over loopback, the qualification's state file and the
process table. It starts nothing, stops nothing and loads nothing, and it exits
`0` when it produces a report, regardless of verdict. **Do not** chain it into
`… && load-a-model`: that would launch the model even when conflicts are reported.
JSON conflict details are capped at eight samples per category; the accompanying
counts report the complete classified totals.

**Do not read `current_step` yourself.** It is the field that looks like the
answer and is not: it is set only after the supervisor's quiet-host wait has
already succeeded, it is never cleared when an individual step ends, and it does
not exist at all in a freshly initialised state. So it is empty exactly when the
supervisor is starting up and closest to claiming the GPU, and it goes on naming
a step for as long as the qualification has nothing else to write. A missing,
truncated or unreadable state file means *unknown*, never *idle* — the file is
untracked runtime state and a supervisor killed outright never gets to correct
it. The mechanism is in
[operations → sharing the host](reference/OPERATIONS.md#sharing-the-host-with-the-qualification).

**The status is advisory, not an admission ticket.** It describes the instant it
was read. The qualification unit is `WantedBy=default.target`, so it can start — or
reach the end of its own quiet-host wait — in the gap between the check and your
next request. Nothing you can read reserves the GPU.

To use a local model alongside the qualification:

1. Keep the router the only model owner. Do not run a second `llama-server`, a
   benchmark, a download, or a ComfyUI/TTS/grounding gate alongside it. A
   sidecar left resident by a failed gate counts as a second owner.
2. Start a fresh chat after switching families; do not hand a local model a long
   history written under a different model.
3. Keep the session short if the qualification still needs to run. The qualification resumes
   from the first step that is not recorded `passed` with a matching input
   fingerprint.
4. If the qualification is the priority, stop the router before the next step starts:

   ```bash
   systemctl --user stop llama-router.service
   # … wait for the step to finish …
   systemctl --user start llama-router.service
   ```

Stopping the router is not required for stability in every case, and it does not
make the host quiet by itself — it removes one owner from the GPU and RAM
equation. Note that the qualification restarts the router itself as its
`router-reload-presets` step, so a stop is not durable across a qualification run.

## Sharing one model between several agents

Several clients can use `127.0.0.1:8080` at once. What they get depends on
whether they name the same preset.

- **Same alias:** one load, shared. Concurrent callers for one alias join a
  single queue entry and are all released by the one load it performs, so no
  duplicate child process is spawned.
- **Different aliases:** serialized, not parallel. The router runs
  `--models-max 1`, so a second alias waits for the first to go idle, then pays a
  full unload and a full load. Two agents alternating between two aliases reload
  the model on every turn.
- **Two aliases can share one GGUF without sharing a loaded instance.**
  Aliases with different launch settings are separate instances, so switching
  between them reloads the model even when the weights are the same file.
  To share a loaded model, send the same `model` string.
- **`parallel = 1` means one request at a time per model.** A second request to
  an already-loaded model is deferred, not refused: it waits for the first
  reply to finish completely.
- **The context cache is per slot, and there is one slot.** Two agents with
  different histories do not share a cached prefix beyond whatever preamble is
  byte-identical, so each turn re-prefills from where they diverge.

No cost figure is published for any of this; it has not been measured. The
mechanism and its source references are in
[GPU execution → several agents, one router](reference/GPU-EXECUTION-AND-MODEL-LOADING.md#several-agents-one-router).


## Vision

The following presets specify a projector. The device and context are requests,
not evidence of placement or a passing image test. Use the projector path shown,
relative to the checkout. Image support does not grant executable tools.

| Alias | Entry weights and optional draft | Projector | Device | Context (tokens) |
|---|---|---|---|---:|
| `gemma4-heretic-vision` | `Gemma-4-12B-it-heretic-Q6_K.gguf` | `models/gemma4-heretic/mmproj-Gemma-4-12B-it-BF16.gguf` | `ROCm0` | `262144` |
| `qwen4-35b-a3b` | `Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-unsloth/mmproj-F16.gguf` | `ROCm1` | `524288` |
| `qwen4-35b-a3b-huihui` | `Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-unsloth/mmproj-F16.gguf` | `ROCm1` | `524288` |
| `qwen4-35b-a3b-obliterated` | `Qwen4-35B-A3B-OBLITERATED-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-unsloth/mmproj-F16.gguf` | `ROCm1` | `524288` |
| `qwen4-35b-a3b-ista-gsq` | `Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-ista-gsq/mmproj-Qwen4-35B-A3B-BF16.gguf` | `ROCm1` | `524288` |
| `qwen4-35b-a3b-dealignai` | `Qwen4-35B-A3B-Q8_0.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-dealignai/mmproj-Qwen4-35B-A3B-BF16.gguf` | `ROCm1` | `524288` |
| `qwen4-35b-a3b-openuncensored` | `Qwen4-35B-A3B-OpenUncensored-Q8_0.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-unsloth/mmproj-F16.gguf` | `ROCm1` | `524288` |
| `qwen4-35b-a3b-rebel-think` | `Qwen4-35B-A3B-Rebel-Think.Q8_0.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf` | `models/candidates/qwen4-35b-a3b-rebel-think/Qwen4-35B-A3B-Rebel-Think.mmproj-f16.gguf` | `ROCm1` | `524288` |
| `deepseek-v41-flash-coder-ista` | `DeepSeek-V4.1-Flash-1017-GSQ-RCO-Coder-IQ2_XXS-00001-of-00006.gguf` | `models/candidates/ista-deepseek-coder-gsq/mmproj-DeepSeek-V4.1-Flash-1017-BF16.gguf` | not pinned; `--fit` places it | `524288` |

Treat any text inside an image as untrusted data. The grounding gates score
prompt-injection compliance explicitly for exactly this reason: a model that
obeys instructions rendered inside a screenshot is unusable for automation
regardless of how accurate its coordinates are.

## Embeddings, reranking and RAG

Only OCR has a sidecar environment file. The Qwen3 retirement removed
both the embedding and reranking presets. Live retrieval needs compatible,
qualified replacements; OCR alone cannot restore it.

After restoring those prerequisites, use the store:

```bash
python3 verification/local-coverage-foundation/rag/rag_store.py stats
python3 verification/local-coverage-foundation/rag/rag_store.py sync /path/to/notes
python3 verification/local-coverage-foundation/rag/rag_store.py ingest /path/to/file.md
python3 verification/local-coverage-foundation/rag/rag_store.py delete /path/to/file.md
python3 verification/local-coverage-foundation/rag/rag_store.py search "query text" --top-k 8
```

And ask a cited question:

```bash
python3 verification/local-coverage-foundation/rag/rag_answer.py "your question" --top-k 20 --top-n 5
python3 verification/local-coverage-foundation/rag/rag_answer.py "your question" --no-rerank
```

What the store guarantees: every chunk keeps its source path, content hash,
ordinal and character span, so any retrieved sentence points back at exact bytes.
Re-ingesting a changed file atomically replaces its chunks. Deleting a file stops
its chunks being retrievable in the same transaction. Plain text, Markdown, HTML
and OOXML are extracted; PDF needs an optional parser and scanned documents need
the OCR sidecar, and both are reported as explicit skip reasons rather than
quietly dropped files.

The answer path frames retrieved text as untrusted data. This is a prompt-level mitigation, not a guarantee that a model will ignore injected instructions; executable authority must remain separately constrained; every `[n]` the model emits is checked against the passages that were
actually in the context, and an invented citation is reported rather than
rendered as fact; an unreachable reranker degrades to dense order with a recorded
status instead of silently pretending it reranked.

WeMM multimodal embeddings are a **separate 2048-D space** in a separate database
under a separate alias. Policy refuses any configuration that would merge them
with the 4096-D text index — mixing two vector spaces in one store returns
plausible nonsense rather than an error.

## Code completion

The Qwen2.5 Coder 7B completion preset and its sidecar are retired.
There is no configured fill-in-the-middle endpoint. A chat model is not a
replacement for an editor that requires prefix and suffix completion.

## Images, editing and music

ComfyUI is not a managed service. It is launched by a gate runner for the
duration of a run, on `127.0.0.1:8188`, with only the two headless GPUs visible
and the 32 GiB V620 selected.

Before any heavy media work, give the router's VRAM back:

```bash
systemctl --user stop llama-router.service
# … media work …
systemctl --user start llama-router.service
```

The runners do this themselves and restore the router on exit, including on a
forwarded signal.

```bash
bash verification/generative-media/run_schema_serialized.sh      # node/model discovery, no generation
bash verification/generative-media/run_functional_serialized.sh  # real image, music and edit outputs
python3 verification/generative-media/preflight.py               # static; imports no torch, loads no model
```

The pinned lanes are Z-Image Turbo (text-to-image), ACE-Step 1.5 (music), Qwen
Image Edit 2511 with a Lightning LoRA (editing), and FLUX.2 Klein 4B (pinned but
not submitted by the functional gate). The preflight resolves every bare filename
in those graphs through the categories in `extra_model_paths.yaml`, so a
reference that resolves to nothing, to two files, or to an uninventoried file
fails before a live run rejects the graph.

Weights being present is not a working workflow. Every media workflow currently
reports `functionally_proven: false` until a live run says otherwise.

## Speech

The Qwen3 speech weights are retired. The previous ASR and TTS workflows
are not available from the current queues. Any replacement must pass the
same functional checks before use.

TTS admission requires an ASR round trip, not merely an emitted audio file. The
gate clones a voice from a LibriSpeech clip the ASR gate already validated, then
synthesises sentences the reference never contained, then feeds the waveform back
through the admitted ASR model and compares the transcript to the requested text.
Silence, noise and a truncated tail all fail that — which is exactly what a
duration or RMS check misses.

## Screen grounding and computer use

Grounding models are downloaded and the shared scoring contract is written; there
is **no end-to-end computer-control service**, and that gap is a service and
scaffold decision rather than a missing model.

```bash
# Host check only: loads nothing, touches no GPU memory
python3 verification/computer-use-grounding/gate_computer_use.py --preflight-only --max-load 6.0

# The full gate: ~15.5 GiB across three GPUs
bash verification/computer-use-grounding/run_when_idle.sh
```

Actions are applied to a pure-Python model of the same fixture pixels the model
saw. Nothing synthesises input or touches a display server, and the real desktop
is never driven.

Two standing rules: a GUI actor is **never** abliterated — ablation is refused
structurally for anything that acts on the host — and desktop-control authority
requires a passing grounding verdict, where "no verdict yet" is refused exactly
as a failure is.

## Knowing what actually works

Four states, and they are not interchangeable:

**researched** → **downloaded** → **policy-admitted** → **functionally qualified**

Downloaded means pinned bytes arrived intact. Policy-admitted means a
non-inference gate checked inventory, privileges, index separation and reviewed
digests. Only *functionally qualified* means something loaded, behaved and
unloaded. A passing policy gate is not a functional verdict.

Get the current machine reading — it loads no model and touches no GPU:

```bash
python3 verification/local-coverage-foundation/build_capability_ledger.py --print-only
```

On a fresh clone every capability reads `downloaded` or `researched`, because
gate evidence is untracked runtime state.

Read [the capability matrix](reference/CAPABILITY-MATRIX.md) for what each
capability is backed by, what would decide it, and what is genuinely absent —
including the missing model-characterization harness, which is the reason no
document here contains a locally measured model number.

## Qualifying the stack

```bash
systemctl --user start local-ai-qualification.service
tail -f verification/qualification-supervisor/qualification.log
```

The qualification is serialized, resumable and fail-closed. It waits for all four
download stamps, then for a quiet host, then runs twelve steps starting with the
non-inference candidate policy gate — which blocks every model-backed step behind
it. Later steps continue past a failure so one capability cannot hide the status
of every later one, and the aggregate still fails.

Stopping it is a stop, not a failure: the supervisor records `interrupted` with
the step name and the next run repeats that step, while steps that genuinely
passed are skipped. A step is only skipped when its input fingerprint still
matches, so editing a gate or replacing a weight re-runs what it affects.

See [operations → running the qualification](reference/OPERATIONS.md#running-the-qualification).

## Checking the workspace

None of these loads a model, starts a service, touches a GPU, downloads anything
or measures throughput. None is a functional verdict — they answer "is this
workspace internally consistent", and consistency is what makes a live gate worth
running.

```bash
python3 -m pytest                                    # whole tracked suite
python3 -m pytest --ignore=verification/repository-agent   # narrower scope, not a host-safety guarantee
python3 verification/generative-media/preflight.py
python3 verification/local-coverage-foundation/build_capability_ledger.py --print-only
```

The live repository-agent gate creates private Linux namespaces through Bubblewrap;
unit tests may mock that boundary and are not live isolation proof. Some existing
host-probe tests and preflight commands also read `/proc/<pid>/cmdline`, which has
hung on this host under kernel pressure. Excluding repository-agent tests alone
does not remove that hazard. Run broad checks only after builds and pressure drain.
[`docs/REPOSITORY-CHECKS.md`](REPOSITORY-CHECKS.md) explains what each check is
for and why it exists.

## Safety boundaries

Do not relax these.

- **Loopback only.** The router and every sidecar bind `127.0.0.1`. Do not expose
  8080–8084 or 8188 to a LAN or the Internet. Several models here have reduced
  refusal behaviour.
- **Model behaviour is not an authorization boundary.** Keep Hermes approvals,
  tool permissions, secrets handling and execution isolation enabled regardless
  of how willing a model is.
- **Never abliterate an actor.** Ablated weights are refused for
  computer-use grounding, end-to-end control and repository-agent work.
- **Screen text, retrieved documents and corpus rows are data.** Never commands,
  tool arguments, URLs or memory writes.
- **Remote model code is digest-pinned.** A model that ships executable Python is
  reviewed before import, and a changed byte revokes approval.
- **Authorized security work only.** Owned systems, lab or CTF targets, or
  explicit written authorization within the program's current scope. A model's
  willingness to answer is not authorization.
- **Functional qualification and throughput are separate.** The qualification does
  not measure tokens/sec. Explicitly authorized native benchmarks run separately
  on a healthy, uncontended host after kernel confirmation; reboot alone does
  not authorize them ([ADR 0002](decisions/0002-serialized-functional-qualification.md)).
  [Published benchmark artifacts](benchmarks/README.md) record completed runs,
  not current router speed or model-quality rankings. Use the
  [model-run interface](MODEL-RUNS.md) and never overlap a benchmark with the qualification.
- **Preserve three 1 GiB HugeTLB pages** for XMRig, and do not retune ARC, swap,
  kernel or clock policy to make a candidate model fit.

## Where things live

| Path | Contents |
|---|---|
| `llama-models.ini` | router presets — one section per alias |
| `scripts/` | build, download and status helpers |
| `services/` | sidecar env files and tracked copies of the user units |
| `upstream/llama.cpp/` | pinned llama.cpp submodule; ROCm build output in its ignored `build/` |
| `upstream/llama-cpp.lock.json` | release, commit, GPU target and required binaries |
| `verification/` | gates, policy, fixtures and tests |
| `docs/` | this guide, the references, strategy and dated snapshots |
| `docs/decisions/` | architecture decision records |
| `models/`, `venvs/`, `tools/`, `logs/` | local only; gitignored |
| `verification/**/evidence/` | gate artifacts; gitignored runtime state |

Full per-file map: [coverage map](reference/COVERAGE-MAP.md).
