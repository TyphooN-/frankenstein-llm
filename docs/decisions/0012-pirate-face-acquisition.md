# ADR 0012: Use Pirate Face for previously identity-gated model downloads

- Status: Accepted
- Date: 2026-12-13
- Decider: TyphooN (operator direction)

## Decision

Use the local [Pirate Face CLI](https://github.com/pirateface/pirateface_cli)
checkout at `/home/typhoon/git/pirateface_cli` to download eligible models
previously blocked by KYC, identification, affiliation or contact forms. Check
these candidates again even if the original host now lists them as public.
Keep the normal source for other downloads.

This changes the transfer method, not the model selection. A listing is not
permission to use or redistribute weights. Check the base and derivative terms,
including any required approvals. Do not submit personal information, accept
terms for the operator or supply credentials to another service. An anonymous
HTTP 401 alone does not establish a KYC requirement.

## Before downloading

1. Check the [candidate inventory](../reference/candidate-research-inventory.json)
   and transfer queue. Preserve operator holds, [retirements](0011-retire-qwen3.md),
   storage limits and the host's memory budget. A reference checkpoint is not
   a substitute for the chosen quantization.
2. Use the CLI's `pirateface.client.api.lookup(repo_id)` to check availability.
   Verify the repository, pinned revision and torrent identity. Compare every
   required path, size and SHA-256 against the publisher's pinned manifest,
   including all shards and any vision projector. Hold incomplete, unseeded,
   mismatched or unverified packs. Never silently change revisions.
3. Use a private environment, not the router's or another shared interpreter:
   the package installs a `pirateface.pth` hook. In the clone, use a clean
   environment with private `HOME`, `TMPDIR`, `PF_CACHE`, `HF_HOME` and an
   external `UV_PROJECT_ENVIRONMENT`. Set `PF_NO_RESCUE=1` and
   `HF_HUB_DISABLE_IMPLICIT_TOKEN=1`. Install from the checked lockfile with
   `uv sync --frozen --no-dev --no-editable --python 3.13`.

## Transfer and verification

For an approved set, use a new private staging directory outside the watched
model store. Repeat `--file` for each approved path in the same invocation:

```sh
"$UV_PROJECT_ENVIRONMENT/bin/pf" download "$repo" --revision "$revision" \
  --file "$path" --local-dir "$stage" --no-upload --no-dht
```

In CLI 0.3.0, `--no-upload` caps libtorrent at one byte per second; it does
**not** guarantee zero upload. Peers and trackers can see the client address.
Do not use peer transfer when uploads are prohibited. Do not start a seeder,
submit a pack or enable a background worker. Record the actual source if
known: CLI success alone cannot distinguish a swarm from a cache or Hub fallback.

Re-read each staged file and verify its length and SHA-256 independently.
On any mismatch stop before promotion. Use the existing exclusive model-store
writer and qualification checks before installation or serving. Record failed
lookups and missing files so the next review can retry without guessing.

See the [initial screening results](../ADRs/decisions/README.md) and the
[separate sidecar review](../reference/MODEL-TORRENT-SIDECARS.md#follow-up-pirate-face-packing).
