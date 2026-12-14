"""The retired completion endpoint must not return through a regeneration or a reload."""
import configparser
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RETIRED = "qwen25-coder-7b-fim"


def test_retired_completion_has_no_route_or_launcher():
    ini = configparser.ConfigParser(interpolation=None)
    with (ROOT / "llama-models.ini").open() as src:
        ini.read_file(src)
    assert RETIRED not in ini
    assert RETIRED not in json.loads((ROOT / "config/model-catalog.json").read_text())
    for rel in ("services/sidecar-fim.env", f"scripts/serve-{RETIRED}.sh",
                "config/chat-templates/qwen2.5-tools.jinja",
                "verification/local-coverage-foundation/validators/gate_fim.py"):
        path = ROOT / rel
        assert not path.exists() and not path.is_symlink(), path


def test_retired_completion_cannot_be_downloaded_or_scheduled():
    base = ROOT / "verification/local-coverage-foundation"
    supervisor = ROOT / "verification/qualification-supervisor"
    sources = [base / "download-queue.json", base / "research/build_download_queue.py",
               supervisor / "qualification_cache.py", *base.glob("download-queue-*.json")]
    for path in sources:
        assert "qwen2.5-coder-7b-q8" not in path.read_text().lower(), path
    assert "gate_fim.py" not in (supervisor / "run_qualification.py").read_text()
    assert "gate-fim.json" not in (base / "build_capability_ledger.py").read_text()
    assert "gate-fim.json" not in (ROOT / "scripts/qualification_detail.py").read_text()
