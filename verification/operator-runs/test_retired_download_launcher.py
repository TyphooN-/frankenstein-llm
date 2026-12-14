"""Source-contract coverage only; never execute the retired download script.

This checks a deliberately restricted literal Bash form. It does not qualify
actual-child Bash behavior, network transfers, native models or host admission.
"""
import hashlib
import os

import pytest
from pathlib import Path

MARKER = "# Historical body: inert, incomplete and unverified reference only.\n"
EXPECTED_SHA256 = '5021fca469f44a9f710064d18c4d6525db72500509de6ff7857189a04882e128'
EXPECTED_PRINT = "printf '%s\\n' 'Download refused: this historical bulk helper is retired.' 'No download, resume, verification, or acquisition admission is provided.' 'Use the canonical request queue and the separately admitted transfer workflow.' >&2"


def assert_literal_retirement(text):
    active = [line.strip() for line in text.splitlines()
              if line.strip() and not line.lstrip().startswith("#")]
    assert active == ["set -euo pipefail", EXPECTED_PRINT, "exit 75"], (
        "retired helper must contain only literal refusal commands")
    assert text.startswith("#!/usr/bin/env bash\n")
    prefix, marker, history = text.partition(MARKER)
    assert marker and history, "complete inert history is required"
    lines = history.splitlines(keepends=True)
    assert all(line.startswith("# ") or line == "#\n" for line in lines)
    recovered = "".join("\n" if line == "#\n" else line[2:]
                        for line in lines).encode()
    assert hashlib.sha256(recovered).hexdigest() == EXPECTED_SHA256, (
        "historical source identities and selections must remain byte-exact")


def test_legacy_bulk_helper_is_literal_refusal_with_exact_inert_history():
    default = Path(__file__).resolve().parents[2] / "scripts/download-pending-models.sh"
    source = Path(os.environ.get("HERMES_RETIRED_BULK_SOURCE", default))
    raw = source.read_bytes()
    expected = os.environ.get("HERMES_RETIRED_BULK_SOURCE_SHA256")
    if expected is not None:
        assert hashlib.sha256(raw).hexdigest() == expected
    assert_literal_retirement(raw.decode("utf-8"))


def candidate_text():
    default = Path(__file__).resolve().parents[2] / "scripts/download-pending-models.sh"
    source = Path(os.environ.get("HERMES_RETIRED_BULK_SOURCE", default))
    raw = source.read_bytes()
    expected = os.environ.get("HERMES_RETIRED_BULK_SOURCE_SHA256")
    if expected is not None:
        assert hashlib.sha256(raw).hexdigest() == expected
    return raw.decode("utf-8")


def test_retirement_source_has_no_trailing_whitespace():
    assert all(line == line.rstrip() for line in candidate_text().splitlines())


@pytest.mark.parametrize("mutation", [
    "missing-exit", "success-exit", "active-after-exit", "active-transfer",
    "completion-claim", "history-drift", "uncommented-history", "history-omitted",
])
def test_literal_retirement_oracle_rejects_unsafe_or_lossy_variants(mutation):
    healthy = candidate_text()
    assert_literal_retirement(healthy)
    if mutation == "missing-exit":
        changed = healthy.replace("exit 75\n", "", 1)
    elif mutation == "success-exit":
        changed = healthy.replace("exit 75\n", "exit 0\n", 1)
    elif mutation == "active-after-exit":
        changed = healthy + "true\n"
    elif mutation == "active-transfer":
        changed = healthy.replace("exit 75\n", "curl https://example.invalid/\nexit 75\n", 1)
    elif mutation == "completion-claim":
        changed = healthy.replace("Download refused:", "All downloads complete:", 1)
    elif mutation == "history-drift":
        changed = healthy.replace("MiniMax-M3.1", "different-historical-identity", 1)
    elif mutation == "uncommented-history":
        changed = healthy.replace("# mkdir -p", "mkdir -p", 1)
    else:
        changed = healthy.partition(MARKER)[0] + MARKER
    assert changed != healthy, "mutation did not reach its declared boundary"
    with pytest.raises(AssertionError):
        assert_literal_retirement(changed)
