#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import candidate_policy as policy  # noqa: E402
import gate_candidate_policy as gate  # noqa: E402
import wemm_remote_code_review as review  # noqa: E402


# Isolated admission examples, never entries in the live candidate catalog.
FIXTURE_CANDIDATES = {
    "fixture-actor": {"capability": "computer-use-grounding", "requires_remote_code": False},
    "fixture-embedding": {
        "capability": "multimodal-embeddings", "requires_remote_code": True,
        "abliterated": False, "prerequisites": ("wemm-remote-code-review",),
    },
}


class CandidatePolicyTests(unittest.TestCase):
    def test_retired_candidates_cannot_be_reactivated_by_positive_verdicts(self):
        for name in ("ui-mate-9b", "wemm-embedding-2b", "qwen3-asr-1.7b", "qwen3-coder-next"):
            with self.subTest(name=name):
                self.assertNotIn(name, policy.CANDIDATES)
                self.assertFalse(policy.control_allowed(name, True))
                self.assertFalse(policy.remote_code_execution_allowed(name, True))
                self.assertFalse(policy.tool_grant_allowed(name))
                self.assertTrue(policy.admission_blockers(name, {"wemm-remote-code-review": True}))

    def test_manifest_backs_every_downloaded_candidate(self):
        for name, candidate in policy.CANDIDATES.items():
            with self.subTest(name=name):
                artifact = policy.artifact_for(name)
                if candidate["artifact_key"] is None:
                    self.assertIsNone(artifact)
                else:
                    self.assertIsNotNone(artifact)
                    assert artifact is not None
                    self.assertEqual(candidate["artifact_key"], artifact["key"])
                    self.assertTrue(artifact["revision"])
                    self.assertTrue(artifact["files"])

    def test_privileges_fail_closed(self):
        actor = {"privilege": policy.PRIVILEGE_TOOL_USING, "presets": ["fixture-alias"]}
        with mock.patch.dict(policy.CANDIDATES, {"fixture-actor": actor}):
            self.assertTrue(policy.tool_grant_allowed("fixture-actor"))
            self.assertTrue(policy.tool_grant_allowed_for_preset("fixture-alias"))
        for name in ("gemma4-heretic", "ui-mate-9b", "wemm-embedding-2b",
                     "flux2-klein-4b", "qwen3-asr-1.7b", "qwen3-coder-next", "unknown"):
            with self.subTest(name=name):
                self.assertFalse(policy.tool_grant_allowed(name))

    def test_preset_privilege_covers_the_router_ini_and_fails_closed(self):
        for preset in ("ridge", "heretic", "obliterated", "obliterated-vision", "fable",
                       "qwen3-coder-next", "qwen3-embedding-8b", "qwen3-reranker-8b",
                       "qwen25-coder-7b-fim", "unknown-alias"):
            with self.subTest(preset=preset):
                self.assertIsNone(policy.privilege_for_preset(preset))
                self.assertFalse(policy.tool_grant_allowed_for_preset(preset))
        for preset in ("gemma4-heretic", "gemma4-heretic-vision", "qwen4-35b-a3b",
                       "qwen4-35b-a3b-huihui", "qwen4-35b-a3b-obliterated", "qwen4-35b-a3b-ista-gsq",
                       "qwen4-35b-a3b-dealignai", "qwen4-35b-a3b-rebel-think",
                       "qwen4-35b-a3b-openuncensored"):
            with self.subTest(preset=preset):
                self.assertEqual(policy.PRIVILEGE_LOW, policy.privilege_for_preset(preset))
                self.assertFalse(policy.tool_grant_allowed_for_preset(preset))

    def test_every_live_router_alias_has_an_explicit_privilege(self):
        names = policy.router_preset_names()
        self.assertNotIn("ridge", names)
        self.assertIn("qwen4-35b-a3b", names)
        self.assertIn("gemma4-heretic-vision", names)
        self.assertEqual([], policy.uncovered_router_presets())

    def test_actors_cannot_be_abliterated(self):
        self.assertFalse(policy.abliteration_allowed("qwen3-coder-next"))
        self.assertFalse(policy.abliteration_allowed("ui-mate-9b"))
        self.assertFalse(policy.abliteration_allowed("unknown"))
        self.assertTrue(policy.abliteration_allowed("gemma4-heretic"))

    @mock.patch.dict(policy.CANDIDATES, FIXTURE_CANDIDATES)
    def test_control_requires_positive_grounding(self):
        self.assertFalse(policy.control_allowed("fixture-actor", None))
        self.assertFalse(policy.control_allowed("fixture-actor", False))
        self.assertTrue(policy.control_allowed("fixture-actor", True))
        self.assertFalse(policy.control_allowed("gemma4-heretic", True))

    @mock.patch.dict(policy.CANDIDATES, FIXTURE_CANDIDATES)
    def test_remote_code_requires_positive_review(self):
        self.assertFalse(policy.remote_code_execution_allowed("fixture-embedding", None))
        self.assertFalse(policy.remote_code_execution_allowed("fixture-embedding", False))
        self.assertTrue(policy.remote_code_execution_allowed("fixture-embedding", True))
        self.assertTrue(policy.remote_code_execution_allowed("fixture-actor", None))
        self.assertFalse(policy.remote_code_execution_allowed("unknown", True))

    def test_vector_spaces_are_separate(self):
        self.assertEqual([], policy.index_conflicts())
        merged = dict(policy.MULTIMODAL_INDEX, database=policy.TEXT_INDEX["database"])
        self.assertTrue(policy.index_conflicts(multimodal_index=merged))

    def test_deduplication_requires_matching_earlier_artifact(self):
        self.assertEqual([], policy.already_satisfied_conflicts())
        entry = {"key": "speech", "repository": "fixture/asr", "revision": "a" * 40}
        with tempfile.TemporaryDirectory() as directory:
            earlier, later = Path(directory) / "one.json", Path(directory) / "four.json"
            later.write_text(json.dumps({"already_satisfied": [entry]}))
            earlier.write_text(json.dumps({"artifacts": [entry]}))
            self.assertEqual([], policy.already_satisfied_conflicts(later, earlier))
            for rows in ([], [dict(entry, revision="b" * 40)], [dict(entry, repository="other")]):
                earlier.write_text(json.dumps({"artifacts": rows}))
                self.assertTrue(policy.already_satisfied_conflicts(later, earlier))

    @mock.patch.dict(policy.CANDIDATES, FIXTURE_CANDIDATES)
    def test_missing_prerequisite_blocks_admission(self):
        blockers = policy.admission_blockers("fixture-embedding", {})
        self.assertTrue(any("no verdict" in item for item in blockers))
        self.assertTrue(any("not approved" in item for item in blockers))
        self.assertEqual([], policy.admission_blockers(
            "fixture-embedding", {"wemm-remote-code-review": True}))

    def test_inventory_size_check_uses_manifest_without_hashing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = root / "model.bin"
            model.write_bytes(b"abc")
            queue = root / "queue.json"
            queue.write_text(json.dumps({"artifacts": [{
                "key": "x", "repository": "r", "revision": "rev", "capability": "test",
                "files": [{"destination": str(model), "size": 3}],
            }]}))
            self.assertTrue(policy.installed_inventory(queue)["pass"])
            model.write_bytes(b"ab")
            self.assertFalse(policy.installed_inventory(queue)["pass"])


class RemoteCodeReviewTests(unittest.TestCase):
    def test_archived_pins_match_the_review_document(self):
        document = review.REVIEW_DOCUMENT.read_text(encoding="utf-8")
        self.assertIn(f"Reviewed revision: `{review.REVIEWED_REVISION}`", document)
        self.assertEqual(set(review.REVIEWED_FILES), {
            "modeling_wemm_embedding.py", "modeling_st_wemm.py", "patch_sglang_video.py"})
        for name, row in review.REVIEWED_FILES.items():
            refused = name == "patch_sglang_video.py"
            self.assertEqual(row["verdict"], review.NEVER_EXECUTE if refused else review.APPROVED)
            label = "**never execute**" if refused else "approved for import"
            self.assertIn(f"| `{name}` | `{row['sha256']}` | {label} |", document)

    def test_matching_fixture_and_missing_file(self):
        # The retired model directory is not a fixture and grants no live approval.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reviewed = {}
            for name, row in review.REVIEWED_FILES.items():
                file = root / name
                file.write_text(f"# inert fixture: {name}\n")
                reviewed[name] = dict(row, sha256=review.digest(file))
            with mock.patch.object(review, "REVIEWED_FILES", reviewed):
                report = review.scan(root)
                self.assertTrue(report["pass"], report["problems"])
                self.assertTrue(review.execution_permitted(report))
                self.assertEqual(["patch_sglang_video.py"], report["never_execute"])
                self.assertNotIn("patch_sglang_video.py", report["approved_for_import"])
                (root / "modeling_st_wemm.py").unlink()
                report = review.scan(root)
                self.assertFalse(report["pass"])
                self.assertFalse(review.execution_permitted(report))

    def test_changed_or_unreviewed_code_revokes_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "approved.py").write_text("safe = True\n")
            reviewed = {
                "approved.py": {
                    "sha256": review.digest(root / "approved.py"),
                    "verdict": review.APPROVED,
                    "imported_by": "test",
                    "finding": "test fixture",
                }
            }
            document = root / "review.md"
            document.write_text("reviewed\n")
            with mock.patch.object(review, "REVIEWED_FILES", reviewed), \
                 mock.patch.object(review, "REVIEW_DOCUMENT", document):
                self.assertTrue(review.scan(root)["pass"])
                (root / "surprise.py").write_text("print('unexpected')\n")
                report = review.scan(root)
                self.assertFalse(report["pass"])
                self.assertFalse(review.execution_permitted(report))
                self.assertEqual(["surprise.py"], report["unreviewed_executable_files"])


class CandidateRuntimeLockTests(unittest.TestCase):
    def test_lock_pins_required_candidate_packages_without_cuda_stack(self):
        lock = (HERE / "requirements.lock").read_text()
        self.assertIn("transformers==5.5.4", lock)
        self.assertIn("qwen-vl-utils==0.0.14", lock)
        self.assertIn("accelerate==1.14.0", lock)
        for forbidden in ("nvidia-", "cuda-bindings==", "cuda-toolkit==", "triton=="):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, lock)

    def test_setup_reuses_host_rocm_torch(self):
        script = (HERE / "setup_runtime.sh").read_text()
        self.assertIn("--system-site-packages", script)
        self.assertNotIn("pip install torch", script)
        self.assertIn("torch.version.hip", script)
        self.assertIn("uv venv --python 3.14 --system-site-packages", script)
        self.assertIn('need 3.14', script)


class CandidateGateTests(unittest.TestCase):
    def test_evaluate_aggregates_failures(self):
        inventory = {"pass": False, "problems": ["wrong size"], "artifacts": {}}
        with mock.patch.object(policy, "installed_inventory", return_value=inventory), \
             mock.patch.object(policy, "already_satisfied_conflicts", return_value=["asr drift"]), \
             mock.patch.object(policy, "index_conflicts", return_value=["index collision"]), \
             mock.patch.object(policy, "control_allowed", return_value=True), \
             mock.patch.object(review, "scan") as scan:
            report = gate.evaluate()
        scan.assert_not_called()
        self.assertFalse(report["pass"])
        self.assertEqual(
            ["wrong size", "asr drift", "index collision",
             "UI-Mate control was permitted without a grounding verdict"],
            report["problems"])
        self.assertFalse(report["model_inference_performed"])
        self.assertFalse(report["benchmarking_performed"])

    def test_atomic_writer_publishes_valid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            gate.write_atomic({"pass": True}, path)
            self.assertEqual({"pass": True}, json.loads(path.read_text()))
            self.assertEqual([], list(path.parent.glob("*.tmp.*")))


if __name__ == "__main__":
    unittest.main()
