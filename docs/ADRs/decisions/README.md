# Pirate Face acquisition decisions

[ADR 0012](../../decisions/0012-pirate-face-acquisition.md) selects the local
`/home/typhoon/git/pirateface_cli` checkout for eligible downloads previously
blocked by KYC or similar identity checks. The results below are a dated
availability check, not a permanent exclusion list.

## Initial screening — 2026-12-13

Checked 23 repository IDs from the [inventory](../../reference/candidate-research-inventory.json),
access history and related model references with CLI source `7e30c27a0f77624a20c6b56c8c04b68f1e66cc66`.
The index returned 8 listings; 4 reported seeders. No screened ID appeared
in an active transfer manifest. Downloaded 5 torrent metadata files for
comparison with publisher records, not model weights. Seeder counts are
reports from the index, not proof of a working peer connection.

| Repository | Reported seeders | Decision at review |
| --- | ---: | --- |
| `orcarouter/DeepSeek-V4.1-Flash-1017-abliterated-GGUF` | 1 | Hold. Pack `43fac7992b3d` is not the selected `349470a09c1f`. Seven Mix-256G shards match, but the required BF16 vision projector is missing. |
| `dealignai/DeepSeek-V4.1-Flash-1017-UNCENSORED-FP8` | 5 | All 48 weight entries match the publisher metadata. This is the FP8 reference, not the Q8_0 selection. |
| `Adolphsson/DeepSeek-V4.1-Flash-1017-UNCENSORED-Q8_0-GGUF` | 0 | Eight matching weight entries, no reported source. Recheck availability and terms before transfer. |
| `huihui-ai/Huihui-MiMo-V2.5-abliterated-GGUF` | 1 | Only shard 21 of 21 and the projector are present. The other 20 shards are missing. |
| `orcarouter/OrcaSAQ-2-Cyber-27B-Uncensored-GGUF` | 6 | Qwen3.8-derived; [retired by lineage](../../decisions/0011-retire-qwen3.md). |
| `Blackfrost-AI/Dark-Frost-35B-GGUF` | 0 | No reported source. Reconcile the card's access conditions with the now-public listing. |
| `AtomicChat/Ornith-1.5-122B-Uncensored-GGUF` | 0 | Anonymous publisher lookup returned 401. No independent file verification. |
| `BennyDaBall/Z-Image-Engineer-V6-GGUF` | 0 | Anonymous publisher lookup returned 401. No independent file verification. |

The other 15 IDs had no listing, including OrcaRouter's Qwen4-35B-A3B
and MiniMax-M3.1-Flash abliterated GGUFs. Recheck the exact ID and revision
when a transfer is approved. Do not replace a missing model with a similarly
named one. The [packing review](../../reference/MODEL-TORRENT-SIDECARS.md#follow-up-pirate-face-packing)
is independent of these acquisition decisions.
