#!/usr/bin/env python3
import json
from model_catalog import labelled, local_registry
import pathlib
import sys
import urllib.request

BASE = "http://127.0.0.1:8080"
OUT = pathlib.Path(__file__).resolve().parents[1] / "proofs/verification/manual/evidence"
models = sys.argv[1:]
if not models:
    raise SystemExit("usage: verify-router-models.py CHAT_ALIAS [CHAT_ALIAS ...]")
registry, catalog = local_registry()
# Validate the entire batch before making requests or creating evidence.
for alias in models:
    if alias not in registry or alias not in catalog or alias.endswith("-fim"):
        raise SystemExit(f"not a configured chat alias: {alias}")
OUT.mkdir(parents=True, exist_ok=True)

for model in models:
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Reply with exactly the single word pong."}],
        "max_tokens": 16,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(
        BASE + "/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=360) as r:
        response = json.load(r)
    (OUT / f"direct-{model}.json").write_text(json.dumps(response, indent=2) + "\n")
    content = response["choices"][0]["message"].get("content", "").strip()
    if content != "pong":
        raise SystemExit(f"{model}: unexpected content {content!r}")
    print(f"{labelled(model, registry, catalog)}: "
          f"direct API OK ({content})", flush=True)
with urllib.request.urlopen(BASE + "/models", timeout=30) as r:
    state = json.load(r)
(OUT / "router-state-after-direct.json").write_text(json.dumps(state, indent=2) + "\n")
print("direct API suite complete")
