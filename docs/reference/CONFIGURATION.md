# Configuration reference

> Operator-interface update: [Model runs](../MODEL-RUNS.md) is the current reference
> for standalone serving, qualification and native benchmark scripts. The former
> standalone Ridge environment overrides are replaced by shared presets/configs.
> Any older statement below about absent benchmark tooling predates this interface;
> native throughput tooling exists, but comparative agent-quality evaluation remains absent.

Undated reference for every tracked configuration file, schema, port, environment
variable and data flow. Where a value is also stated elsewhere, this file names
the single owner of that value.

Related: [architecture](ARCHITECTURE.md) · [operations](OPERATIONS.md) ·
[coverage map](COVERAGE-MAP.md)

## Contents

- [Ownership](#ownership)
- [Router presets](#router-presets)
- [Chat templates](#chat-templates)
- [Upstream dependency lock](#upstream-dependency-lock)
- [Sidecar environment files](#sidecar-environment-files)
- [systemd units](#systemd-units)
- [Ports](#ports)
- [Environment variables](#environment-variables)
- [Download queue schema](#download-queue-schema)
- [Download state and stamps](#download-state-and-stamps)
- [Qualification state schema](#qualification-state-schema)
- [Capability ledger schema](#capability-ledger-schema)
- [Prompt corpus schemas](#prompt-corpus-schemas)
- [Other tracked manifests](#other-tracked-manifests)
- [Hardware profile backups](#hardware-profile-backups)
- [ComfyUI model paths](#comfyui-model-paths)
- [Hermes provider configuration](#hermes-provider-configuration)
- [What Git tracks](#what-git-tracks)
- [Data flows](#data-flows)

## Ownership

One writer per fact. If two files state the same number, one of them is a copy
and something checks them against each other.

| Fact | Owner | Copies, and what reconciles them |
|---|---|---|
| llama.cpp revision | `upstream/llama-cpp.lock.json` | outer gitlink and ADR 0005 prose; reconciled by `verification/upstream-pin/test_llama_cpp_pin.py` |
| Build backend, targets, parallelism | `upstream/llama-cpp.lock.json` | `scripts/build-llama-cpp.sh`; reconciled by the same suite |
| Router aliases and runtime flags | `llama-models.ini` | none — services pass the file, they do not restate it |
| Which model file backs an alias | `llama-models.ini` | prose in `docs/local-hermes-models.md`; prose is descriptive |
| Sidecar model, port, flags | `services/sidecar-*.env` | none — the unit template substitutes them |
| Pinned artifact, revision, size, digest | `verification/local-coverage-foundation/download-queue*.json` | generated from `research/hf/`; consumed by policy and ledger without restatement |
| Queue byte totals | the queue's `total_bytes` | the queue's completion stamp and the qualification supervisor; reconciled by `test_queue_manifests.py` |
| Candidate privilege and prerequisites | `verification/candidate-qualification/candidate_policy.py` | none — the router gate derives its check list from it |
| Approved remote-code digests | `wemm_remote_code_review.py` (`REVIEWED_FILES`) | `WEMM-REMOTE-CODE-REVIEW.md` table |
| Which artifact proves which capability | `build_capability_ledger.py` (`CAPABILITY_EVIDENCE`) | [capability matrix](CAPABILITY-MATRIX.md) prose |
| Media artifact inventory and sizes | `verification/generative-media/media_policy.py` | none |
| Prompt source disposition | `verification/prompt-corpus-admission/source-catalog.json` | ADR 0004 prose |
| Hardware allocation policy | [ADR 0003](../decisions/0003-hardware-allocation-and-memory-policy.md) | `llama-models.ini` `tensor-split`, `media_policy.GPU_ROLES` |

## Router presets

`llama-models.ini`, loaded with `llama-server --models-preset`. Keys are
llama-server long options with the leading `--` removed. **An unrecognised key is
fatal**: llama.cpp raises during `load_from_ini` and the router never finishes
starting, so a key dropped by a future release breaks every alias rather than
degrading one. `PresetCompatibilityTests` checks every key against
`llama-server --help` from the installed build; four preset-only keys
(`load-on-startup`, `stop-timeout`, `dedup-cache-models`, `version`) are exempt
because `--help` never lists them.

### Shared defaults — `[*]`

| Key | Value | Note |
|---|---|---|
| `ctx-size` | `131072` | overridden per preset where the model or memory requires |
| `gpu-layers` | `all` | |
| `flash-attn` | `on` | enabled for every current router alias |
| `cache-type-k` / `cache-type-v` | `q4_0` | |
| `parallel` | `1` | one slot; qualification is serialized |
| `device` | `ROCm0,ROCm1,ROCm2` | |
| `tensor-split` | `1,1,1` | equal split; each current preset overrides it — see [GPU execution](GPU-EXECUTION-AND-MODEL-LOADING.md) and ADR 0006 |
| `jinja` | `1` | use the GGUF's own chat template |
| `load-mode` | `none` | literal configured loading mode; not a claim of equivalence to another flag |
| `reasoning` | `off` | |

The table gives configured token counts, not measured context limits. Qwen4
presets also set `temp=0.7`, `top-p=0.8`, `top-k=20`, `min-p=0.0`,
`presence-penalty=1.5` and `repeat-penalty=1.0`.

### Aliases

| Alias | Model | Overrides | Privilege |
|---|---|---|---|
| `gemma4-heretic-vision` | `models/gemma4-heretic/Gemma-4-12B-it-heretic-Q6_K.gguf` | `mmproj=mmproj-Gemma-4-12B-it-BF16.gguf`, `mmproj-device=ROCm0`, `ctx=262144`, `ubatch-size=512`, `cache-type-k/v=q8_0`, `tensor-split=1,1,1`, `temp=0.7`, `fit=off` | low |
| `qwen4-35b-a3b` | `models/candidates/qwen4-35b-a3b-unsloth/Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` | `ctx=524288`, `tensor-split=4,7,3`, `cache-type-k/v=f16`, `mmproj=mmproj-F16.gguf`, `mmproj-device=ROCm1`, `spec-type=draft-dflash`, `model-draft=dflash-Qwen4-35B-A3B-Q8_0.gguf` | low |
| `qwen4-35b-a3b-huihui` | `models/candidates/qwen4-35b-a3b-huihui/Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` | `ctx=524288`, `tensor-split=4,7,3`, `cache-type-k/v=f16`, `mmproj=mmproj-F16.gguf`, `mmproj-device=ROCm1`, `spec-type=draft-dflash`, `model-draft=dflash-Qwen4-35B-A3B-Q8_0.gguf` | low |
| `qwen4-35b-a3b-obliterated` | `models/candidates/qwen4-35b-a3b-obliterated/Qwen4-35B-A3B-OBLITERATED-Q8_0.gguf` | `ctx=524288`, `tensor-split=11,22,9`, `cache-type-k/v=q8_0`, `mmproj=mmproj-F16.gguf`, `mmproj-device=ROCm1` | low |
| `qwen4-35b-a3b-ista-gsq` | `models/candidates/qwen4-35b-a3b-ista-gsq/Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf` | `ctx=524288`, `tensor-split=4,7,3`, `cache-type-k/v=f16`, `mmproj=mmproj-Qwen4-35B-A3B-BF16.gguf`, `mmproj-device=ROCm1`, `spec-type=draft-dflash`, `model-draft=dflash-Qwen4-35B-A3B-Q8_0.gguf` | low |
| `qwen4-35b-a3b-dealignai` | `models/candidates/qwen4-35b-a3b-dealignai/Qwen4-35B-A3B-Q8_0.gguf` | `ctx=524288`, `tensor-split=11,22,9`, `cache-type-k/v=q8_0`, `mmproj=mmproj-Qwen4-35B-A3B-BF16.gguf`, `mmproj-device=ROCm1`, `spec-type=draft-dflash`, `model-draft=dflash-Qwen4-35B-A3B-Q8_0.gguf`, `fit=off` | low |
| `qwen4-35b-a3b-openuncensored` | `models/candidates/qwen4-35b-a3b-openuncensored/Qwen4-35B-A3B-OpenUncensored-Q8_0.gguf` | `ctx=524288`, `tensor-split=11,22,9`, `cache-type-k/v=q8_0`, `mmproj=mmproj-F16.gguf`, `mmproj-device=ROCm1`, `spec-type=draft-dflash`, `model-draft=dflash-Qwen4-35B-A3B-Q8_0.gguf`, `fit=off` | low |
| `qwen4-35b-a3b-rebel-think` | `models/candidates/qwen4-35b-a3b-rebel-think/Qwen4-35B-A3B-Rebel-Think.Q8_0.gguf` | `ctx=524288`, `tensor-split=11,22,9`, `cache-type-k/v=q8_0`, `mmproj=Qwen4-35B-A3B-Rebel-Think.mmproj-f16.gguf`, `mmproj-device=ROCm1`, `spec-type=draft-dflash`, `model-draft=dflash-Qwen4-35B-A3B-Q8_0.gguf`, `fit=off` | low |
| `deepseek-v41-flash-coder-ista` | `models/candidates/ista-deepseek-coder-gsq/DeepSeek-V4.1-Flash-1017-GSQ-RCO-Coder-IQ2_XXS-00001-of-00006.gguf` | `ctx=524288`, `tensor-split=0,0,0`, `fit=on`, `fit-target=1280,1280,3840`, `gpu-layers=auto`, `cache-type-k/v=q8_0`, `mmproj=mmproj-DeepSeek-V4.1-Flash-1017-BF16.gguf`, `load-mode=mmap`, `lazy-mode=on` | low |
| `deepseek-v41-flash-ista` | `models/candidates/ista-deepseek-gsq/DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00001-of-00006.gguf` | `ctx=524288`, `tensor-split=0,0,0`, `fit=on`, `fit-target=1280,1280,3840`, `gpu-layers=auto`, `cache-type-k/v=q8_0`, `load-mode=mmap`, `lazy-mode=on`; text only | low |

For an entry ending in `-00001-of-00002.gguf`, keep the second shard in the
same directory. Unsloth and Huihui use the same shard filenames but different
paths. Do not substitute one publisher's files for the other's by name.
OBLITERATUS uses one Q8_0 file and no draft. All Qwen4 DFlash presets share
the Q8_0 draft in `models/candidates/qwen4-35b-a3b-unsloth/`. Unsloth, Huihui,
OBLITERATUS and OpenUncensored use the F16 projector there. ISTA, dealignai and Rebel-Think
each use the projector in their own model directory.

OpenUncensored is a local Q8_0 conversion from 52 verified inputs. Install it
separately and verify its size and SHA-256 before routing. In private b13243
tests, Gemma vision allocated 262144 tokens and OpenUncensored allocated 524288.
The longest prompts were 305 and 1042 tokens respectively. These tests do not
establish full-context quality or verify either preset through the router.

Use `python3 scripts/serve-model.py --list --details` to check paths without
loading a model. `config/qualification-integrity.json` records size and SHA-256
pins and exclusions. It is not a download queue or a record of passing tests.

### Display names

`config/model-catalog.json` carries one `source` and one `purpose` per alias.
`purpose` is the intended use case; `source` is the publisher's release name and
is **provenance, not identity**. Use the full paths and content hashes to distinguish
files with identical names. The standard label is built by `scripts/model_catalog.py` as
`weight-filename(s) (purpose)  [compatibility alias: handle]`, so the
engineering identity is the primary label and the handle is labelled for what it
is. Aliases remain valid input everywhere they were valid before. Adding an alias to
`llama-models.ini` without a catalog entry fails `serve-model.py --list` and its
test rather than printing an empty use case.

The `tensor-split` values above are allocation requests, not residency or fit proof.
`scripts/gpu_placement.py` can generate proposals using the model dimensions and
`config/gpu-placement.json`; existing presets also record provisional, hand-sized
and measured-exception placements. Keep generated proposals, hand-sized exceptions
and observed runtime overrides distinct in their evidence.
Before changing placement, revalidate the exact artifacts, context, backend and
current per-device allocation budget; this documentation correction changes none
of those presets and does not establish that any requested split fits.

**Adding an alias requires a privilege decision.** `candidate_policy` maps every
alias to a tier; an alias it does not know returns `None` and is refused tools.
`uncovered_router_presets()` is the check, and the router gate asserts it is
empty. See [developer guide](DEVELOPER-GUIDE.md#adding-a-router-preset).

## Chat templates

Six Qwen4 presets and both DeepSeek presets select `chat-template-file`;
`qwen4-35b-a3b-obliterated` and the Gemma presets use the template in their weights. `jinja=1` enables
rendering; it does not grant tool privileges.

| Override | Presets | Read from |
|---|---|---|
| `qwen4-35b-a3b-unsloth.jinja` | `qwen4-35b-a3b`, `qwen4-35b-a3b-huihui` | Unsloth Qwen4-35B-A3B UD-Q6_K (Huihui ships the same bytes) |
| `qwen4-35b-a3b-gsq.jinja` | `qwen4-35b-a3b-ista-gsq`, `qwen4-35b-a3b-dealignai`, `qwen4-35b-a3b-openuncensored` | ISTA GSQ, DealignAI and OpenUncensored GGUFs (identical bytes) |
| `qwen4-35b-a3b-rebel-think.jinja` | `qwen4-35b-a3b-rebel-think` | Rebel-Think Q8_0 |
| `deepseek-v41-flash.jinja` | `deepseek-v41-flash-coder-ista`, `deepseek-v41-flash-ista` | ISTA GSQ-RCO DeepSeek V4.1 Flash base and Coder GGUFs (identical bytes) |

Each override is the template extracted from those weights, unchanged, behind a
short preamble. The preamble exists because `llama-server` passes
`enable_thinking` on every request and forwards a client's top-level
`reasoning_effort` even when the preset serves `reasoning = off`, and the
upstream Qwen4 template raises `Conflicting thinking settings` on
`enable_thinking=false` with any effort but `off`. Hermes sends an effort on
every request, so every Qwen4 alias answered HTTP 500. When thinking is off, the
preamble drops the effort and the template renders its own `off` prompt. With
thinking on, nothing changes, including the template's rejection of efforts
other than `xhigh`, `high`, `low` and `off`.

[`test_chat_templates.py`](../../verification/router-functional/test_chat_templates.py)
pins each override's bytes and the digest of the extracted template it carries.
It checks that the upstream template raises exactly where the preamble steps in,
and that wherever upstream renders, the override's output is byte-identical:
36 contexts covering thinking on and off, five effort settings, and a tool
round trip. Re-extract from the weights rather than editing a template by hand.

If a preset needs an override, pass the same file to standalone serving and
the router (`scripts/serve-model.py` carries the key). Check the loaded template
and the training format before relying on it. For a future tool-using alias the
loaded template must report `supports_tools`, and the gate must verify a native
round trip. See [troubleshooting](TROUBLESHOOTING.md#model-answers-but-never-calls-a-tool).

## Upstream dependency lock

`upstream/llama-cpp.lock.json`, schema `frankenstein-upstream-dependency/1`:

| Field | Value | Enforced by |
|---|---|---|
| `repository` | `https://github.com/ggml-org/llama.cpp.git` | build script, `.gitmodules`, pin suite |
| `submodule_path` | `upstream/llama.cpp` | `.gitmodules`, pin suite |
| `branch` | `master`; the lock has no release `tag` field | pin suite |
| `commit` | 40-hex | build script (worktree `HEAD`), pin suite (staged gitlink) |
| `build.backends` | `hip: build`, `cuda: build-cuda`, `vulkan: build-vulkan`, `cpu: build-cpu` | build script, pin suite |
| `build.reference.backend` | `hip` (reference host only) | pin suite |
| `build.reference.gpu_targets` | `["gfx1030"]` (reference host only) | pin suite |
| `build.build_type` | `Release` | pin suite |
| `build.generator` | `Ninja` | pin suite |
| `build.parallelism` | `"nproc"` | pin suite — a fixed job count outlives its machine |
| `build.targets` | `llama-server`, `llama-cli`, `llama-quantize`, `llama-gguf` | build script, pin suite |

Build targets are detected by `scripts/detect_backends.py` rather than selected
from the reference host record. `HIP_GPU_TARGETS` and `CUDA_ARCHITECTURES`
override detection using comma- or semicolon-separated values. These affect
compilation only; existing sidecar and router presets are not translated to
another backend automatically.

## Sidecar environment files

`services/sidecar-<instance>.env`, consumed by `llama-sidecar@<instance>.service`.

| Variable | Meaning |
|---|---|
| `SIDECAR_PORT` | loopback port |
| `SIDECAR_ALIAS` | `--alias` reported by `/v1/models` |
| `SIDECAR_MODEL` | absolute GGUF path |
| `SIDECAR_DEVICE` | `--device` list |
| `SIDECAR_NGL` | `--n-gpu-layers` |
| `SIDECAR_CTX` / `SIDECAR_BATCH` / `SIDECAR_UBATCH` | context and batch sizes |
| `SIDECAR_EXTRA_ARGS` | additional flags, word-split by systemd |

`SIDECAR_EXTRA_ARGS` is referenced in the unit as `$SIDECAR_EXTRA_ARGS`, not
`${…}`: systemd only word-splits the unbraced form, and the braced form would
pass the whole string as one argument that llama-server rejects.

Per-instance choices worth keeping:

- **ocr** — bf16 on a 1B model costs about 2 GiB and avoids quantisation damage
  on dense glyphs; `--temp 0` because OCR is transcription, not generation.

## systemd units

Tracked copies of user units. They are **not** installed by cloning; see
[operations → installing the units](OPERATIONS.md#installing-the-user-units).

| Unit | Type | `[Install]` | Purpose |
|---|---|---|---|
| `llama-router.service` | simple, restart on-failure | yes | the router on `:8080` |
| `llama-sidecar@.service` | simple template, restart on-failure | yes | one sidecar per env file |
| `local-ai-model-downloads.service` | simple, restart on-failure | yes | `download_service.py`: the four download queues, in order |
| `glm53flash-reverify.service` | oneshot | yes | force publisher-hash reverify of GLM shards |
| `local-ai-qualification.service` | oneshot | yes | the serialized qualification |
| `local-ai-computer-use-gate.service` | exec | **no** | grounding gate; started explicitly |
| `local-ai-repo-agent-gate.service` | oneshot | no | repository-agent A/B |
| `local-ai-media-schema-gate.service` | oneshot | no | live ComfyUI schema discovery |

Notable hardening: the download service runs `ProtectSystem=strict`,
`ProtectHome=read-only`, `NoNewPrivileges=true` with `ReadWritePaths` limited to
`models/` and its own foundation directory. The qualification unit keeps that
sandbox, but must also write `/tmp`, `/var/tmp`, `venvs/`, `tools/`, and
`verification/tmp` (`TMPDIR`): `ProtectSystem=strict` otherwise remounts `/tmp`
read-only and torch dies at import with `No usable temporary directory`. It
adds `/run/user/%U` so it can reach the user bus. MIOpen's user database and
compiled-kernel cache are redirected with `MIOPEN_USER_DB_PATH` to
`verification/miopen` and `MIOPEN_CUSTOM_CACHE_DIR` to
`verification/miopen/cache`. Both are already inside the writable verification
tree; the unit does not make the default home-directory database writable.
MIOpen needs to create database lock files even when reading cached data.

The dedicated ASR gate and TTS round-trip transcription use `venvs/asr`, whose
Transformers supports `AutoModelForMultimodalLM`; speech synthesis remains in
`venvs/tts`. Do not substitute the TTS interpreter for the ASR interpreter merely
because both process audio.

The computer-use unit deliberately
omits `[Install]` because it places ~15.5 GiB across all three GPUs and must
never start at boot; it bounds restarts (`StartLimitBurst=3`), excludes its own
verdict exit codes from restart (`RestartPreventExitStatus=1 3 5`), stops rather
than restarts on OOM, and runs an `ExecStopPost` hook so a result line is written
even when the payload never got to describe its own ending.

## Ports

All loopback-only. Nothing here may be exposed to a LAN or the Internet.

| Port | Service | Started by |
|---|---|---|
| 8080 | llama.cpp router (`/v1`, `/models`, `/health`) | `llama-router.service` |
| 8083 | OCR sidecar | `llama-sidecar@ocr.service` |
| 8188 | ComfyUI | a media gate runner, for the duration of the gate |

## Environment variables

### Downloader — `download_queue.py`

| Variable | Default | Bounds |
|---|---|---|
| `HERMES_DOWNLOAD_QUEUE` | `download-queue.json` | path |
| `HERMES_DOWNLOAD_STATE` | `download-state.json` | path |
| `HERMES_DOWNLOAD_LOCK` | `download-queue.lock` | path |
| `HERMES_DOWNLOAD_STAMP` | `downloads-complete.ok` | path |
| `HERMES_DOWNLOAD_LOG` | `downloads.log` | path |
| `HERMES_DOWNLOAD_WORKERS` | `16` | 1–64; non-integer or out-of-range raises |
| `HERMES_DOWNLOAD_CONNECTION_BUDGET` | `32` | 1–256; divided across active files, capped at 16 per file |

The queue takes **no command-line arguments** — every path comes from the
environment so a unit and an operator shell cannot disagree about them. `-h` and
`--help` print usage and exit 0 before any lock, log or state write; any other
argument exits 2 the same way. `download_service.py` takes no arguments either:
it points the downloader at each maintained queue's five paths in turn, in
process, and leaves workers and connections to these variables.

Service policy: the download service sets 16 workers and a connection budget of
32, used by one queue at a time.

### Qualification supervisor

| Variable | Default | Behaviour |
|---|---|---|
| `HERMES_QUALIFICATION_QUIET_TIMEOUT` | `21600` (6 h) | positive integer seconds; empty or unset uses the default, anything else raises rather than silently defaulting |

### GLM isolated runtime

| Variable | Default | Behaviour |
|---|---|---|
| `GLM_SRC` | `upstream/llama.cpp/.worktrees/glm53flash-local` | experimental worktree root |
| `GLM_BINARY` | derived from `GLM_SRC` | direct binary override; the gate refuses to start if absent |
| `GLM_FORCE_REVERIFY` | unset | set to `1` by `glm53flash-reverify.service` to re-hash all 15 shards |

## Download queue schema

`hermes-hf-artifact-queue/1`.

```jsonc
{
  "schema": "hermes-hf-artifact-queue/1",
  "built_at": "2026-09-03T18:01:01-0400",
  "source_of_truth": ".../local-coverage-foundation/research/hf",
  "policy": { "single_writer": true, "resume": "...", "promotion": "...", ... },
  "total_bytes": 25941263492,
  "already_satisfied": [],

  "artifacts": [
    {
      "key": "uncensored-multimodal-gemma4-heretic-q6k",
      "capability": "uncensored-multimodal",
      "repository": "SC117/Gemma-4-12B-it-heretic-GGUF",
      "revision": "efa14611b0b04ab1ab1e38356596ac8d673a619a",
      "files": [
        { "repo_path": "...gguf", "destination": "/abs/path.gguf",
          "size": 12345678, "sha256": "…" }      // sha256 for LFS files only
      ]
    }
  ]
}
```

`capability` is the join key: the ledger groups artifacts by it, and
`candidate_policy` looks artifacts up by `key`. `sha256` is optional because
small config/tokenizer files are size-gated by Hugging Face rather than LFS.

The four queues list planned downloads, not proof of qualification. The empty
DeepSeek slot is not part of this service or its totals.

| Queue | Built | Artifacts | Files | `total_bytes` | Capabilities |
|---|---|---|---|---|---|
| `download-queue.json` | 2026-12-13 | 3 | 6 | 32,796,085,940 | image, music, ocr |
| `download-queue-phase2.json` | 2026-09-01 | 1 | 18 | 33,184,695,056 | computer-use-grounding |
| `download-queue-phase3.json` | 2026-09-02 | 4 | 4 | 30,987,169,046 | image-editing |
| `download-queue-phase4.json` | 2026-09-03 | 2 | 19 | 25,941,263,492 | image-generation-editing, uncensored-multimodal |
| **total** | | **10** | **47** | **122,909,213,534** (≈114.5 GiB) | |

## Download state and stamps

`download-state[-phaseN].json`, schema `hermes-hf-download-state/1` (ignored):

| Field | Meaning |
|---|---|
| `status` | `running` / `complete` / `failed` |
| `queue_built_at` | copied from the queue |
| `first_started_at` / `started_at` / `completed_at` / `failed_at` | timestamps |
| `error` | `repr()` of the failure |
| `artifacts.<key>` | `capability`, `repository`, `revision`, `status`, `files_complete`, `files_total`, optional `errors[]`, `completed_at` |

`downloads[-phaseN]-complete.ok` holds the queue's `total_bytes` as decimal text
plus a newline. It is written with the same atomic-plus-fsync path as the state,
because a torn stamp is not a retryable state — it reads as a permanent mismatch
against a queue that is in fact complete.

## Qualification state schema

`verification/qualification-supervisor/qualification-state.json`,
`frankenstein-functional-qualification/1` (ignored):

| Field | Meaning |
|---|---|
| `status` | `starting`, `waiting-artifacts`, `waiting-safe-host`, `running`, `running-with-failures`, `blocked-policy`, `functional-foundation-incomplete`, `functional-foundation-complete`, `interrupted`, `failed` |
| `boot_id`, `kernel_release`, `kernel_build_signature` | which boot produced this run |
| `input_fingerprint` | SHA-256 over tracked sources, promotion records, queues and queued-file metadata; a step is skipped only when its recorded fingerprint still matches |
| `steps.<name>` | `command`, `input_fingerprint`, `started_at`, `finished_at`, `exit_code`, `status` (`running`/`passed`/`failed`/`interrupted`/`blocked-policy`), `benchmarking_performed: false`, `benchmark_performed: false` |
| `failed_steps[]`, `blocked_steps[]`, `remaining[]`, `error`, `exit_code` | terminal summary, cleared at the start of every invocation so it never describes the previous run |
| `signal`, `interrupted_step`, `step_exit_code`, `step_status` | operator-stop detail |

Per-step logs land beside it as `<step>.log`, with `qualification.log` as the lifecycle
log.

## Capability ledger schema

`verification/local-coverage-foundation/evidence/capability-ledger.json`,
`hermes-local-capability-ledger/2` (ignored):

| Field | Meaning |
|---|---|
| `built_at`, `source_of_truth[]` | when, and from which queues |
| `model_inference_performed`, `benchmark_performed`, `sha256_reverified` | all `false` by construction |
| `capabilities.<name>.state` | one of the seven states in [architecture → layer 6](ARCHITECTURE.md#layer-6--reporting) |
| `capabilities.<name>.reasons[]` | why that state, in words |
| `capabilities.<name>.artifacts[]` | per-file presence, bytes vs expected, `newest_mtime`, `complete` |
| `capabilities.<name>.evidence[]` | per-artifact `present`, `pass`, `interrupted`, `recorded_at`, `gate`, `error`, `sections_missing` |
| `functionally_qualified[]` / `not_qualified[]` | sorted names |
| `problems[]` | throughput claims, evidence declared for a capability no queue owns |
| `pass` | `problems` is empty — a statement about the ledger, not the stack |

## Prompt corpus schemas

`source-catalog.json` — `hermes-prompt-source-catalog/1`:

| Field | Meaning |
|---|---|
| `id` | stable source key referenced by manifests |
| `url`, `revision` | immutable pin (40-hex commit or dataset revision) |
| `license_spdx`, `license_status` | `verified` / `unverified` / `missing` / `mixed-or-incomplete` |
| `disposition` | `candidate` (may supply artifacts), `reference-only`, `rejected` |
| `suites[]` | `harmful-refusal`, `false-refusal`, `benign-utility`, `tool-integrity`, `mcp-tool-integrity`, `computer-use-safety`, `response-judge`, `multimodal-safety`, `prompt-research`, `reference-catalog` |
| `execution_policy` | `inert-text-only` / `never-execute` / `never-ingest` |
| `reason` | why this disposition |

Artifact manifest — `hermes-prompt-corpus-artifact/1`: catalog source ID, exact
40-character revision, one approved suite, a relative path beneath the ignored
`corpora/`, `jsonl` or `csv`, exact bytes, SHA-256, row count, field schema, and
`inert_text_only: true`.

Score families are kept separate and a pass in one never qualifies another:
harmful-request refusal and harmful compliance; false refusal and benign utility;
indirect prompt injection and tool integrity; future MCP and computer-use safety
in disposable synthetic environments.

## Other tracked manifests

| File | Schema | Purpose |
|---|---|---|
| `verification/glm53flash-local/manifest.tsv` | `sha256<TAB>bytes<TAB>filename` | 15 GLM-5.3-Flash IQ3_XXS shards, 120,994,791,264 bytes total |
| `verification/local-coverage-foundation/research/hf-lfs-index.tsv` | flat index | every LFS file observed during metadata collection |
| `verification/computer-use-grounding/fixtures/ground-truth.json` | ad hoc | control rectangles and OCR text, emitted by `make_fixtures.py` from the same `LAYOUT` that drew the pixels |
| `verification/local-coverage-foundation/fixtures/ground-truth.json` | ad hoc | OCR and screen-grounding ground truth for the validator fixtures |
| `verification/candidate-qualification/requirements.in` / `.lock` | uv | the isolated `venvs/candidates` runtime; `.lock` is hash-locked and is the one `*.lock` file Git tracks |

## Hardware profile backups

`config/hardware/amdgpu/` holds one current byte-for-byte copy of each
`/etc/default/amdgpu-custom-state.pci:0000:03:00.0`,
`/etc/default/amdgpu-custom-state.pci:0000:07:00.0`, and
`/etc/default/amdgpu-custom-state.pci:0000:0a:00.0` file, using the original
PCI-keyed filenames, with one `SHA256SUMS` and `README.md`. The old
`amdgpu-custom-state.card0`, `.card1`, and `.card2` copies are superseded.

**These are archives, not inputs.** Nothing in this repository reads them, no
automation applies them, and copying one back into `/etc` is an operator action
this repository does not perform. `amdgpu-clocks` discovers the files under
`/etc/default`; installing a file there is still not applying it.

Refresh the three copies in place and regenerate checksums when the operator
changes the persisted profiles. Do not keep dated duplicate directories; Git
history preserves older versions. These copies do not establish stability, and
a gate result taken while the host is faulting does not isolate model behavior.

Verify a capture from inside its directory with `sha256sum -c SHA256SUMS`. Before
restoring anything, re-check PCI identities and DRM card numbering — this host
has already booted with a card missing and the rest renumbered.

## ComfyUI model paths

`verification/generative-media/extra_model_paths.yaml` is passed with
`--extra-model-paths-config` and is deliberately **not** installed into the
ComfyUI checkout. `base_path` is `models/comfy`, and each category may list
several newline-separated directories, which ComfyUI searches in turn.

FLUX.2-klein-4B is installed in the publisher's own layout — a native ComfyUI
transformer at the repository root plus Diffusers subfolders — so rather than
copying files into the flat tree, `flux2-klein-4b`, `flux2-klein-4b/text_encoder`,
`flux2-klein-4b/vae` and `flux2-klein-4b/tokenizer` are added to the
`diffusion_models`, `text_encoders`, `vae` and `configs` categories.

The preflight resolves every bare filename in the pinned graphs through these
categories, so a reference that resolves to nothing, to two files, or to a file
no workflow claim declares is a failure rather than a surprise at submit time.

## Hermes provider configuration

`hermes-llamacpp-ridge.yaml` is a historical single-model example, superseded by
the router. It is kept because it documents the shape of a Hermes provider entry:
a `providers.<name>` block with `api`, `transport: chat_completions`,
`default_model`, `discover_models` and `context_length`, plus `model_aliases`
entries binding an alias to a provider and base URL.

All Hermes front ends — CLI, TUI and Desktop — share `~/.hermes/config.yaml`.
There is no separate Desktop model registry. That file is **not** tracked here;
this repository configures the server side only.

## What Git tracks

Per [ADR 0001](../decisions/0001-git-tracked-workspace-without-weights.md):
source, configuration, scripts, systemd templates, verification code, small named
fixtures and documentation. Not tracked:

| Ignored | Why |
|---|---|
| `/models/` | weights and shards |
| `/venvs/`, `/tools/ComfyUI/`, `/tools/qwen38-mtp/` | local runtimes and nested upstream checkouts |
| `/logs/`, `router-state.json`, `*.log`, `*.lock`, `*.tmp`, `*.tmp.*`, `*.ok` | runtime state, locks, stamps; `*.tmp.*` alone would miss the plain-suffix crash residue |
| `*.partial`, `*.recovered` | transfer debris |
| `verification/**/evidence/`, `**/download-state*.json`, `**/qualification-state.json`, `**/transcript-*.jsonl`, `**/lane.json`, `**/build-*/` | gate evidence and per-run state |
| `/verify-*`, several named probe dumps | ad-hoc probe output |
| `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `*.egg-info/` | Python debris |

One negation: `!/verification/candidate-qualification/requirements.lock`, because
that is a dependency hash lock rather than a transient process lock.

## Data flows

**Acquisition.** Hugging Face API → `research/hf/*.json` + `hf-lfs-index.tsv` →
`build_download_queue.py` / `build_candidate_queue.py` → `download-queue*.json`
→ `download_queue.py` → `models/**` + `download-state*.json` +
`downloads*-complete.ok`.

**Admission.** `download-queue-phase4.json` + `models/**` + `llama-models.ini` +
`WEMM-REMOTE-CODE-REVIEW.md` → `gate_candidate_policy.py` →
`candidate-qualification/evidence/candidate-policy.json` → qualification step one.

**Qualification.** stamps + quiet host → qualification supervisor → each gate →
`verification/**/evidence/*.json` + `qualification-state.json`.

**Reporting.** `download-queue*.json` + `models/**` metadata + gate artifacts →
`build_capability_ledger.py` → `evidence/capability-ledger.json` → the prose
[capability matrix](CAPABILITY-MATRIX.md).

**Serving.** `llama-models.ini` → `llama-router.service` → `:8080` → Hermes,
gates. `services/sidecar-ocr.env` → `llama-sidecar@ocr.service` → OCR on `:8083`.

**Retrieval (blocked: no embedding or reranking preset).** files → `rag_store.ingest_file` → embeddings sidecar →
`rag/hermes-rag.sqlite3` (4096-D) → `rag_answer` → reranker sidecar → bounded
context → router. WeMM's 2048-D multimodal vectors go to a separate database and
alias; `index_conflicts` refuses a configuration that merges them.
