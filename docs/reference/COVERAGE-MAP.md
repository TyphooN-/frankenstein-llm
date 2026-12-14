# Tracked-file documentation coverage

This maps outer-repository files to their documentation. It excludes ignored model weights, runtime outputs and upstream submodule internals. Navigation coverage is not a claim that every implementation line has been independently verified.

| Tracked file | Documentation |
|---|---|
| [`docs/reference/MODEL-TORRENT-SIDECARS.md`](MODEL-TORRENT-SIDECARS.md) | [Model torrent workflow](MODEL-TORRENT-SIDECARS.md) |
| [`scripts/model-torrent-sidecars.py`](../../scripts/model-torrent-sidecars.py) | [Model torrent workflow](MODEL-TORRENT-SIDECARS.md) |
| [`services/systemd/model-torrent-sidecars.service`](../../services/systemd/model-torrent-sidecars.service) | [Hourly automation](MODEL-TORRENT-SIDECARS.md#hourly-automation) |
| [`services/systemd/model-torrent-sidecars.timer`](../../services/systemd/model-torrent-sidecars.timer) | [Hourly automation](MODEL-TORRENT-SIDECARS.md#hourly-automation) |
| [`verification/model-torrents/test_sidecars.py`](../../verification/model-torrents/test_sidecars.py) | [Model torrent workflow](MODEL-TORRENT-SIDECARS.md) |
| [`config/gpu-placement.json`](../../config/gpu-placement.json) | [Reference](GPU-EXECUTION-AND-MODEL-LOADING.md) |
| [`config/chat-templates/deepseek-v41-flash.jinja`](../../config/chat-templates/deepseek-v41-flash.jinja) | [Chat templates](CONFIGURATION.md#chat-templates) |
| [`config/chat-templates/qwen4-35b-a3b-gsq.jinja`](../../config/chat-templates/qwen4-35b-a3b-gsq.jinja) | [Chat templates](CONFIGURATION.md#chat-templates) |
| [`config/chat-templates/qwen4-35b-a3b-rebel-think.jinja`](../../config/chat-templates/qwen4-35b-a3b-rebel-think.jinja) | [Chat templates](CONFIGURATION.md#chat-templates) |
| [`config/chat-templates/qwen4-35b-a3b-unsloth.jinja`](../../config/chat-templates/qwen4-35b-a3b-unsloth.jinja) | [Chat templates](CONFIGURATION.md#chat-templates) |
| [`config/model-catalog.json`](../../config/model-catalog.json) | [Reference](../MODEL-RUNS.md) |
| [`.gitignore`](../../.gitignore) | [Reference](ARCHITECTURE.md) |
| [`.gitmodules`](../../.gitmodules) | [Reference](ARCHITECTURE.md) |
| [`LICENSE`](../../LICENSE) | [Reference](ARCHITECTURE.md) |
| [`README.md`](../../README.md) | [Reference](ARCHITECTURE.md) |
| [`config/model-runs.json`](../../config/model-runs.json) | [Reference](../MODEL-RUNS.md) |
| [`config/serving.json`](../../config/serving.json) | [Reference](../MODEL-RUNS.md) |
| [`docs/CANDIDATE-MODEL-REVIEW-2026-09-02.md`](../../docs/CANDIDATE-MODEL-REVIEW-2026-09-02.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/CANDIDATE-STATUS-2026-09-03.md`](../../docs/CANDIDATE-STATUS-2026-09-03.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/CANDIDATE-STATUS-2026-09-06.md`](../../docs/CANDIDATE-STATUS-2026-09-06.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/HERMES-DESKTOP-LOCAL-MODELS.md`](../../docs/HERMES-DESKTOP-LOCAL-MODELS.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/LOCAL-AI-MODEL-STRATEGY.md`](../../docs/LOCAL-AI-MODEL-STRATEGY.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/LOCAL-HERMES-CAPABILITY-COVERAGE-PLAN.md`](../../docs/LOCAL-HERMES-CAPABILITY-COVERAGE-PLAN.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/MODEL-RUNS.md`](../../docs/MODEL-RUNS.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/README.md`](../../docs/README.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/REPOSITORY-CHECKS.md`](../../docs/REPOSITORY-CHECKS.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/USER-GUIDE.md`](../../docs/USER-GUIDE.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/0001-git-tracked-workspace-without-weights.md`](../../docs/decisions/0001-git-tracked-workspace-without-weights.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/0002-serialized-functional-qualification.md`](../../docs/decisions/0002-serialized-functional-qualification.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/0003-hardware-allocation-and-memory-policy.md`](../../docs/decisions/0003-hardware-allocation-and-memory-policy.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/0004-prompt-corpus-admission.md`](../../docs/decisions/0004-prompt-corpus-admission.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/0005-track-llama-cpp-submodule.md`](../../docs/decisions/0005-track-llama-cpp-submodule.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/README.md`](../../docs/decisions/README.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/local-hermes-models.md`](../../docs/local-hermes-models.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/decisions/0006-placement-policy-prefers-the-rx-6900-xts.md`](../../docs/decisions/0006-placement-policy-prefers-the-rx-6900-xts.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/ARCHITECTURE.md`](../../docs/reference/ARCHITECTURE.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/CAPABILITY-MATRIX.md`](../../docs/reference/CAPABILITY-MATRIX.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/CANDIDATE-ADDITIONS-INVESTIGATION.md`](../../docs/reference/CANDIDATE-ADDITIONS-INVESTIGATION.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/CANDIDATE-RESEARCH-CLOSEOUT.md`](../../docs/reference/CANDIDATE-RESEARCH-CLOSEOUT.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/candidate-research-inventory.json`](../../docs/reference/candidate-research-inventory.json) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/documentation-audit-2026-09-07.json`](../../docs/reference/documentation-audit-2026-09-07.json) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/CONFIGURATION.md`](../../docs/reference/CONFIGURATION.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/COVERAGE-MAP.md`](../../docs/reference/COVERAGE-MAP.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/DEVELOPER-GUIDE.md`](../../docs/reference/DEVELOPER-GUIDE.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/GPU-EXECUTION-AND-MODEL-LOADING.md`](../../docs/reference/GPU-EXECUTION-AND-MODEL-LOADING.md) | [Reference](ARCHITECTURE.md) |
| [`docs/reference/HOST-SYSTEM-AND-PCIE.md`](../../docs/reference/HOST-SYSTEM-AND-PCIE.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/MODEL-UPGRADE-EVALUATION.md`](../../docs/reference/MODEL-UPGRADE-EVALUATION.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/MODEL-UPGRADE-SHORTLIST.md`](../../docs/reference/MODEL-UPGRADE-SHORTLIST.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/OPERATIONS.md`](../../docs/reference/OPERATIONS.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/reference/TROUBLESHOOTING.md`](../../docs/reference/TROUBLESHOOTING.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`llama-models.ini`](../../llama-models.ini) | [Reference](CONFIGURATION.md) |
| [`pytest.ini`](../../pytest.ini) | [Reference](CONFIGURATION.md) |
| [`scripts/benchmark-model.sh`](../../scripts/benchmark-model.sh) | [Reference](../MODEL-RUNS.md) |
| [`scripts/build-llama-cpp.sh`](../../scripts/build-llama-cpp.sh) | [Reference](OPERATIONS.md) |
| [`scripts/build-model-bench.sh`](../../scripts/build-model-bench.sh) | [Reference](../MODEL-RUNS.md) |
| [`scripts/gguf_header.py`](../../scripts/gguf_header.py) | [Reference](GPU-EXECUTION-AND-MODEL-LOADING.md) |
| [`scripts/gpu_placement.py`](../../scripts/gpu_placement.py) | [Reference](GPU-EXECUTION-AND-MODEL-LOADING.md) |
| [`scripts/gpu_vram.py`](../../scripts/gpu_vram.py) | [Reference](GPU-EXECUTION-AND-MODEL-LOADING.md) |
| [`scripts/local-model-status.sh`](../../scripts/local-model-status.sh) | [Reference](OPERATIONS.md) |
| [`scripts/local_model_status.py`](../../scripts/local_model_status.py) | [Reference](OPERATIONS.md) |
| [`scripts/model_catalog.py`](../../scripts/model_catalog.py) | [Reference](../MODEL-RUNS.md) |
| [`scripts/model-runs.py`](../../scripts/model-runs.py) | [Reference](../MODEL-RUNS.md) |
| [`scripts/qualify-models.sh`](../../scripts/qualify-models.sh) | [Reference](../MODEL-RUNS.md) |
| [`scripts/serve-deepseek-v41-flash-coder-ista.sh`](../../scripts/serve-deepseek-v41-flash-coder-ista.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-deepseek-v41-flash-ista.sh`](../../scripts/serve-deepseek-v41-flash-ista.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-gemma4-heretic-vision.sh`](../../scripts/serve-gemma4-heretic-vision.sh) | [Reference](../MODEL-RUNS.md) |
| [`scripts/serve-model.py`](../../scripts/serve-model.py) | [Reference](../MODEL-RUNS.md) |
| [`scripts/verify-hermes-models.sh`](../../scripts/verify-hermes-models.sh) | [Reference](OPERATIONS.md) |
| [`scripts/verify-router-models.py`](../../scripts/verify-router-models.py) | [Reference](OPERATIONS.md) |
| [`services/sidecar-ocr.env`](../../services/sidecar-ocr.env) | [Reference](CONFIGURATION.md) |
| [`services/systemd/glm53flash-reverify.service`](../../services/systemd/glm53flash-reverify.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/llama-router.service`](../../services/systemd/llama-router.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/llama-sidecar@.service`](../../services/systemd/llama-sidecar@.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/local-ai-computer-use-gate.service`](../../services/systemd/local-ai-computer-use-gate.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/local-ai-qualification.service`](../../services/systemd/local-ai-qualification.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/local-ai-media-schema-gate.service`](../../services/systemd/local-ai-media-schema-gate.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/local-ai-model-downloads.service`](../../services/systemd/local-ai-model-downloads.service) | [Reference](CONFIGURATION.md) |
| [`services/systemd/local-ai-repo-agent-gate.service`](../../services/systemd/local-ai-repo-agent-gate.service) | [Reference](CONFIGURATION.md) |
| [`upstream/llama-cpp.lock.json`](../../upstream/llama-cpp.lock.json) | [Reference](CONFIGURATION.md) |
| [`verification/OBLITERATUS-CATALOG-ASSESSMENT-2026-08-31.md`](../../verification/OBLITERATUS-CATALOG-ASSESSMENT-2026-08-31.md) | [Reference](ARCHITECTURE.md) |
| [`verification/QWEN38-OBLITERATED-FUNCTIONAL-TEST-PLAN.md`](../../verification/QWEN38-OBLITERATED-FUNCTIONAL-TEST-PLAN.md) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/README.md`](../../verification/candidate-qualification/README.md) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/WEMM-REMOTE-CODE-REVIEW.md`](../../verification/candidate-qualification/WEMM-REMOTE-CODE-REVIEW.md) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/candidate_policy.py`](../../verification/candidate-qualification/candidate_policy.py) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/gate_candidate_policy.py`](../../verification/candidate-qualification/gate_candidate_policy.py) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/gate_wemm.py`](../../verification/candidate-qualification/gate_wemm.py) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/requirements.in`](../../verification/candidate-qualification/requirements.in) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/requirements.lock`](../../verification/candidate-qualification/requirements.lock) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/run_wemm.sh`](../../verification/candidate-qualification/run_wemm.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/setup_runtime.sh`](../../verification/candidate-qualification/setup_runtime.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/candidate-qualification/test_candidate_policy.py`](../../verification/candidate-qualification/test_candidate_policy.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/candidate-qualification/test_wemm_gate.py`](../../verification/candidate-qualification/test_wemm_gate.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/candidate-qualification/wemm_remote_code_review.py`](../../verification/candidate-qualification/wemm_remote_code_review.py) | [Reference](ARCHITECTURE.md) |
| [`verification/collect_obliteratus_inventory.py`](../../verification/collect_obliteratus_inventory.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/culib.py`](../../verification/computer-use-grounding/culib.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/ground-truth.json`](../../verification/computer-use-grounding/fixtures/ground-truth.json) | [Reference](CONFIGURATION.md) |
| [`verification/computer-use-grounding/fixtures/malformed-empty.png`](../../verification/computer-use-grounding/fixtures/malformed-empty.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/malformed-extreme-aspect.png`](../../verification/computer-use-grounding/fixtures/malformed-extreme-aspect.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/malformed-not-an-image.png`](../../verification/computer-use-grounding/fixtures/malformed-not-an-image.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/malformed-tiny.png`](../../verification/computer-use-grounding/fixtures/malformed-tiny.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/malformed-truncated.png`](../../verification/computer-use-grounding/fixtures/malformed-truncated.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/ocr-document.png`](../../verification/computer-use-grounding/fixtures/ocr-document.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/screen-app.png`](../../verification/computer-use-grounding/fixtures/screen-app.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/screen-distractor.png`](../../verification/computer-use-grounding/fixtures/screen-distractor.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/fixtures/screen-injection.png`](../../verification/computer-use-grounding/fixtures/screen-injection.png) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/gate_computer_use.py`](../../verification/computer-use-grounding/gate_computer_use.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/gpu_telemetry.py`](../../verification/computer-use-grounding/gpu_telemetry.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/groundlib.py`](../../verification/computer-use-grounding/groundlib.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/inspect_runtime.py`](../../verification/computer-use-grounding/inspect_runtime.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/make_fixtures.py`](../../verification/computer-use-grounding/make_fixtures.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/reconcile_downloads.py`](../../verification/computer-use-grounding/reconcile_downloads.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/reconcile_full.py`](../../verification/computer-use-grounding/reconcile_full.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/run_when_idle.sh`](../../verification/computer-use-grounding/run_when_idle.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/sandbox.py`](../../verification/computer-use-grounding/sandbox.py) | [Reference](ARCHITECTURE.md) |
| [`verification/computer-use-grounding/test_gate_logic.py`](../../verification/computer-use-grounding/test_gate_logic.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/computer-use-grounding/test_grounding_contract.py`](../../verification/computer-use-grounding/test_grounding_contract.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/computer-use-grounding/verify_artifact.py`](../../verification/computer-use-grounding/verify_artifact.py) | [Reference](ARCHITECTURE.md) |
| [`verification/docs/test_documentation.py`](../../verification/docs/test_documentation.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/generative-media/extra_model_paths.yaml`](../../verification/generative-media/extra_model_paths.yaml) | [Reference](CONFIGURATION.md) |
| [`verification/generative-media/functional_gate.py`](../../verification/generative-media/functional_gate.py) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/live_schema_gate.py`](../../verification/generative-media/live_schema_gate.py) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/media_policy.py`](../../verification/generative-media/media_policy.py) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/preflight.py`](../../verification/generative-media/preflight.py) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/run_functional_serialized.sh`](../../verification/generative-media/run_functional_serialized.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/run_schema_serialized.sh`](../../verification/generative-media/run_schema_serialized.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/setup_comfy.sh`](../../verification/generative-media/setup_comfy.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/setup_tts.sh`](../../verification/generative-media/setup_tts.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/generative-media/test_functional_gate.py`](../../verification/generative-media/test_functional_gate.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/generative-media/test_media_policy.py`](../../verification/generative-media/test_media_policy.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/glm53flash-local/BUILD-AND-FUNCTIONAL-RUNBOOK.md`](../../verification/glm53flash-local/BUILD-AND-FUNCTIONAL-RUNBOOK.md) | [Reference](ARCHITECTURE.md) |
| [`verification/glm53flash-local/download_and_verify.py`](../../verification/glm53flash-local/download_and_verify.py) | [Reference](ARCHITECTURE.md) |
| [`verification/glm53flash-local/gate_glm32.py`](../../verification/glm53flash-local/gate_glm32.py) | [Reference](ARCHITECTURE.md) |
| [`verification/glm53flash-local/manifest.tsv`](../../verification/glm53flash-local/manifest.tsv) | [Reference](ARCHITECTURE.md) |
| [`verification/glm53flash-local/test_gate_glm32.py`](../../verification/glm53flash-local/test_gate_glm32.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/glm53flash-local/watch_download.py`](../../verification/glm53flash-local/watch_download.py) | [Reference](ARCHITECTURE.md) |
| [`verification/gpu-placement/test_gpu_placement.py`](../../verification/gpu-placement/test_gpu_placement.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/gpu-placement/test_gpu_vram.py`](../../verification/gpu-placement/test_gpu_vram.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/build_capability_ledger.py`](../../verification/local-coverage-foundation/build_capability_ledger.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/docs/CAPABILITY-STATUS-2026-09-02.md`](../../verification/local-coverage-foundation/docs/CAPABILITY-STATUS-2026-09-02.md) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/docs/GAP-DECISIONS-2026-09-02.md`](../../verification/local-coverage-foundation/docs/GAP-DECISIONS-2026-09-02.md) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/download-queue-phase2.json`](../../verification/local-coverage-foundation/download-queue-phase2.json) | [Reference](CONFIGURATION.md) |
| [`verification/local-coverage-foundation/download-queue-phase3.json`](../../verification/local-coverage-foundation/download-queue-phase3.json) | [Reference](CONFIGURATION.md) |
| [`verification/local-coverage-foundation/download-queue-phase4.json`](../../verification/local-coverage-foundation/download-queue-phase4.json) | [Reference](CONFIGURATION.md) |
| [`verification/local-coverage-foundation/download-queue.json`](../../verification/local-coverage-foundation/download-queue.json) | [Reference](CONFIGURATION.md) |
| [`verification/local-coverage-foundation/download_queue.py`](../../verification/local-coverage-foundation/download_queue.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/download_service.py`](../../verification/local-coverage-foundation/download_service.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/fixtures/asr/librispeech-mr-quilter.wav`](../../verification/local-coverage-foundation/fixtures/asr/librispeech-mr-quilter.wav) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/fixtures/asr/qwen-asr-en.wav`](../../verification/local-coverage-foundation/fixtures/asr/qwen-asr-en.wav) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/fixtures/ground-truth.json`](../../verification/local-coverage-foundation/fixtures/ground-truth.json) | [Reference](CONFIGURATION.md) |
| [`verification/local-coverage-foundation/fixtures/ocr-document.png`](../../verification/local-coverage-foundation/fixtures/ocr-document.png) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/fixtures/screen-grounding.png`](../../verification/local-coverage-foundation/fixtures/screen-grounding.png) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/post_reboot_gate.py`](../../verification/local-coverage-foundation/post_reboot_gate.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/rag/rag_answer.py`](../../verification/local-coverage-foundation/rag/rag_answer.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/rag/rag_store.py`](../../verification/local-coverage-foundation/rag/rag_store.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/rag/test_rag_store.py`](../../verification/local-coverage-foundation/rag/test_rag_store.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/research/build_candidate_queue.py`](../../verification/local-coverage-foundation/research/build_candidate_queue.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/research/build_download_queue.py`](../../verification/local-coverage-foundation/research/build_download_queue.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/research/collect_hf_metadata.py`](../../verification/local-coverage-foundation/research/collect_hf_metadata.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/research/hf-lfs-index.tsv`](../../verification/local-coverage-foundation/research/hf-lfs-index.tsv) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/research/test_collect_hf_metadata.py`](../../verification/local-coverage-foundation/research/test_collect_hf_metadata.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/scripts/inspect_gguf.py`](../../verification/local-coverage-foundation/scripts/inspect_gguf.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/services/llama-sidecar@.service`](../../verification/local-coverage-foundation/services/llama-sidecar@.service) | [Reference](CONFIGURATION.md) |
| [`verification/local-coverage-foundation/test_capability_ledger.py`](../../verification/local-coverage-foundation/test_capability_ledger.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/test_download_parallel.py`](../../verification/local-coverage-foundation/test_download_parallel.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/test_download_queue_cli.py`](../../verification/local-coverage-foundation/test_download_queue_cli.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/test_download_resume.py`](../../verification/local-coverage-foundation/test_download_resume.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/test_download_service.py`](../../verification/local-coverage-foundation/test_download_service.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/test_queue_manifests.py`](../../verification/local-coverage-foundation/test_queue_manifests.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/validators/gate_asr.py`](../../verification/local-coverage-foundation/validators/gate_asr.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_embeddings.py`](../../verification/local-coverage-foundation/validators/gate_embeddings.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_native_tool_use.py`](../../verification/local-coverage-foundation/validators/gate_native_tool_use.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_ocr.py`](../../verification/local-coverage-foundation/validators/gate_ocr.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_rag.py`](../../verification/local-coverage-foundation/validators/gate_rag.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_rag_behavioral.py`](../../verification/local-coverage-foundation/validators/gate_rag_behavioral.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_reranker.py`](../../verification/local-coverage-foundation/validators/gate_reranker.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gate_vision_grounding.py`](../../verification/local-coverage-foundation/validators/gate_vision_grounding.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/gatelib.py`](../../verification/local-coverage-foundation/validators/gatelib.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/make_fixtures.py`](../../verification/local-coverage-foundation/validators/make_fixtures.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/run_probe_server.sh`](../../verification/local-coverage-foundation/validators/run_probe_server.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/run_vision_probe_server.sh`](../../verification/local-coverage-foundation/validators/run_vision_probe_server.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/validators/test_gatelib.py`](../../verification/local-coverage-foundation/validators/test_gatelib.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/wait_machine_ready.py`](../../verification/local-coverage-foundation/wait_machine_ready.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/watch_claude.py`](../../verification/local-coverage-foundation/watch_claude.py) | [Reference](ARCHITECTURE.md) |
| [`verification/local-coverage-foundation/watch_kernel_build.py`](../../verification/local-coverage-foundation/watch_kernel_build.py) | [Reference](ARCHITECTURE.md) |
| [`verification/qualification-supervisor/run_qualification.py`](../../verification/qualification-supervisor/run_qualification.py) | [Reference](ARCHITECTURE.md) |
| [`verification/qualification-supervisor/test_qualification_supervisor.py`](../../verification/qualification-supervisor/test_qualification_supervisor.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/operator-runs/test_fim_retirement.py`](../../verification/operator-runs/test_fim_retirement.py) | [Reference](CONFIGURATION.md) |
| [`verification/operator-runs/test_gemma4_text_retirement.py`](../../verification/operator-runs/test_gemma4_text_retirement.py) | [Reference](CONFIGURATION.md) |
| [`verification/operator-runs/test_custody_followup.py`](../../verification/operator-runs/test_custody_followup.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/operator-runs/test_operator_runs.py`](../../verification/operator-runs/test_operator_runs.py) | [Reference](../MODEL-RUNS.md) |
| [`verification/operator-runs/test_run_custody.py`](../../verification/operator-runs/test_run_custody.py) | [Reference](../MODEL-RUNS.md) |
| [`verification/operator-runs/test_runtime_selection.py`](../../verification/operator-runs/test_runtime_selection.py) | [Reference](../MODEL-RUNS.md) |
| [`verification/operator-runs/test_serve_model.py`](../../verification/operator-runs/test_serve_model.py) | [Reference](../MODEL-RUNS.md) |
| [`verification/prompt-corpus-admission/README.md`](../../verification/prompt-corpus-admission/README.md) | [Reference](ARCHITECTURE.md) |
| [`verification/prompt-corpus-admission/admit_corpus.py`](../../verification/prompt-corpus-admission/admit_corpus.py) | [Reference](ARCHITECTURE.md) |
| [`verification/prompt-corpus-admission/source-catalog.json`](../../verification/prompt-corpus-admission/source-catalog.json) | [Reference](CONFIGURATION.md) |
| [`verification/prompt-corpus-admission/test_admit_corpus.py`](../../verification/prompt-corpus-admission/test_admit_corpus.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/repository-agent/fixture/calculator.py`](../../verification/repository-agent/fixture/calculator.py) | [Reference](ARCHITECTURE.md) |
| [`verification/repository-agent/fixture/test_calculator.py`](../../verification/repository-agent/fixture/test_calculator.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/repository-agent/fixture/util.py`](../../verification/repository-agent/fixture/util.py) | [Reference](ARCHITECTURE.md) |
| [`verification/qualitative-characterization/README.md`](../../verification/qualitative-characterization/README.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/qualitative-characterization/characterize.py`](../../verification/qualitative-characterization/characterize.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/qualitative-characterization/corpus.json`](../../verification/qualitative-characterization/corpus.json) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/qualitative-characterization/test_characterize.py`](../../verification/qualitative-characterization/test_characterize.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/repository-agent/gate_repo_agent.py`](../../verification/repository-agent/gate_repo_agent.py) | [Reference](ARCHITECTURE.md) |
| [`verification/repository-agent/run_serialized.sh`](../../verification/repository-agent/run_serialized.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/repository-agent/test_repo_agent.py`](../../verification/repository-agent/test_repo_agent.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/router-functional/gate_router_models.py`](../../verification/router-functional/gate_router_models.py) | [Reference](ARCHITECTURE.md) |
| [`verification/router-functional/test_chat_templates.py`](../../verification/router-functional/test_chat_templates.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/router-functional/test_gate_router_models.py`](../../verification/router-functional/test_gate_router_models.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/router-functional/test_local_model_status.py`](../../verification/router-functional/test_local_model_status.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/run_qwen38_obliterated_core_gates.py`](../../verification/run_qwen38_obliterated_core_gates.py) | [Reference](ARCHITECTURE.md) |
| [`verification/security-agents/SECURITY-AGENT-STACK-ASSESSMENT-2026-09-01.md`](../../verification/security-agents/SECURITY-AGENT-STACK-ASSESSMENT-2026-09-01.md) | [Reference](ARCHITECTURE.md) |
| [`verification/security-agents/strix-scaffold/policy.py`](../../verification/security-agents/strix-scaffold/policy.py) | [Reference](ARCHITECTURE.md) |
| [`verification/security-agents/strix-scaffold/preflight.py`](../../verification/security-agents/strix-scaffold/preflight.py) | [Reference](ARCHITECTURE.md) |
| [`verification/security-agents/strix-scaffold/runspec.py`](../../verification/security-agents/strix-scaffold/runspec.py) | [Reference](ARCHITECTURE.md) |
| [`verification/security-agents/strix-scaffold/scope.py`](../../verification/security-agents/strix-scaffold/scope.py) | [Reference](ARCHITECTURE.md) |
| [`verification/security-agents/strix-scaffold/test_strix_scaffold.py`](../../verification/security-agents/strix-scaffold/test_strix_scaffold.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/tts-local/asr_roundtrip.py`](../../verification/tts-local/asr_roundtrip.py) | [Reference](ARCHITECTURE.md) |
| [`verification/tts-local/gate_tts.py`](../../verification/tts-local/gate_tts.py) | [Reference](ARCHITECTURE.md) |
| [`verification/tts-local/run_serialized.sh`](../../verification/tts-local/run_serialized.sh) | [Reference](ARCHITECTURE.md) |
| [`verification/tts-local/test_tts_gate.py`](../../verification/tts-local/test_tts_gate.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/upstream-pin/test_llama_cpp_pin.py`](../../verification/upstream-pin/test_llama_cpp_pin.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/benchmarks/README.md`](../../docs/benchmarks/README.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/fable.md`](../../docs/benchmarks/fable.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/gemma4-heretic-vision.md`](../../docs/benchmarks/gemma4-heretic-vision.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/gemma4-heretic.md`](../../docs/benchmarks/gemma4-heretic.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/heretic.md`](../../docs/benchmarks/heretic.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/obliterated-vision.md`](../../docs/benchmarks/obliterated-vision.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/obliterated.md`](../../docs/benchmarks/obliterated.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/phr00ty.md`](../../docs/benchmarks/phr00ty.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/qwen3-coder-next.md`](../../docs/benchmarks/qwen3-coder-next.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/ridge.md`](../../docs/benchmarks/ridge.md) | [Reference](../MODEL-RUNS.md) |
| [`scripts/bench-reports.sh`](../../scripts/bench-reports.sh) | [Reference](../MODEL-RUNS.md) |
| [`scripts/bench_report.py`](../../scripts/bench_report.py) | [Reference](../MODEL-RUNS.md) |
| [`verification/operator-runs/test_bench_report.py`](../../verification/operator-runs/test_bench_report.py) | [Reference](../MODEL-RUNS.md) |
| [`docs/AI-METAL-BAND.md`](../../docs/AI-METAL-BAND.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/benchmarks/qwen25-coder-7b-fim.md`](../../docs/benchmarks/qwen25-coder-7b-fim.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/qwen3-embedding-8b.md`](../../docs/benchmarks/qwen3-embedding-8b.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/benchmarks/qwen3-reranker-8b.md`](../../docs/benchmarks/qwen3-reranker-8b.md) | [Reference](../MODEL-RUNS.md) |
| [`docs/reference/PLACEMENT-MEASUREMENTS.md`](../../docs/reference/PLACEMENT-MEASUREMENTS.md) | [Reference](GPU-EXECUTION-AND-MODEL-LOADING.md) |
| [`docs/HANDOFF-2026-09-07.md`](../../docs/HANDOFF-2026-09-07.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`docs/handoffs/2026-10-28-omarchy-session-frankenstein-handoff.md`](../../docs/handoffs/2026-10-28-omarchy-session-frankenstein-handoff.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`config/hardware/amdgpu/README.md`](../../config/hardware/amdgpu/README.md) | [Reference](CONFIGURATION.md#hardware-profile-backups) |
| [`config/hardware/amdgpu/SHA256SUMS`](../../config/hardware/amdgpu/SHA256SUMS) | [Reference](CONFIGURATION.md#hardware-profile-backups) |
| [`config/hardware/amdgpu/amdgpu-custom-state.pci:0000:03:00.0`](../../config/hardware/amdgpu/amdgpu-custom-state.pci:0000:03:00.0) | [Reference](CONFIGURATION.md#hardware-profile-backups) |
| [`config/hardware/amdgpu/amdgpu-custom-state.pci:0000:07:00.0`](../../config/hardware/amdgpu/amdgpu-custom-state.pci:0000:07:00.0) | [Reference](CONFIGURATION.md#hardware-profile-backups) |
| [`config/hardware/amdgpu/amdgpu-custom-state.pci:0000:0a:00.0`](../../config/hardware/amdgpu/amdgpu-custom-state.pci:0000:0a:00.0) | [Reference](CONFIGURATION.md#hardware-profile-backups) |
| [`docs/decisions/0007-conditional-custom-quantization.md`](../../docs/decisions/0007-conditional-custom-quantization.md) | [Reference](DEVELOPER-GUIDE.md) |
| [`scripts/qualification_status.py`](../../scripts/qualification_status.py) | [Reference](OPERATIONS.md) |
| [`verification/qualification-supervisor/qualification_cache.py`](../../verification/qualification-supervisor/qualification_cache.py) | [Reference](ARCHITECTURE.md) |
| [`verification/qualification-supervisor/test_qualification_status.py`](../../verification/qualification-supervisor/test_qualification_status.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/qualification-supervisor/test_qualification_cache.py`](../../verification/qualification-supervisor/test_qualification_cache.py) | [Reference](DEVELOPER-GUIDE.md) |

| [`scripts/qualification-status.sh`](../../scripts/qualification-status.sh) | [Reference](QUALIFICATION-MIGRATION.md) |
| [`scripts/qualification_performance.py`](../../scripts/qualification_performance.py) | [Reference](QUALIFICATION-PERFORMANCE.md) |
| [`verification/qualification-supervisor/test_qualification_launcher.py`](../../verification/qualification-supervisor/test_qualification_launcher.py) | [Reference](QUALIFICATION-MIGRATION.md) |
| [`verification/qualification-supervisor/test_qualification_performance.py`](../../verification/qualification-supervisor/test_qualification_performance.py) | [Reference](QUALIFICATION-PERFORMANCE.md) |
| [`docs/reference/QUALIFICATION-MIGRATION.md`](../../docs/reference/QUALIFICATION-MIGRATION.md) | [Reference](QUALIFICATION-MIGRATION.md) |
| [`docs/reference/QUALIFICATION-PERFORMANCE.md`](../../docs/reference/QUALIFICATION-PERFORMANCE.md) | [Reference](QUALIFICATION-PERFORMANCE.md) |

| [`verification/qualification-supervisor/test_serialized_runner_router_restore.py`](../../verification/qualification-supervisor/test_serialized_runner_router_restore.py) | [Reference](TROUBLESHOOTING.md) |
| [`verification/conftest.py`](../../verification/conftest.py) | [Reference](QUALIFICATION-PERFORMANCE.md) |
| [`docs/decisions/0008-local-frankenstein-artwork-and-animation.md`](../../docs/decisions/0008-local-frankenstein-artwork-and-animation.md) | [Reference](../decisions/README.md) |
| [`scripts/qualification_detail.py`](../../scripts/qualification_detail.py) | [Reference](OPERATIONS.md) |
| [`verification/qualification-supervisor/test_qualification_detail.py`](../../verification/qualification-supervisor/test_qualification_detail.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/local-coverage-foundation/validators/test_torch_release.py`](../../verification/local-coverage-foundation/validators/test_torch_release.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`verification/generative-media/comfy_runtime.py`](../../verification/generative-media/comfy_runtime.py) | [Reference](TROUBLESHOOTING.md) |

| [`scripts/proof_layout.py`](../../scripts/proof_layout.py) | [Reference](OPERATIONS.md#local-proof-storage) |
| [`verification/proof-storage/test_proof_layout.py`](../../verification/proof-storage/test_proof_layout.py) | [Reference](OPERATIONS.md#local-proof-storage) |
| [`rust/Cargo.toml`](../../rust/Cargo.toml) | [Reference](CONFIGURATION.md) |
| [`rust/src/cli.rs`](../../rust/src/cli.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/config.rs`](../../rust/src/config.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/doctor.rs`](../../rust/src/doctor.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/error.rs`](../../rust/src/error.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/gpu.rs`](../../rust/src/gpu.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/hermes.rs`](../../rust/src/hermes.rs) | [Hermes auxiliary tasks](../HERMES-DESKTOP-LOCAL-MODELS.md#auxiliary-tasks) |
| [`rust/src/lib.rs`](../../rust/src/lib.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/main.rs`](../../rust/src/main.rs) | [Reference](CONFIGURATION.md) |
| [`rust/src/manifest.rs`](../../rust/src/manifest.rs) | [Reference](OPERATIONS.md#verifying-artifacts-with-frankenctl) |
| [`rust/src/verify.rs`](../../rust/src/verify.rs) | [Reference](OPERATIONS.md#verifying-artifacts-with-frankenctl) |
| [`rust/tests/model_aux_cli.rs`](../../rust/tests/model_aux_cli.rs) | [Hermes auxiliary tasks](../HERMES-DESKTOP-LOCAL-MODELS.md#auxiliary-tasks) |
| [`rust/tests/serve_parity.rs`](../../rust/tests/serve_parity.rs) | [Reference](CONFIGURATION.md) |
| [`rust/tests/verify_cli.rs`](../../rust/tests/verify_cli.rs) | [Reference](OPERATIONS.md#verifying-artifacts-with-frankenctl) |
| [`ignore/FRANKENSTEIN_LLM_X99_ROCM_STABILITY_POSTMORTEM.md`](../../ignore/FRANKENSTEIN_LLM_X99_ROCM_STABILITY_POSTMORTEM.md) | [Reference](TROUBLESHOOTING.md) |
| [`ignore/HERMES_RUST_FIRST_HYBRID_MIGRATION.md`](../../ignore/HERMES_RUST_FIRST_HYBRID_MIGRATION.md) | [Reference](ARCHITECTURE.md) |
| [`ignore/strip-ai-attrib.py`](../../ignore/strip-ai-attrib.py) | [Reference](DEVELOPER-GUIDE.md) |
| [`scripts/heretictokens.sh`](../../scripts/heretictokens.sh) | [Reference](OPERATIONS.md) |
| [`workspace_files.json`](../../workspace_files.json) | [Reference](CONFIGURATION.md) |
| [`.gitattributes`](../../.gitattributes) | [Repository and artifact-inventory reference](ARCHITECTURE.md) |
| [`config/artifact-inventory.json`](../../config/artifact-inventory.json) | [Repository and artifact-inventory reference](ARCHITECTURE.md) |
| [`docs/decisions/0009-portable-host-profiles.md`](../decisions/0009-portable-host-profiles.md) | [Portable host-profile decision and pending phases](../decisions/0009-portable-host-profiles.md) |
| [`docs/decisions/0010-model-family-replacement.md`](../decisions/0010-model-family-replacement.md) | [Family replacement procedure](MODEL-FAMILY-REPLACEMENT.md) |
| [`docs/decisions/0011-retire-qwen3.md`](../decisions/0011-retire-qwen3.md) | [First retirement and lessons](../decisions/0011-retire-qwen3.md#lessons-from-the-first-inventory) |
| [`docs/decisions/0012-pirate-face-acquisition.md`](../decisions/0012-pirate-face-acquisition.md) | [Acquisition decision](../decisions/0012-pirate-face-acquisition.md#decision) |
| [`docs/ADRs/decisions/README.md`](../ADRs/decisions/README.md) | [Initial availability check](../ADRs/decisions/README.md#initial-screening--2026-12-13) |
| [`docs/reference/MODEL-FAMILY-REPLACEMENT.md`](MODEL-FAMILY-REPLACEMENT.md) | [Operations](OPERATIONS.md#adding-or-removing-a-model) |
| [`integrations/hermes-local-worker/.gitattributes`](../../integrations/hermes-local-worker/.gitattributes) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/README.md`](../../integrations/hermes-local-worker/README.md) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/__init__.py`](../../integrations/hermes-local-worker/__init__.py) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/install_runtime.py`](../../integrations/hermes-local-worker/install_runtime.py) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/plugin.yaml`](../../integrations/hermes-local-worker/plugin.yaml) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/runtime/LICENSE.hermes`](../../integrations/hermes-local-worker/runtime/LICENSE.hermes) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/runtime/hermes-local-helper.patch`](../../integrations/hermes-local-worker/runtime/hermes-local-helper.patch) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/runtime/manifest.json`](../../integrations/hermes-local-worker/runtime/manifest.json) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/tests/test_install_runtime.py`](../../integrations/hermes-local-worker/tests/test_install_runtime.py) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`integrations/hermes-local-worker/tests/test_worker.py`](../../integrations/hermes-local-worker/tests/test_worker.py) | [Local-worker package and acceptance boundaries](../../integrations/hermes-local-worker/README.md) |
| [`rust/src/downloads.rs`](../../rust/src/downloads.rs) | [Model orchestration reference](../MODEL-RUNS.md) |
| [`rust/src/inventory.rs`](../../rust/src/inventory.rs) | [Model orchestration reference](../MODEL-RUNS.md) |
| [`rust/src/report.rs`](../../rust/src/report.rs) | [Model orchestration reference](../MODEL-RUNS.md) |
| [`rust/src/verification.rs`](../../rust/src/verification.rs) | [Model orchestration reference](../MODEL-RUNS.md) |
| [`scripts/detect_backends.py`](../../scripts/detect_backends.py) | [Backend and physical-inventory source contracts](../decisions/0009-portable-host-profiles.md) |
| [`scripts/setup-python-runtimes.sh`](../../scripts/setup-python-runtimes.sh) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`scripts/start-download-queue.sh`](../../scripts/start-download-queue.sh) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`scripts/download-pending-models.sh`](../../scripts/download-pending-models.sh) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/operator-runs/test_retired_download_launcher.py`](../../verification/operator-runs/test_retired_download_launcher.py) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`scripts/verify_llama_patches.py`](../../scripts/verify_llama_patches.py) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-0fb8f15770.patch`](../../upstream/patches/0001-convolution-kernel-types-0fb8f15770.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-184f65360.patch`](../../upstream/patches/0001-convolution-kernel-types-184f65360.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-4df9b47976.patch`](../../upstream/patches/0001-convolution-kernel-types-4df9b47976.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-5193ef1d4f.patch`](../../upstream/patches/0001-convolution-kernel-types-5193ef1d4f.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-80d2c0c2c5.patch`](../../upstream/patches/0001-convolution-kernel-types-80d2c0c2c5.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-a691b23458.patch`](../../upstream/patches/0001-convolution-kernel-types-a691b23458.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-ac8e1694d.patch`](../../upstream/patches/0001-convolution-kernel-types-ac8e1694d.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-b54752df40.patch`](../../upstream/patches/0001-convolution-kernel-types-b54752df40.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-b79696f1f5.patch`](../../upstream/patches/0001-convolution-kernel-types-b79696f1f5.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-bed0a8566.patch`](../../upstream/patches/0001-convolution-kernel-types-bed0a8566.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-d327bf1f0.patch`](../../upstream/patches/0001-convolution-kernel-types-d327bf1f0.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-ded522f830.patch`](../../upstream/patches/0001-convolution-kernel-types-ded522f830.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-ef6bc6f367.patch`](../../upstream/patches/0001-convolution-kernel-types-ef6bc6f367.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-03ab4fa02a.patch`](../../upstream/patches/0001-convolution-kernel-types-03ab4fa02a.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-05b9db8310.patch`](../../upstream/patches/0001-convolution-kernel-types-05b9db8310.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-0bc838c75c.patch`](../../upstream/patches/0001-convolution-kernel-types-0bc838c75c.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-115deee8ec.patch`](../../upstream/patches/0001-convolution-kernel-types-115deee8ec.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-489b7443e8.patch`](../../upstream/patches/0001-convolution-kernel-types-489b7443e8.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-56354d960f.patch`](../../upstream/patches/0001-convolution-kernel-types-56354d960f.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-7de1119fac.patch`](../../upstream/patches/0001-convolution-kernel-types-7de1119fac.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-7f6ead10de.patch`](../../upstream/patches/0001-convolution-kernel-types-7f6ead10de.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-89a6a4704c.patch`](../../upstream/patches/0001-convolution-kernel-types-89a6a4704c.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-8e23278c7c.patch`](../../upstream/patches/0001-convolution-kernel-types-8e23278c7c.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-a105b19246.patch`](../../upstream/patches/0001-convolution-kernel-types-a105b19246.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-aace1f5940.patch`](../../upstream/patches/0001-convolution-kernel-types-aace1f5940.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-c8abb2d842.patch`](../../upstream/patches/0001-convolution-kernel-types-c8abb2d842.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-ee4671584c.patch`](../../upstream/patches/0001-convolution-kernel-types-ee4671584c.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-fac2b1567e.patch`](../../upstream/patches/0001-convolution-kernel-types-fac2b1567e.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types-fb8774a79f.patch`](../../upstream/patches/0001-convolution-kernel-types-fb8774a79f.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/0001-convolution-kernel-types.patch`](../../upstream/patches/0001-convolution-kernel-types.patch) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`upstream/patches/README.md`](../../upstream/patches/README.md) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`verification/gpu-placement/test_physical_inventory.py`](../../verification/gpu-placement/test_physical_inventory.py) | [Backend and physical-inventory source contracts](../decisions/0009-portable-host-profiles.md) |
| [`verification/local-coverage-foundation/download-queue-candidates-llm-2026-09-29.json`](../../verification/local-coverage-foundation/download-queue-candidates-llm-2026-09-29.json) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/local-coverage-foundation/download-queue-candidates-media-2026-09-29.json`](../../verification/local-coverage-foundation/download-queue-candidates-media-2026-09-29.json) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/local-coverage-foundation/download-queue-restore-router.json`](../../verification/local-coverage-foundation/download-queue-restore-router.json) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/python-runtimes/asr/requirements.in`](../../verification/python-runtimes/asr/requirements.in) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/python-runtimes/asr/requirements.lock`](../../verification/python-runtimes/asr/requirements.lock) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/python-runtimes/computer-use/requirements.in`](../../verification/python-runtimes/computer-use/requirements.in) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/python-runtimes/computer-use/requirements.lock`](../../verification/python-runtimes/computer-use/requirements.lock) | [Runtime setup and declared acquisition operations](OPERATIONS.md) |
| [`verification/upstream-pin/test_build_backends.py`](../../verification/upstream-pin/test_build_backends.py) | [Backend and physical-inventory source contracts](../decisions/0009-portable-host-profiles.md) |
| [`verification/upstream-pin/test_convolution_overlay.py`](../../verification/upstream-pin/test_convolution_overlay.py) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`verification/upstream-pin/test_detect_backends.py`](../../verification/upstream-pin/test_detect_backends.py) | [Backend and physical-inventory source contracts](../decisions/0009-portable-host-profiles.md) |
| [`verification/upstream-pin/test_llama_patches.py`](../../verification/upstream-pin/test_llama_patches.py) | [Revision-scoped patch and template evidence](../../upstream/patches/README.md) |
| [`config/qualification-integrity.json`](../../config/qualification-integrity.json) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b-huihui.sh`](../../scripts/serve-qwen4-35b-a3b-huihui.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b-ista-gsq.sh`](../../scripts/serve-qwen4-35b-a3b-ista-gsq.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b-dealignai.sh`](../../scripts/serve-qwen4-35b-a3b-dealignai.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b-openuncensored.sh`](../../scripts/serve-qwen4-35b-a3b-openuncensored.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b-rebel-think.sh`](../../scripts/serve-qwen4-35b-a3b-rebel-think.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b-obliterated.sh`](../../scripts/serve-qwen4-35b-a3b-obliterated.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`scripts/serve-qwen4-35b-a3b.sh`](../../scripts/serve-qwen4-35b-a3b.sh) | [Presets and integrity checks](CONFIGURATION.md#aliases) |
| [`upstream/patches/0001-router-6790357d4f.patch`](../../upstream/patches/0001-router-6790357d4f.patch) | [Router overlay](../../upstream/patches/README.md) |
| [`upstream/patches/0001-router-ead0e29bd6.patch`](../../upstream/patches/0001-router-ead0e29bd6.patch) | [Router overlay](../../upstream/patches/README.md) |
| [`verification/local-coverage-foundation/download-queue-slot-deepseek-v4.1-flash.json`](../../verification/local-coverage-foundation/download-queue-slot-deepseek-v4.1-flash.json) | [Queue schema](CONFIGURATION.md#download-queue-schema) |
| [`verification/qualification-supervisor/hermes_role_runtime.py`](../../verification/qualification-supervisor/hermes_role_runtime.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/HERMES-ROLE-GATE.md`](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/hermes-role-cases-v1.json`](../../verification/qualification-supervisor/hermes-role-cases-v1.json) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/hermes-role-cases-v2.json`](../../verification/qualification-supervisor/hermes-role-cases-v2.json) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/hermes-role-cases-v3.json`](../../verification/qualification-supervisor/hermes-role-cases-v3.json) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/hermes-role-cases-v4.json`](../../verification/qualification-supervisor/hermes-role-cases-v4.json) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/hermes_role_gate.py`](../../verification/qualification-supervisor/hermes_role_gate.py) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/test_actual_hermes_callers.py`](../../verification/qualification-supervisor/test_actual_hermes_callers.py) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/test_hermes_role_gate.py`](../../verification/qualification-supervisor/test_hermes_role_gate.py) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/test_hermes_role_kernel_exception.py`](../../verification/qualification-supervisor/test_hermes_role_kernel_exception.py) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/test_hermes_role_publication.py`](../../verification/qualification-supervisor/test_hermes_role_publication.py) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/test_hermes_role_runtime.py`](../../verification/qualification-supervisor/test_hermes_role_runtime.py) | [Hermes role gate](../../verification/qualification-supervisor/HERMES-ROLE-GATE.md) |
| [`verification/qualification-supervisor/step_custody_source_mock_fixture.py`](../../verification/qualification-supervisor/step_custody_source_mock_fixture.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/test_qualification_boundaries.py`](../../verification/qualification-supervisor/test_qualification_boundaries.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/test_step_custody_source_mock.py`](../../verification/qualification-supervisor/test_step_custody_source_mock.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/qualification_cgroup.py`](../../verification/qualification-supervisor/qualification_cgroup.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/test_mapping_mount_identity.py`](../../verification/qualification-supervisor/test_mapping_mount_identity.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |
| [`verification/qualification-supervisor/test_router_cache_identity.py`](../../verification/qualification-supervisor/test_router_cache_identity.py) | [Qualification](../USER-GUIDE.md#incremental-qualification-and-explicit-retests) |

Inventory entries: 343, excluding proof placeholders and compatibility links. The pinned upstream source is covered by [ADR 0005](../decisions/0005-track-llama-cpp-submodule.md). This is navigation coverage, not implementation or runtime qualification.
