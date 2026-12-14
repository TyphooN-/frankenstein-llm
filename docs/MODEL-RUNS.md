# User-operated model serving, qualification and benchmarks

These entry points are for both humans and AI agents. Serving and benchmark
commands default to preview and require `--execute`. Qualification is different:
`scripts/qualify-models.sh` starts the installed qualification service in the
background; use `--plan` for a read-only preview. No GPU topology is auto-rewritten
and no dependency is automatically downloaded.

## Normal hardware and configuration

The intended host has **three GPUs**, not two: ROCm0 RX 6900 XT 16 GiB
(headless), ROCm1 Radeon Pro V620 32 GiB (headless), ROCm2 RX 6900 XT 16 GiB
(display). Temporary device absence does not change this design. Shared serving
presets retain `ROCm0,ROCm1,ROCm2` and an equal `1,1,1` default; almost every
preset overrides the proportions with a placement computed by
`scripts/gpu_placement.py` (see [ADR 0006](decisions/0006-placement-policy-prefers-the-rx-6900-xts.md)).
Benchmark defaults use the same roles with native bench syntax
`ROCm0/ROCm1/ROCm2`, at the same proportions the `[*]` section configures — only
the ratio matters, so `6/6/6` and `1,1,1` are the same placement, and a test
compares the two files by ratio rather than by literal. These are allocation
requests, not measured residency or memory-fit proof. A missing required device should cause a failed run,
not silently establish a smaller machine as the default.

Editable sources of truth:

| File | Owns |
|---|---|
| `llama-models.ini` | Model files, context, KV precision, sampling, devices, splits and model-specific serving options |
| `config/serving.json` | Standalone loopback host and port |
| `config/model-runs.json` | Benchmark workload, device list, split, layers, repetitions and run timeouts |
| `services/*.env` | Existing dedicated sidecar configuration |

CLI options override config. Copy a config and pass `--config path.json` for a
local experiment. Copy the INI and use `--presets path.ini` for serving experiments.
Execution permission and kernel confirmation cannot be stored in tuning config.
Unknown config keys fail rather than being silently ignored. Threads default to
available logical CPUs; add an integer `threads` to the benchmark config to tune.

## Serve any configured model

The default listing leads with the **full weight filename(s) and (purpose/use
case)**, and tags the short handle behind them as
`[compatibility alias: <name>]`. The filename is the primary label because it is
the artifact `llama-server` opens. Two presets can share weights but use
different context sizes, projectors or draft settings. Use the alias for the
request and the paths and hashes for the run record. For split weights the
entry shard is only the first file; all shards must be present.

```bash
python3 scripts/serve-model.py --list --details
bash scripts/serve-gemma4-heretic-vision.sh  # preview only
bash scripts/serve-qwen4-35b-a3b.sh        # preview only
```

The wrappers delegate to `scripts/serve-model.py`. Check the generated argv
against `llama-models.ini` and verify the weights and companions before
adding `--execute`. A preview does not exercise the GPUs.

The shared router remains the normal multi-model Hermes entry point. Standalone
serving is an alternative, not an additional server to launch onto an occupied
port. Stop the router yourself before using port 8080, or choose a distinct port
with `--port 8090` and explicitly configure the client. A different port does not
make overlapping GPU workloads safe. The launcher checks the port but never
terminates the process holding it. It also checks that required weight, projector and draft
paths and the runtime binary exist before execution.

Serving does not grant tools. The launcher is not an authorization engine: Hermes
and candidate-policy tool restrictions still apply, especially reader-only Gemma.
Foreground output goes to the terminal unless the caller redirects it or uses a unit.

## Run functional qualification

```bash
./scripts/qualify-models.sh                  # start in the background
./scripts/qualification-status.sh --watch 5  # watch saved progress
./scripts/qualify-models.sh --plan           # preview only; does not start work
```

This runs the existing serialized, resumable full qualification, including its policy
prerequisite, artifact readiness checks, model gates and capability evidence. It
is not a new lightweight single-model gate. The qualification may restart the router
and hand GPUs between capability lanes. Do not run it while using Hermes on that
same local backend; switch to a cloud backend or close the local chat first.
Existing qualification progress remains under `verification/qualification-supervisor/`.
The start command queues systemd work and returns immediately; exit zero is not
admission or qualification success. Repeating it does not restart an already
active service. The installed `local-ai-qualification.service` is required; an
absent service is an error, not a fallback to an unmanaged process.

For advanced foreground operation, stop the service first and run
`bash scripts/qualify-models.sh --execute`. Only this foreground mode uses the
configured total timeout, including waiting for downloads and host readiness.

## Build and run native benchmarks

Build the optional benchmark binary once, on an idle host:

```bash
bash scripts/build-model-bench.sh
```

This validates/builds the pinned runtime using the existing build script, then
builds `llama-bench` with `nproc` parallelism. It does **not** execute a benchmark.
Do not overlap this build with a kernel or other optimized build.

Preview and run an example:

```bash
bash scripts/benchmark-model.sh --model models/gemma4-heretic/Gemma-4-12B-it-heretic-Q6_K.gguf
# Deliberate exclusive handoff; never stop a backend hosting the active agent:
systemctl --user stop local-ai-qualification.service llama-router.service
bash scripts/benchmark-model.sh \
  --model models/gemma4-heretic/Gemma-4-12B-it-heretic-Q6_K.gguf \
  --confirm-kernel --execute
# Restore normal service when finished:
systemctl --user start llama-router.service
```

`--confirm-kernel` means the operator has verified the intended boot/kernel and
explicitly authorizes this performance run. Reboot alone is not authorization.
The config defaults request GPU offload; `--gpu-layers 0` requests a CPU baseline.
For split GGUFs pass the first shard. Native results measure prompt processing and
token generation, **not** coding quality or Hermes agent reliability. They do not
apply the router's full chat/MTP preset: the recorded argv is the benchmark
configuration. Use identical workload, quantization, devices and settings for
meaningful comparisons; do not label different configurations a model ranking.

### Explicit private benchmark runtime and a small diagnostic plan

`benchmark` accepts CLI-only `--bench-binary /absolute/path/to/llama-bench`.
It selects a local executable without building, copying, installing or symlinking
anything. The resolved explicit path is used by both command construction and
preflight. Without this option the existing `upstream/llama.cpp/build/bin/llama-bench`
target is unchanged; no private build is discovered or selected automatically.
A valid path is not proof of its runtime/library closure, model fit or admission.

For a separately admitted compatible CPU build, preview a small load/decode smoke:

```bash
bash scripts/benchmark-model.sh \
  --bench-binary /path/to/private/build-cpu/bin/llama-bench \
  --model /path/to/first-shard.gguf \
  --devices none --gpu-layers 0 \
  --prompt-tokens 16 --generation-tokens 8 --repetitions 1 \
  --threads 2 --timeout 300 \
  --load-mode mmap --lazy-mode on --no-repack --no-warmup --offline
```

`none` is accepted only with zero GPU layers and omits native `-ts`; the ordinary
GPU device/split validation remains unchanged. The additional controls are opt-in
and CLI-only, not new persistent JSON keys: this narrow surface supports explicit
`mmap` and lazy `on`, projects `--no-repack` to native `--repack 0`, and forwards
`--no-warmup`/`--offline`. Omitted controls leave the previous native defaults alone.
It provides no arbitrary native-argument passthrough or diagnostic guard waiver.

With a runtime built from upstream llama.cpp source revision `ded522f830`, this
requests separate pp16 and tg8 cases, not combined 16+8; its context alignment
rounds both requests to 256. Native default
K/V types are f16. Source-marked PLE lazy reads use the CPU buffer when mmap is
supported; this is not a measured residency or peak-memory guarantee. A one-layer
HIP comparison needs its own explicit compatible binary, ROCm devices/split and
fresh admission; it is not a full three-device throughput result.

This is a plan until `--confirm-kernel --execute` is separately authorized and
the existing lease, storage, competing-workload and RAM guards pass; the kernel
check is only the operator's `--confirm-kernel` attestation. `--offline` is
forwarded to the native tool; the launcher enforces no network isolation.
No-warmup skips benchmark warmup, not all runtime initialization/probes. The 300 s
timeout and 16 GiB available-RAM floor do not supply a hard model working-set/VRAM
or cumulative CPU cap. Benchmark random-token decode is not readable-response,
template, tool, vision, MTP or role-quality proof; real-process custody and
resource acceptance remain separate obligations (see the custody rules below).

## Preflight, ownership and reports

Qualification and benchmarks identify the containing filesystems of the repository,
the selected benchmark model (or default qualification model directory), and the
actual report location at `logs/model-runs`. The output location is resolved once
and shared between preflight and directory creation, so separate output mounts
and symlink targets are checked too. If it does not exist yet, preflight checks
its nearest existing ancestor without creating any output directory. Btrfs uses
`btrfs device stats --check` and requires complete, zero error counters for every
reported device. ZFS retains the explicit
`zpool status -x` healthy result. Missing tools, failed or malformed observations
and unsupported filesystems refuse execution; Btrfs does not require ZFS tools.
Healthy read-only model storage remains usable; the normal run-directory creation
must still succeed before a child can start.

Execution also refuses if the qualification lock is busy, recognized
compiler/download processes are active, or available RAM is below 16 GiB.
Benchmarks additionally refuse live `llama-*` processes. The RAM threshold is only
a minimum, not proof that the selected model fits. Process inspection across this repository reads
`stat`, `comm`, `cgroup` and the `cwd` symlink, never `cmdline`: Linux serves
`cmdline` through `access_remote_vm`, so inspecting a compiler that holds its own
mmap write lock can block the inspector. Classification from a task name is
coarser than an argument vector and therefore blocks on more, which is the safe
direction for a refusal check.
This is conservative preflight, not system-wide exclusion: unrelated Python/GPU
work or a workload starting later still requires operator discipline. Do not run
other model clients, downloads, mining-heavy tests or builds during measurement.

Storage checks are current observations, not proof of full filesystem, hardware
or model-content integrity. Preserve incident history separately from current
admission; resetting an error counter does not itself repair damaged data.
Serving remains a separate user decision; it does not assert storage health.

Every admitted run gets a unique ignored directory in `logs/model-runs/`:

- `report.json`: command, mode, boot/kernel identity, outcome and exit status;
- `stdout.log` and `stderr.log`: native output;
- for a successful benchmark, `stdout.log` contains native JSON metrics.

Qualification leaves its detailed gate evidence in existing qualification locations.
No qualification pass is fabricated from a process merely starting. Interrupted
and failed reports remain available. Do not interpret an interrupted benchmark as
a measured result. Failed preflight prints a reason and exits before creating a run
directory. Once `execute` is entered, caught failures are recorded in the run
(on stderr, with the final run state, if `report.json` cannot be written) and are
not wrapper preflight refusals. A failure printing `Report directory:` happens
before `execute`: it can leave a directory but no report and no dispatched child.
Not every pre-dispatch print failure produces a report.

The child starts as the leader of a new session; `report.json` records its custody
(dispatch state, leader pid, signals sent and received, leader exit status):

- Before creation, the report says `dispatching`, not `not-dispatched`, and has
  no pid. The returned child and its known identity are adopted before closing
  stdout/stderr or publishing its dispatch receipt. A final `not-dispatched`
  requires an established no-child path (before creation, or CPython's cleaned-up
  exec/chdir `OSError`); an indeterminate constructor failure without a returned
  handle is `uncertain`, not proof no child exists. This does not promise custody
  recovery from arbitrary post-fork failures or `MemoryError`.

- INT/TERM/HUP sent to the runner are only recorded until the final report is
  written, so they cannot abandon a child being created or cut cleanup short. The
  runner blocks no signal, so it adds no mask for the child to inherit; SIGCHLD is
  reset to its default for the run, so an inherited ignore cannot autoreap the child.
- The leader's exit is observed without reaping it. After exit, timeout or
  interrupt, live members of its session (its process group, plus members that
  moved group with `setpgid`, signalled through a re-checked pidfd) get TERM, then
  KILL, each with a 10 s grace period. The leader is reaped only once it has
  exited and two consecutive session observations were empty. A `Z` thread-group
  leader with `num_threads > 1` is still a live member; unusable thread metadata
  fails closed. The unreaped leader pins the signalled ids until consumption.
  Consecutive scans catch a one-scan gap, not arbitrary concurrent fork or
  `setsid` escape; they do not make `/proc` observations atomic.
- An undelivered leader status, a refused signal or a session still populated
  after KILL is `cleanup-failed` (exit 1): nothing more is signalled and an
  unknown status is never reported as success.
- Descendants that start another session (`setsid`), including the qualification
  supervisor's own step children, are not observed or signalled here; closing
  them needs separately admitted containment such as a cgroup.
- The benchmark lease fd must be at least 3; a standard-descriptor collision is
  refused before dispatch. The descriptor is passed to the child, not verified
  held: exclusion remains only while some holder keeps an OFD reference. Failed
  inheritance or a child/descendant closing its descriptor can release the lease
  after the parent closes its own copy, even with unresolved live work. Passing
  alone proves neither lifetime custody nor containment (NAT-4 remains partial).
  No parent-death signal is set: after the runner's death a surviving child has
  no runner-owned timeout. The report can stay `running` with `dispatching` and
  no pid if death precedes the dispatch receipt; only a published receipt gives
  the leader pid. In this window, or when creation is indeterminate, the lease
  field says passing is unconfirmed: it does not prove the child lacks a copy.
  A definite not-passed label is reserved for established no-child paths.
  These source/mock corrections do not establish actual OFD or parent-death
  behavior; retained NAT-4 test names describe fd-passing or modeled references,
  not real lease lifetime or parent death.

This custody is proven only against synthetic process, signal, wait and lease
fakes, not on real processes.

Exit status: 0 success or valid preview, 2 invalid configuration/acknowledgement;
the wrapper's preflight/lock refusal is 75 before a run directory is created.
After dispatch, the child's positive failure code is passed through: a
qualification lease race can legitimately return its own 75 after run-directory
creation, and child exits 124/130 are also possible. Numeric exit alone does not
distinguish those from wrapper outcomes: use `report.status` (`failed` for a
child failure, `interrupted` for wrapper timeout 124 or interrupt 130,
`cleanup-failed` for unsettled cleanup). Dispatch/report/publication/cleanup
failures return 1. Reports never overwrite prior runs.

## Publish measured throughput as markdown

Throughput is deliberately not part of `local-ai-qualification.service`,
which records `benchmark_performed: false`. The qualification answers "does this
preset work"; this lane answers "how fast was it in one measured run", and the
two are kept apart so a rate can never stand in for a gate.

`scripts/bench_report.py` turns run directories that already exist under
`logs/model-runs/` into one markdown file per weight file under
[`docs/benchmarks/`](benchmarks/README.md). It never loads a model, never
touches a GPU and never starts or stops a service:

```bash
bash scripts/bench-reports.sh \
  logs/model-runs/benchmark-XXXXXXXX \
  gemma4-heretic-vision=logs/model-runs/benchmark-YYYYYYYY
```

A run directory usually identifies its own preset from the weight path in the
recorded argv. `alias=directory` is required only where two presets share one
GGUF, which is every vision sibling: the projector is the difference, and
`llama-bench` does not load it.

The writer refuses rather than approximating:

- **No native JSON, no artifact.** A run whose `report.json` is missing, is not
  `passed`, has no genuine integer-zero child exit status, recorded no
  `native_results`, or whose `stdout.log` does not parse
  into complete rows produces a refusal and exit status 2. Nothing is estimated
  from a wall clock, and an interrupted run stays a recorded interruption.
  Both report modes also refuse a non-object `report.json`, a non-string or
  empty `native_results` path, invalid text encoding, and JSON decoder numeric
  or recursion-limit errors with the same exit status 2 before publishing.
  Inputs are not rewritten. This is error handling, not an input-size, memory,
  path-isolation or whole-publication transaction guarantee.
- **Keep draft modes separate.** A native `llama-bench` measurement without a
  draft cannot establish DFlash throughput. Compare like-for-like settings;
  use the serving endpoint to measure the actual target and draft pair.

- **No two runs under one alias.** The surviving file would carry the other
  run's argv.
- **No placement the alias does not serve.** The `-ts` in the recorded argv is
  compared with `llama-models.ini` by ratio, so `6/6/6` and `1,1,1` agree while
  `1,1,1` and `5,8,4` do not.

Usability notes are read from `verification/router-functional/evidence/` as
pass/fail with the gate's own timestamp. No quality score is computed, a gate
failure is never restated as a pass, and a model absent from that evidence is
reported as absent rather than as passing.

VRAM and RAM are reported only when they were measured. Sample them beside a run
by pointing the sampler at the report directory the benchmark printed:

```bash
python3 scripts/bench_report.py sample --into logs/model-runs/benchmark-XXXXXXXX &
# ... the benchmark runs ...
kill -TERM %1
```

It republishes peaks atomically on every tick, so stopping it at any moment
leaves a valid file. Without it, an artifact says the residency was not measured
rather than reporting the allocation request as though it were.

Artifacts are tracked, so a newly benchmarked model needs a row in
[`docs/reference/COVERAGE-MAP.md`](reference/COVERAGE-MAP.md) before the
documentation suite passes.

## CPU-only diagnostic reports (explicit opt-in)

The normal `bench-reports.sh` wrapper still selects `bench_report.py write` and
requires the GPU tensor split the alias serves. It must not silently reinterpret
a CPU run as a serving-preset measurement. For an **already completed, admitted**
CPU benchmark, use the separate Python subcommand:

```bash
python3 scripts/bench_report.py cpu-diagnostic \
  gemma4-heretic-vision=logs/model-runs/benchmark-XXXXXXXX
```

This reads existing reports only; it neither authorizes nor executes a benchmark.
The recorded command must explicitly contain `-dev none -ngl 0 -o json`, the
maintained `-m/-t/-p/-n/-r` arguments and no tensor split. Optional producer flags
`-lm`, `-lzm`, `--repack`, `--no-warmup` and `--offline` are retained. Unknown or
duplicate options refuse rather than permitting a hidden device/offload override.
Native JSON must be complete, finite/nonnegative measurements remain required,
recorded token counts must match the native workload, and the report must record
`passed` with an integer exit code zero. Contradictory native GPU-layer metadata
also refuses; absent optional backend/device metadata is not guessed.
Exactly one separate prompt row and one separate generation row are required;
extra combined-workload rows are refused rather than silently ignored.

The default output is `docs/benchmarks/cpu-diagnostics/`, with
`ALIAS-cpu-diagnostic.md` and `README-cpu-diagnostics.md`. These distinct names do
not replace the normal GPU/serving artifacts even when `--out` names their
directory. The CPU index is alphabetical only: no MTP/weight ranking, functional
PASS, measured memory-fit or serving-rate claim is inferred. Exact recorded argv
and native row values remain in the diagnostic, including optional metadata.
Existing CPU target paths are never replaced; select a new `--out` directory for
another publication. All targets are checked before any output is written, and
exclusive file creation also refuses a target appearing during publication.
Publication is no-clobber, not a multi-file transaction: an I/O failure or late
conflict can leave earlier newly created CPU files, never replacement artifacts.
This report does not clear artifact, runtime, exclusion, fit or real-role gates.

## Asking an agent to operate this

Examples:

- "Preview qualification with scripts/qualify-models.sh --plan; do not execute."
- "Run scripts/qualify-models.sh --execute and summarize the report and failed gates."
- "I verified the intended kernel and authorize a benchmark. Run benchmark-model.sh
  for this GGUF using config/model-runs.json and report the native results."
- "Tune a copied benchmark config, show me the plan, and wait before execution."

An agent must honor the same lock, preflight and approval boundaries. Scripts do
not grant permission to stop services or override system security. Prefer one
coherent run and saved evidence over reimplementing the workflow in a chat.
