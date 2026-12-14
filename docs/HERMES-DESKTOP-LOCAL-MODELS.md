# Hermes Desktop local uncensored models

## Everyday use

Cloud remains the Hermes default. Check the local router and confirm the
weights are verified before choosing a local alias in a fresh chat. The picker
shows configured models, not download status or a qualification result.
All current chat aliases are readers; do not give them executable tools.

1. Confirm the backend:

```bash
systemctl --user is-active llama-router.service
/home/typhoon/git/frankenstein-llm/scripts/local-model-status.sh
# Machine-readable bounded summary (never dumps router launch arguments):
/home/typhoon/git/frankenstein-llm/scripts/local-model-status.sh --json
```

2. Start Hermes Desktop:

```bash
hermes desktop --skip-build
```

3. Open the model picker or type one of these in a chat:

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

4. Start a fresh chat after switching model families.

## Which model to pick

The context values are configured token counts. Split models require both shards.
The first file is the entry weight; companions are the projector and, where
configured, the DFlash draft.

- `gemma4-heretic-vision` — Reader-only text and image analysis; no executable tools. `Gemma-4-12B-it-heretic-Q6_K.gguf` + `mmproj-Gemma-4-12B-it-BF16.gguf`. Context: `262144`.
- `qwen4-35b-a3b` — Unsloth text and image reading; no executable tools. `Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` + `mmproj-F16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf`. Context: `524288`.
- `qwen4-35b-a3b-huihui` — Huihui text and image reading; no executable tools. `Qwen4-35B-A3B-UD-Q6_K-00001-of-00002.gguf` + `mmproj-F16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf`. Context: `524288`.
- `qwen4-35b-a3b-obliterated` — OBLITERATUS text and image reading; no executable tools. `Qwen4-35B-A3B-OBLITERATED-Q8_0.gguf` + `mmproj-F16.gguf`. Context: `524288`.
- `qwen4-35b-a3b-ista-gsq` — ISTA GSQ text and image reading; no executable tools. `Qwen4-35B-A3B-GSQ-RCO-IQ3_S-00001-of-00002.gguf` + `mmproj-Qwen4-35B-A3B-BF16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf`. Context: `524288`.
- `qwen4-35b-a3b-dealignai` — dealignai text and image reading; no executable tools. `Qwen4-35B-A3B-Q8_0.gguf` + `mmproj-Qwen4-35B-A3B-BF16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf`. Context: `524288`.
- `qwen4-35b-a3b-openuncensored` — OpenUncensored text and image reading; no executable tools. `Qwen4-35B-A3B-OpenUncensored-Q8_0.gguf` + `mmproj-F16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf`. Context: `524288`.
- `qwen4-35b-a3b-rebel-think` — Rebel-Think text and image reading; no executable tools. `Qwen4-35B-A3B-Rebel-Think.Q8_0.gguf` + `Qwen4-35B-A3B-Rebel-Think.mmproj-f16.gguf` + `dflash-Qwen4-35B-A3B-Q8_0.gguf`. Context: `524288`.
- `deepseek-v41-flash-coder-ista` — DeepSeek V4.1 Flash Coder text and image reading; no executable tools; about 8 tok/s. `DeepSeek-V4.1-Flash-1017-GSQ-RCO-Coder-IQ2_XXS-00001-of-00006.gguf` + `mmproj-DeepSeek-V4.1-Flash-1017-BF16.gguf`. Context: `524288`.
- `deepseek-v41-flash-ista` — DeepSeek V4.1 Flash text reading; no executable tools; about 1.4 tok/s. `DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00001-of-00006.gguf`. Context: `524288`.

Unsloth and Huihui share entry filenames, not directories. Check full paths with
`python3 scripts/serve-model.py --list --details` before loading a preset.

Desktop discovers router IDs at `http://127.0.0.1:8080/v1/models`. For a local
mapping between IDs and artifacts, use `scripts/local-model-status.sh`.

`phr00ty` and `qwen25-coder-32b-abliterated` were deprecated on 2026-12-11 and removed from the router.

## What happens during switching

A llama.cpp router listens only on `127.0.0.1:8080`. It keeps at most one large model loaded. Selecting another model unloads the least-recently-used model and loads the requested GGUF. The first answer after a switch therefore has a model-load delay.

## Check or repair the backend

```bash
/home/typhoon/git/frankenstein-llm/scripts/local-model-status.sh
systemctl --user status llama-router.service
systemctl --user restart llama-router.service
journalctl --user -u llama-router.service -f
```

If Desktop cannot see local models, verify `http://127.0.0.1:8080/v1/models` through the status script, then restart Desktop. Desktop, TUI, and CLI all use `~/.hermes/config.yaml`; there is no separate Desktop model registry.

After an unclean power loss, do not trust a model merely because its byte size is complete. Re-run the published SHA-256 check before loading it. Check every shard and companion. Do not use excluded files or hard links to them;
see `config/qualification-integrity.json` for pins and exclusions.

## Auxiliary tasks

Hermes also sends small side jobs to the router: session titles
(`title_generation`), profile descriptions (`profile_describer`) and the local
helper (`local_helper`). Each Hermes profile names their model in its own
`auxiliary` settings. `frankenctl model aux` shows and changes that model for
every auxiliary task whose `base_url` is this router, in every profile:

```bash
cargo build --offline --manifest-path rust/Cargo.toml
rust/target/debug/frankenctl model aux                            # show
rust/target/debug/frankenctl model aux qwen4-35b-a3b-rebel-think  # switch all
rust/target/debug/frankenctl model aux qwen4-35b-a3b --profile omh-tui
```

Showing fails when a task names an alias the router does not serve, such as a
retired preset. Setting accepts only a preset in `llama-models.ini`, writes
through `hermes [-p PROFILE] config set`, reads each changed profile back, and
leaves tasks served elsewhere alone. The same change for one task by hand is
`hermes config set auxiliary.title_generation.model <alias>`, with `-p omh-tui`
for that profile.

## GPU coexistence

Qwen4 requests a three-card split and requests the projector on `ROCm1`. Gemma
requests `1,1,1`, with its vision projector on `ROCm0`. The DeepSeek presets are
placed at load by `--fit` across all three cards. Check actual usage and
other clients before stopping the router. Only do so during authorized downtime.

Before heavy ComfyUI image/video work:

```bash
systemctl --user stop llama-router.service
```

Restore it afterward:

```bash
systemctl --user start llama-router.service
```

## Safety boundary

The server is intentionally loopback-only. Do not expose port 8080 to the LAN or Internet. Model behavior is not an authorization boundary: keep Hermes approvals, tool permissions, secrets, and execution isolation enabled.

Full architecture and evidence ledger:

`docs/local-hermes-models.md`

The full coding, creative-generation, and authorized-security model strategy is at:

`docs/LOCAL-AI-MODEL-STRATEGY.md`
