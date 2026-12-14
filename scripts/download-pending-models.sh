#!/usr/bin/env bash
# Retired unsafe bulk acquisition entry point. No argument enables transfers.
# Canonical request priority and admission are managed separately.
set -euo pipefail
printf '%s\n' 'Download refused: this historical bulk helper is retired.' 'No download, resume, verification, or acquisition admission is provided.' 'Use the canonical request queue and the separately admitted transfer workflow.' >&2
exit 75

# Historical body: inert, incomplete and unverified reference only.
# #!/usr/bin/env bash
# set -uo pipefail
# MODELS="/home/typhoon/git/frankenstein-llm/models/candidates"
# log() { echo "[$(date '+%H:%M:%S')] $*" >&2; }
#
# # 1. MiniMax M3.1 Flash (105 GiB, 4 files)
# mkdir -p "$MODELS/minimax-m31-flash"
# log "Downloading MiniMax M3.1 Flash..."
# for f in \
#   "Mix-128G/MiniMax-M3.1-Flash-abliterated-Mix-128G-00001-of-00003.gguf" \
#   "Mix-128G/MiniMax-M3.1-Flash-abliterated-Mix-128G-00002-of-00003.gguf" \
#   "Mix-128G/MiniMax-M3.1-Flash-abliterated-Mix-128G-00003-of-00003.gguf" \
#   "imatrix.gguf"; do
#   url="https://huggingface.co/orcarouter/MiniMax-M3.1-Flash-abliterated-GGUF/resolve/main/$f"
#   dest="$MODELS/minimax-m31-flash/$(basename $f)"
#   log "  $(basename $f)"
#   curl -sL --continue-at - -o "$dest" "$url" &
# done
#
# # 2. SC117 Qwen3.8 Flash (IQ3_S 2 files + mmproj + mtp)
# mkdir -p "$MODELS/sc117-qwen38-flash"
# log "Downloading SC117 Qwen3.8 Flash..."
# for f in \
#   "IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-abliterated-IQ3_S-00001-of-00002.gguf" \
#   "IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-abliterated-IQ3_S-00002-of-00002.gguf" \
#   "mmproj-Qwen3.8-Flash-Next-BF16.gguf" \
#   "mtp-Qwen3.8-Flash-Next-Q4_0.gguf"; do
#   url="https://huggingface.co/SC117/Qwen3.8-Flash-Next-GSQ-RCO-abliterated-GGUF/resolve/main/$f"
#   dest="$MODELS/sc117-qwen38-flash/$(basename $f)"
#   log "  $(basename $f)"
#   curl -sL --continue-at - -o "$dest" "$url" &
# done
#
# # 3. DavidAU Turbo Heretic (Q6_K MTP)
# mkdir -p "$MODELS/davaus-turbo-heretic"
# log "Downloading DavidAU Turbo Heretic..."
# url="https://huggingface.co/DavidAU/Qwen3.8-27B-TURBO-Fable-Cold-Fusion-735-882-Heretic-Uncensored-NEO-CODER-MAX-MTP-GGUF/resolve/main/Qwen3.8-27B-TurboFCFusion-735-882-Here-Uncen-NEO-CODER-MAX-MTP-Q6_K.gguf"
# curl -sL --continue-at - -o "$MODELS/davaus-turbo-heretic/Qwen3.8-27B-TurboFCFusion-MTP-Q6_K.gguf" "$url" &
#
# # 4. ISTA DeepSeek GSQ-RCO (IQ1_M 5 files)
# mkdir -p "$MODELS/ista-deepseek-gsq"
# log "Downloading ISTA DeepSeek GSQ-RCO..."
# for f in \
#   "DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00001-of-00006.gguf" \
#   "DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00002-of-00006.gguf" \
#   "DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00003-of-00006.gguf" \
#   "DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00004-of-00006.gguf" \
#   "DeepSeek-V4.1-Flash-1017-GSQ-RCO-IQ1_M-00005-of-00006.gguf"; do
#   url="https://huggingface.co/ISTA-DASLab/DeepSeek-V4.1-Flash-1017-GSQ-RCO-GGUF/resolve/main/$f"
#   dest="$MODELS/ista-deepseek-gsq/$(basename $f)"
#   log "  $(basename $f)"
#   curl -sL --continue-at - -o "$dest" "$url" &
# done
#
# # 5. DavidAU Qwen3.8 Flash (IQ3_S 2 files + mmproj)
# mkdir -p "$MODELS/davaus-qwen38-flash"
# log "Downloading DavidAU Qwen3.8 Flash..."
# for f in \
#   "Qwen3.8-Flash-Next-GSQ-RCO-abliterated-IQ3_S-00001-of-00002.gguf" \
#   "Qwen3.8-Flash-Next-GSQ-RCO-abliterated-IQ3_S-00002-of-00002.gguf" \
#   "mmproj-Qwen3.8-Flash-Next-BF16.gguf"; do
#   url="https://huggingface.co/DavidAU/Qwen3.8-Flash-Next-Abliterated-Uncensored-Turbo-Brilliance-50x-Reasoning-Instruct-GSQ-RCO-GGUF/resolve/main/$f"
#   dest="$MODELS/davaus-qwen38-flash/$(basename $f)"
#   log "  $(basename $f)"
#   curl -sL --continue-at - -o "$dest" "$url" &
# done
#
# echo "Waiting for all downloads..."
# wait
# echo "All downloads complete."
#
# echo ""
# echo "=== Download verification ==="
# for d in minimax-m31-flash sc117-qwen38-flash davaus-turbo-heretic ista-deepseek-gsq davaus-qwen38-flash; do
#   size=$(du -sh "$MODELS/$d" 2>/dev/null | cut -f1)
#   files=$(ls "$MODELS/$d"/*.gguf 2>/dev/null | wc -l)
#   echo "  $d: $size, $files files"
# done
