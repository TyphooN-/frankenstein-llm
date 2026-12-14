"""The text-only Gemma 4 preset is retired; the vision preset serves the same weights.

Both presets loaded Gemma-4-12B-it-heretic-Q6_K.gguf under one candidate policy
entry. Measured on 2026-12-13 through the router, same request and one card:
the vision preset decoded 38.41-38.50 tok/s against 38.41-38.48 for the text
preset, while serving eight times the context and image input. The candidate id
``gemma4-heretic`` names the weights and stays; only the router alias goes.
"""
import configparser
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
RETIRED = "gemma4-heretic"
KEPT = "gemma4-heretic-vision"
WEIGHTS = "models/gemma4-heretic/Gemma-4-12B-it-heretic-Q6_K.gguf"


def _ini():
    ini = configparser.ConfigParser(interpolation=None)
    with (ROOT / "llama-models.ini").open(encoding="utf-8") as src:
        ini.read_file(src)
    return ini


def _load(relative: str):
    path = ROOT / relative
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(path.stem, path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(path.parent))


def test_retired_text_preset_has_no_route_or_launcher():
    assert RETIRED not in _ini()
    assert RETIRED not in json.loads((ROOT / "config/model-catalog.json").read_text())
    launcher = ROOT / f"scripts/serve-{RETIRED}.sh"
    assert not launcher.exists() and not launcher.is_symlink(), launcher
    placement = json.loads((ROOT / "config/gpu-placement.json").read_text())
    for table in ("measured_required_bytes", "operator_splits"):
        assert RETIRED not in (placement.get(table) or {}), table


def test_the_vision_preset_serves_the_same_weights():
    ini = _ini()
    assert ini[KEPT]["model"].endswith(WEIGHTS)
    assert ini[KEPT].get("mmproj")
    assert (ROOT / f"scripts/serve-{KEPT}.sh").is_file()
    assert KEPT in json.loads((ROOT / "config/model-catalog.json").read_text())


def test_no_gate_or_policy_routes_to_the_retired_preset():
    policy = _load("verification/candidate-qualification/candidate_policy.py")
    assert policy.CANDIDATES["gemma4-heretic"]["presets"] == (KEPT,)
    gate = _load("verification/router-functional/gate_router_models.py")
    assert RETIRED not in gate.CHAT_MODELS + gate.VISION_MODELS
    assert KEPT in gate.VISION_MODELS


def test_the_model_switch_lists_name_each_alias_once():
    # The retirement renamed the text preset's /model line to the vision alias,
    # which left the vision alias listed twice in both guides.
    for guide in ("docs/USER-GUIDE.md", "docs/HERMES-DESKTOP-LOCAL-MODELS.md"):
        text = (ROOT / guide).read_text(encoding="utf-8")
        lists = [[line.split()[1] for line in block.splitlines() if line.startswith("/model ")]
                 for block in re.findall(r"```text\n(.*?)```", text, re.S)]
        lists = [names for names in lists if names]
        assert lists, f"{guide} has no /model list"
        for names in lists:
            assert len(names) == len(set(names)), (guide, names)
            assert names.count(KEPT) == 1, (guide, names)
