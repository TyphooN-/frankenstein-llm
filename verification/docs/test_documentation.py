"""Offline documentation link and inventory checks; no services or host probes."""
import configparser
import hashlib
from pathlib import Path
import json
import re
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import model_catalog

QUEUED_ADDITIONS = [
    "speach1sdef178/MiniMax-H3-Semantic-Bridge",
    "inclusionAI/LLaDA-Image",
    "Lightricks/LTX-2.5",
    "MohamedAhmedAE/llava-medical-3B-clip-vit-stage2",
    "IFM/K2-Horizon-MoVA-36B-A4B-GGUF",
    "inclusionAI/Ling-3.0-flash-Fin",
    "IFM/K2-Horizon-375B-A23B",
    "mradermacher/Omega_Sapphira_Joyous-L3.3-70B-v1.1-i1-GGUF",
    "Reallexi-llc/lexipix-models",
]


RESEARCH_SOURCE_HOSTS = {"huggingface": "huggingface.co", "github": "github.com"}


def _research_source_path(row):
    if row.get("source_kind") == "collection":
        return f"collections/{row['collection']}"
    return row["repository"]


def _research_identity(row):
    host = RESEARCH_SOURCE_HOSTS[row.get("source_host", "huggingface")]
    return host, _research_source_path(row).casefold()


def _research_url(row):
    return f"https://{_research_identity(row)[0]}/{_research_source_path(row)}"


def prose(text):
    return re.sub(r"^```.*?^```[^\n]*", "", text, flags=re.M | re.S)


def anchors(path):
    headings = re.findall(r"^#{1,6}\s+(.+)", prose(path.read_text()), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings}


def test_reference_links_and_anchors():
    documents = [ROOT / "README.md", ROOT / "docs/README.md",
                 ROOT / "docs/USER-GUIDE.md", ROOT / "docs/decisions/README.md",
                 *sorted((ROOT / "docs/reference").glob("*.md"))]
    errors = []
    for document in documents:
        for link in re.findall(r"\]\(([^)]+)\)", prose(document.read_text())):
            if "://" in link or link.startswith("mailto:"):
                continue
            file, _, anchor = link.partition("#")
            target = (document.parent / file).resolve() if file else document
            if not target.exists():
                errors.append((document.name, link, "missing file"))
            elif anchor and target.suffix == ".md" and anchor not in anchors(target):
                errors.append((document.name, link, "missing anchor"))
    assert not errors, errors


def test_model_choice_documents_name_the_weight_file_each_alias_loads():
    """An alias is not a filename, and a doc that prints only the alias hides
    which artifact a reader is about to load. `heretic` is the case that made
    this a check: the release name and the file on disk do not match."""
    registry = model_catalog.presets(ROOT / "llama-models.ini")
    documents = [ROOT / "docs/USER-GUIDE.md",
                 ROOT / "docs/HERMES-DESKTOP-LOCAL-MODELS.md"]
    errors = []
    for document in documents:
        text = document.read_text()
        # Only the "which model do I pick" entries, which introduce an alias at
        # the start of a table row or list item, must carry the filename.
        for line in text.splitlines():
            match = re.match(r"^(?:\| |- )`([a-z0-9][\w.-]*)`", line)
            if match is None or match.group(1) not in registry:
                continue
            for artifact in model_catalog.artifacts(registry[match.group(1)]):
                if artifact not in line:
                    errors.append((document.name, match.group(1), artifact))
    assert errors == [], errors


def _configuration_alias_rows():
    """The `### Aliases` table in CONFIGURATION.md, keyed by preset name."""
    text = (ROOT / "docs/reference/CONFIGURATION.md").read_text()
    section = text.partition("### Aliases")[2].partition("\n### ")[0]
    rows = {}
    for line in section.splitlines():
        match = re.match(r"^\| `([a-z0-9][\w.-]*)` \| (.*?) \| (.*?) \| (.*?) \|$", line)
        if match:
            rows[match.group(1)] = {"model": match.group(2), "overrides": match.group(3),
                                    "privilege": match.group(4)}
    return rows


def test_active_model_guide_coverage_and_companions():
    """Don't let a missing row hide stale picker commands or missing draft weights."""
    presets = model_catalog.presets(ROOT / "llama-models.ini")
    for doc in ("USER-GUIDE.md", "HERMES-DESKTOP-LOCAL-MODELS.md"):
        text = (ROOT / "docs" / doc).read_text()
        entries = set(re.findall(r"^(?:\| |- )`([a-z0-9][\w.-]*)`", text, re.M))
        assert set(presets) <= entries, (doc, set(presets) - entries)
        picks = set(re.findall(r"^/model ([\w.-]+)\s*$", text, re.M))
        assert picks == {name for name in presets if not name.endswith("-fim")}, doc

    rows = _configuration_alias_rows()
    for alias, preset in presets.items():
        row = rows[alias]
        assert row["privilege"] == ("read-only" if alias.endswith("-fim") else "low"), alias
        for key in ("mmproj", "mmproj-device", "model-draft", "spec-type"):
            expected = preset.get(key)
            if expected and key in ("mmproj", "model-draft"):
                expected = Path(expected).name
            values = re.findall(rf"`{key}=([^`]+)`", row["overrides"])
            assert values == ([expected] if expected else []), (alias, key)


def test_configured_model_pins_include_shards_and_companions():
    policy = json.loads((ROOT / "config/qualification-integrity.json").read_text())
    presets = model_catalog.presets(ROOT / "llama-models.ini")
    paths = set()
    for alias, preset in presets.items():
        if not alias.startswith(("gemma4-", "qwen4-", "deepseek-")):
            continue
        for key in ("model", "mmproj", "model-draft"):
            if key not in preset:
                continue
            path = preset[key].split("/frankenstein-llm/")[-1]
            assert path.startswith("models/") and ".." not in Path(path).parts
            split = re.fullmatch(r"(.+)-00001-of-(\d{5})\.gguf", path)
            if split:
                count = int(split[2])
                assert 1 <= count <= 128
                paths.update(f"{split[1]}-{i:05d}-of-{count:05d}.gguf" for i in range(1, count + 1))
            else:
                paths.add(path)
    pins = policy["pins"]
    assert paths == {p for p in pins if p.startswith(
        ("models/candidates/qwen4-", "models/gemma4-", "models/candidates/ista-deepseek-"))}
    vision = presets["gemma4-heretic-vision"]
    assert vision["ctx-size"] == "262144" and vision["ubatch-size"] == "512"
    assert vision["tensor-split"] == "1,1,1" and vision["mmproj-device"] == "ROCm0"
    assert vision["cache-type-k"] == vision["cache-type-v"] == "q8_0"
    assert vision["fit"] == "off"
    converted = "qwen4-35b-a3b-openuncensored"
    assert pins["models/candidates/" + converted + "/Qwen4-35B-A3B-OpenUncensored-Q8_0.gguf"] == [
        59979715392, "f10dc53bf70b1129c7dba3362c74da26f0f2aade79c23802a13c59dc5215ed5a"]
    assert len(paths) == 30
    for alias in ("qwen4-35b-a3b-dealignai", "qwen4-35b-a3b-rebel-think", converted):
        p = presets[alias]
        assert p["ctx-size"] == "524288" and p["tensor-split"] == "11,22,9"
        assert p["cache-type-k"] == p["cache-type-v"] == "q8_0"
        assert p["fit"] == "off" and p["spec-type"] == "draft-dflash"
        assert p["model-draft"] == presets["qwen4-35b-a3b"]["model-draft"]
        if alias == converted:
            assert p["mmproj"] == presets["qwen4-35b-a3b"]["mmproj"]
        else:
            assert Path(p["mmproj"]).parent == Path(p["model"]).parent
        assert Path(p["model"]).parent.name == alias
        wrapper = ROOT / "scripts" / f"serve-{alias}.sh"
        assert wrapper.stat().st_mode & 0o111
        assert f'serve-model.py" {alias} "$@"' in wrapper.read_text()
    assert paths.isdisjoint(policy["excluded"])
    for name in paths:
        size, digest = pins[name]
        assert type(size) is int and size > 0
        assert re.fullmatch(r"[a-f0-9]{64}", digest)


def test_guide_commands_have_current_wrappers_and_sidecars():
    for name in ("USER-GUIDE.md", "HERMES-DESKTOP-LOCAL-MODELS.md", "MODEL-RUNS.md",
                 "reference/CONFIGURATION.md", "reference/OPERATIONS.md"):
        text = (ROOT / "docs" / name).read_text()
        for script in re.findall(r"scripts/((?:serve|download|redownload)-[\w.-]+\.sh)\b", text):
            assert (ROOT / "scripts" / script).is_file(), (name, script)
        for instance in re.findall(r"llama-sidecar@([\w-]+)\.service", text):
            assert (ROOT / "services" / f"sidecar-{instance}.env").is_file(), (name, instance)


def test_configuration_alias_table_matches_the_router_presets():
    """The preset table is a copy of `llama-models.ini`, so it can silently rot.

    It did: `gemma4-heretic` was retuned from `1,0,1` to `1,0,0` on a measured
    residency, and `qwen3-coder-next` moved into a per-model subdirectory, while
    this table went on printing the old values. Both are the kind of drift a
    reader acts on -- one names weights that are not there, the other describes a
    placement the router does not use -- and neither is caught by a link check.
    """
    registry = model_catalog.presets(ROOT / "llama-models.ini")
    # presets() merges the shared [*] block into every alias and drops the "*"
    # key, which is right for serving and wrong for this comparison: it would
    # report the inherited 131072 context as an override the table failed to
    # print. Read the raw sections too, so "the alias sets this" and "the alias
    # inherits this" stay distinguishable.
    raw = configparser.ConfigParser(interpolation=None)
    with (ROOT / "llama-models.ini").open() as handle:
        raw.read_file(handle)
    rows = _configuration_alias_rows()
    assert set(rows) == {name for name in registry if name != "*"}, {
        "undocumented": sorted({n for n in registry if n != "*"} - set(rows)),
        "not a preset": sorted(set(rows) - set(registry)),
    }
    errors = []
    for name, preset in registry.items():
        if name == "*":
            continue
        row = rows[name]
        # A row may say "same GGUF" where a pair shares one weight file; that is
        # the case this repository has two of, and it is not a missing filename.
        if "same GGUF" not in row["model"]:
            expected = preset["model"].replace("/home/typhoon/git/frankenstein-llm/", "")
            documented = row["model"].strip("`")
            head = documented.split("\u2026")[0]
            if not expected.startswith(head) or (
                    "\u2026" not in documented and documented != expected):
                errors.append((name, "model", expected, documented))
        for key, pattern in (("tensor-split", r"tensor-split=([0-9,]+)"),
                             ("ctx-size", r"ctx(?:-size)?=(\d+)")):
            match = re.search(pattern, row["overrides"])
            documented = match.group(1) if match else None
            override = dict(raw[name]).get(key)
            if override is not None:
                # The alias sets it: the table must print that value.
                if documented != override:
                    errors.append((name, key, override, documented))
            elif documented is not None and documented != preset.get(key):
                # The alias inherits it: the table may omit it, but must not
                # print a value that contradicts what the router would use.
                errors.append((name, key, preset.get(key), documented))
    assert errors == [], errors


def test_blackfrost_glm53_request_is_queued_once_without_admission():
    """Source screening advances research, not acquisition or qualification."""
    from urllib.parse import urlsplit

    url = "https://huggingface.co/Blackfrost-Research/GLM-5.3-F.U-AnthraClaud-Edition-BF16"
    repository = "Blackfrost-Research/GLM-5.3-F.U-AnthraClaud-Edition-BF16"
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queue = inventory["additional_research_queue"]
    sections = {"additional_research_queue": queue["entries"],
                "repositories": inventory["repositories"],
                "submitted_intake": inventory["submitted_intake"]["entries"]}

    def identity(row):
        # Historical assessments store only repository IDs; intake rows also
        # store URLs. Preserve the source-host distinction for both schemas.
        host = (urlsplit(row["url"]).hostname if "url" in row else
                {"huggingface": "huggingface.co", "github": "github.com"}[
                    row.get("source_host", "huggingface")])
        return host, row["repository"].casefold()

    requested = "huggingface.co", repository.casefold()
    matches = [(name, row) for name, rows in sections.items() for row in rows
               if identity(row) == requested]
    assert [name for name, _ in matches] == ["additional_research_queue"], matches
    row = matches[0][1]
    assert row["url"] == url and row["repository"] == repository
    assert (row["state"], row["investigated"], row["qualified"]) == ("investigated", True, False)
    assert row["revision"] == "45e8d608436c71026aa1fe6f6f631c76a57ec0b0"
    assert row["download_admission"] == "blocked"
    assert "download_request" not in row
    assert row["license_review"]["accepted"] is False
    assert row["research_question"] and row["research_scope"]
    identities = [identity(entry) for entry in queue["entries"]]
    assert len(identities) == len(set(identities)) == queue["unique_repository_count"]
    for path in (ROOT / "verification/local-coverage-foundation").glob("download-queue*.json"):
        artifacts = json.loads(path.read_text())["artifacts"]
        assert not any(item["repository"].casefold() == requested[1] for item in artifacts), path


@pytest.mark.parametrize("repository,revision,shards,byte_count", [
    ("nex-agi/Nex-N2.5-Max", "e45b5be454592dcd1ffa82640904747a6b11b7fa", 644, 1654563299928),
    ("Blackfrost-Research/GLM-5.3-F.U-AnthraClaud-Edition-BF16", "45e8d608436c71026aa1fe6f6f631c76a57ec0b0", 158, 1486761478296),
])
def test_oversized_source_screen_keeps_complete_checkpoint_out_of_downloads(repository, revision, shards, byte_count):
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    row = next(item for item in inventory["additional_research_queue"]["entries"]
               if item["repository"] == repository)
    assert row.get("revision") == revision
    assessment = row["source_assessment"]
    checkpoint = assessment["checkpoint_groups"]["model"]
    assert checkpoint == {"shard_count": shards, "bytes": byte_count, "complete": True}
    assert byte_count > assessment["physical_ram_plus_vram_bytes"]
    assert assessment["scope"] == "source-only acquisition screening"
    assert assessment["hardware_classification"] == "exceeds-physical-host-upper-bound"
    assert assessment["weight_downloads_performed"] is False
    assert assessment["local_qualification"] == "not-run"
    assert row["resource_class"] == "exceeds-host" and row["download_admission"] == "blocked"
    assert row["qualified"] is False
    for path in (ROOT / "verification/local-coverage-foundation").glob("download-queue*.json"):
        assert not any(_research_identity(item) == _research_identity(row)
                       for item in json.loads(path.read_text())["artifacts"]), path


def test_candidate_research_closeout_covers_queued_repositories():
    closeout = (ROOT / "docs/reference/CANDIDATE-RESEARCH-CLOSEOUT.md").read_text()
    missing = [repo for repo in QUEUED_ADDITIONS if repo not in closeout]
    assert not missing, missing
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queued = {row["repository"] for row in inventory["repositories"] if row["scope"] == "queued"}
    assert queued == set(QUEUED_ADDITIONS)


def test_submitted_intake_lists_each_url_exactly_once():
    """A submitted URL is a queue entry, not a verdict.

    The 2026-09-08 second batch resubmitted three identifiers that already had
    a recorded verdict, which is the case this check exists for: an intake that
    silently restates an existing finding as a new one inflates the queue and
    hides that the question was already answered. Each identifier appears once,
    carries an explicit investigated/qualified pair, and nothing in the intake
    may claim qualification -- that is what the gates decide, not this file.
    """
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    intake = inventory["submitted_intake"]
    entries = intake["entries"]
    urls = [entry["url"] for entry in entries]
    repositories = [entry["repository"] for entry in entries]
    assert len(urls) == len(set(urls)) == len(repositories) == len(set(repositories))
    assert intake["submitted_url_count"] == len(urls)
    assert intake["unique_repository_count"] == len(set(repositories))
    assert intake["newly_queued_count"] == sum(
        1 for entry in entries if entry["state"] == "queued")
    assert intake["already_investigated_count"] == sum(
        1 for entry in entries if entry["investigated"])
    assert intake["qualified_count"] == 0
    closeout = (ROOT / "docs/reference/CANDIDATE-RESEARCH-CLOSEOUT.md").read_text()
    problems = []
    for entry in entries:
        # The URL must be the repository it claims to be, not a lookalike.
        if entry["url"] != f"https://huggingface.co/{entry['repository']}":
            problems.append((entry["repository"], "url does not match repository"))
        if entry["qualified"]:
            problems.append((entry["repository"], "intake may not claim qualification"))
        if entry["investigated"] != (entry["state"] == "investigated"):
            problems.append((entry["repository"], "state contradicts investigated"))
        # Queued means no research was done, so it must not cite one.
        if entry["investigated"] and not entry["prior_record"]:
            problems.append((entry["repository"], "investigated without a record"))
        if not entry["investigated"] and entry["prior_record"]:
            problems.append((entry["repository"], "queued but cites a record"))
        if entry["prior_record"] and not (ROOT / entry["prior_record"]).exists():
            problems.append((entry["repository"], "prior record file is missing"))
        if closeout.count(entry["repository"]) < 1:
            problems.append((entry["repository"], "absent from the closeout"))
    assert problems == [], problems


def test_research_queue_resolves_each_submission_to_one_record():
    """A resubmitted identifier resolves to its existing record, never a second row.

    The queue's declared ``unique_repository_count`` had already drifted from its
    rows (15 declared against 16) when the 2026-09-12 batch arrived, and that
    batch resubmitted three identifiers that were already recorded. Both are the
    silent inflation the intake check above guards against, one level up: each
    identifier is recorded in exactly one place in the inventory, every intake
    batch URL resolves to exactly one record read at the revision the batch
    pinned, and nothing in the queue claims qualification.
    """
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queue = inventory["additional_research_queue"]
    sections = {
        "additional_research_queue": {_research_identity(row): row for row in queue["entries"]},
        "repositories": {_research_identity(row): row for row in inventory["repositories"]},
    }
    collections = queue.get("collection_entries", [])
    identifiers = [_research_identity(row) for rows in (
        queue["entries"], collections, inventory["repositories"], inventory["submitted_intake"]["entries"])
        for row in rows]
    assert len(identifiers) == len(set(identifiers)), "an identifier is recorded twice"
    assert queue["unique_repository_count"] == len(queue["entries"]) == len(
        sections["additional_research_queue"])
    assert queue.get("unique_collection_count", 0) == len(collections)
    for row in collections:
        assert row["source_host"] == "huggingface" and row["source_kind"] == "collection"
        assert "repository" not in row and len(row["collection"].split("/")) == 2
        assert row["download_admission"] == "blocked"
        assert row["download_request"]["admitted"] is False
        assert row["download_request"]["downloaded"] is False
    closeout = (ROOT / "docs/reference/CANDIDATE-RESEARCH-CLOSEOUT.md").read_text()
    problems = []
    for row in [*queue["entries"], *collections]:
        if row["url"] != _research_url(row):
            problems.append((_research_source_path(row), "url does not match source"))
        if row["qualified"]:
            problems.append((_research_source_path(row), "the queue may not claim qualification"))
    for batch in queue["intake_batches"]:
        rows = batch["entries"]
        dispositions = [row["disposition"] for row in rows]
        assert set(dispositions) <= {"new", "already-queued", "already-assessed"}, dispositions
        assert len({row["url"] for row in rows}) == len(rows) == batch["submitted_url_count"]
        assert len({_research_identity(row) for row in rows}) == batch["unique_repository_count"]
        assert batch["newly_queued_count"] == dispositions.count("new")
        assert batch["already_queued_count"] == dispositions.count("already-queued")
        assert batch["already_assessed_count"] == dispositions.count("already-assessed")
        assert batch["qualified_count"] == 0
        for row in rows:
            section = ("repositories" if row["disposition"] == "already-assessed"
                       else "additional_research_queue")
            record = sections[section].get(_research_identity(row))
            if row["record"] != section or record is None:
                problems.append((row["repository"], "does not resolve to its record"))
            elif record.get("revision") != row["pinned_revision"]:
                problems.append((row["repository"], "record is not at the pinned revision"))
            elif section == "additional_research_queue" and not (
                    record["investigated"] and record["state"] == "investigated"):
                problems.append((row["repository"], "researched in the batch but not investigated"))
            if row["url"] != _research_url(row):
                problems.append((row["repository"], "url does not match repository"))
            if row["repository"] not in closeout:
                problems.append((row["repository"], "absent from the closeout"))
    assert problems == [], problems


@pytest.mark.parametrize("identifier,source_kind,investigated", [
    ("Blackfrost-AI/KOLIBRI-1-DERISKED-BF16", "repository", False),
    ("Blackfrost-AI/red-snow-53-flash", "collection", False),
    ("orcarouter/OrcaSAQ-2-Cyber-27B-Uncensored-GGUF", "repository", False),
    ("autotrust/GEV-26B-Decide", "repository", False),
    ("AtomicChat/LFM2.5-24B-A2B-Uncensored-GGUF", "repository", False),
    ("autotrust/JEV-35B", "repository", False),
    ("vllm-sr/d3", "repository", False),
    ("openbmb/MiniCPM-V-4.7-35B-A3B-gguf", "repository", False),
    ("doofz/THX-01", "repository", False),
    ("vllm-sr/d3-flash", "repository", False),
    ("inclusionAI/Ling-3.1-flash", "repository", False),
])
def test_usual_queue_requests_preserve_one_record_and_existing_research(identifier, source_kind, investigated):
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queue = inventory["additional_research_queue"]
    prefix = "collections/" if source_kind == "collection" else ""
    url = f"https://huggingface.co/{prefix}{identifier}"
    matches = [row for rows in (queue["entries"], queue.get("collection_entries", []),
                               inventory["repositories"], inventory["submitted_intake"]["entries"])
               for row in rows if row.get("url") == url]
    assert len(matches) == 1, url
    row = matches[0]
    assert {"research", "investigate", "implement", "download", "qualify"} <= set(
        row.get("requested_actions", []))
    assert (row["state"], row["investigated"], row["qualified"]) == (
        "investigated" if investigated else "queued", investigated, False)
    if source_kind == "collection":
        assert row["source_kind"] == "collection" and row["collection"] == identifier
        assert "repository" not in row
        assert row["members"] == [] and row["member_discovery"]["state"] == "pending"
        assert row["member_discovery"]["expanded"] is False
    else:
        assert row["repository"] == identifier
    if not investigated:
        assert row["source_host"] == "huggingface"
        assert row["download_admission"] == "blocked"
        assert row["download_request"]["requested"] is True
        assert row["download_request"]["admitted"] is False
        assert row["download_request"]["downloaded"] is False
        assert row["download_request"]["blockers"]
        assert not ({"revision", "checked_at", "architecture", "license", "runtime_route"} & row.keys())
    elif identifier.startswith("ISTA-DASLab/"):
        assert row["download_admission"] == "admitted"
        assert row["download_request"]["downloaded"] is True
    elif identifier.startswith("sudoingx/"):
        assert row["download_admission"] == "blocked"
        assert row["download_request"]["downloaded"] is False


@pytest.mark.parametrize("repository,actions", [
    ("D-240357/legal-gpt2-decoder", {"research", "investigate", "implement", "download", "qualify"}),
])
def test_recent_model_requests_are_queued_once_without_admission(repository, actions):
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queue = inventory["additional_research_queue"]
    requested = "huggingface.co", repository.casefold()
    matches = [row for rows in (queue["entries"], inventory["repositories"],
                               inventory["submitted_intake"]["entries"])
               for row in rows if _research_identity(row) == requested]
    assert len(matches) == 1, repository
    row = matches[0]
    assert row["url"] == f"https://huggingface.co/{repository}"
    assert row["source_host"] == "huggingface" and row["repository"] == repository
    assert (row["state"], row["investigated"], row["qualified"]) == ("investigated", True, False)
    assert actions <= set(row["requested_actions"])
    assert row["download_admission"] == "blocked"
    assert row["download_request"]["requested"] is True
    assert row["download_request"]["admitted"] is False
    assert row["download_request"]["downloaded"] is False
    assert row["download_request"]["blockers"]
    for path in (ROOT / "verification/local-coverage-foundation").glob("download-queue*.json"):
        assert not any(_research_identity(item) == requested
                       for item in json.loads(path.read_text())["artifacts"]), path


@pytest.mark.parametrize("repository,revision", [
    ("D-240357/legal-gpt2-decoder", "ceed8e2a0e7c47aa710e9e524317d1867af16b17"),
])
def test_recent_model_source_assessment_is_pinned_and_not_qualification(repository, revision):
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    row = next(item for item in inventory["additional_research_queue"]["entries"]
               if item["repository"] == repository)
    assert row.get("revision") == revision
    assessment = row["source_assessment"]
    assert assessment["scope"] == "source-only acquisition screening"
    assert assessment["source_urls"]
    assert any(f"/resolve/{revision}/" in url for url in assessment["source_urls"])
    assert assessment["local_qualification"] == "not-run"
    assert assessment["weight_downloads_performed"] is False
    assert assessment["remote_code_executed"] is False
    assert assessment["placement_verified"] is False
    assert assessment["dependencies"] and assessment["remaining_gates"]
    artifacts = assessment["candidate_artifacts"]
    assert artifacts and len({item["path"] for item in artifacts}) == len(artifacts)
    assert assessment["candidate_bytes"] == sum(item["size"] for item in artifacts)
    for artifact in artifacts:
        assert isinstance(artifact["size"], int) and artifact["size"] > 0
        assert re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"])
    assert row["download_admission"] == "blocked" and row["qualified"] is False
    assert row["download_request"]["admitted"] is False
    assert row["download_request"]["downloaded"] is False


def test_strata_request_is_queued_once_without_admission():
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queue = inventory["additional_research_queue"]
    requested = "github.com", "niko1221/strata"
    matches = [row for rows in (queue["entries"], inventory["repositories"],
                               inventory["submitted_intake"]["entries"])
               for row in rows if _research_identity(row) == requested]
    assert len(matches) == 1
    row = matches[0]
    assert row["url"] == "https://github.com/Niko1221/Strata"
    assert row["repository"] == "Niko1221/Strata" and row["source_host"] == "github"
    assert (row["state"], row["investigated"], row["qualified"]) == ("queued", False, False)
    assert set(row["requested_actions"]) == {"research", "investigate", "implement", "download", "qualify"}
    assert row["download_admission"] == "blocked"
    assert row["download_request"]["requested"] is True
    assert row["download_request"]["admitted"] is False
    assert row["download_request"]["downloaded"] is False
    assert row["download_request"]["blockers"]
    assert not ({"revision", "checked_at", "architecture", "license", "runtime_route"} & row.keys())
    identities = [_research_identity(entry) for entry in queue["entries"]]
    assert len(identities) == len(set(identities)) == queue["unique_repository_count"]
    for path in (ROOT / "verification/local-coverage-foundation").glob("download-queue*.json"):
        assert not any(_research_identity(item) == requested
                       for item in json.loads(path.read_text())["artifacts"]), path


def test_research_identity_separates_collections_from_repositories():
    collection = {"source_host": "huggingface", "source_kind": "collection",
                  "collection": "Blackfrost-AI/red-snow-53-flash"}
    repeated = {**collection, "collection": "BLACKFROST-AI/RED-SNOW-53-FLASH"}
    repository = {"source_host": "huggingface", "repository": collection["collection"]}
    assert _research_identity(collection) == (
        "huggingface.co", "collections/blackfrost-ai/red-snow-53-flash")
    assert _research_identity(collection) == _research_identity(repeated)
    assert _research_identity(collection) != _research_identity(repository)
    assert len({_research_identity(row) for row in (collection, repeated, repository)}) == 2
    assert _research_url(collection) == "https://huggingface.co/collections/Blackfrost-AI/red-snow-53-flash"
    assert _research_url(repository) == "https://huggingface.co/Blackfrost-AI/red-snow-53-flash"


def test_research_identity_separates_hosts_and_deduplicates_case():
    github = {"source_host": "github", "repository": "Niko1221/Strata"}
    repeated = {"source_host": "github", "repository": "NIKO1221/STRATA"}
    hub = {"repository": "Niko1221/Strata"}
    assert _research_identity(github) == _research_identity(repeated)
    assert _research_identity(github) != _research_identity(hub)
    assert len({_research_identity(row) for row in (github, repeated, hub)}) == 2


@pytest.mark.parametrize("source_host,url,valid", [
    ("github", "https://github.com/Niko1221/Strata", True),
    ("huggingface", "https://huggingface.co/Niko1221/Strata", True),
    ("github", "https://huggingface.co/Niko1221/Strata", False),
    ("huggingface", "https://github.com/Niko1221/Strata", False),
    ("github", "https://github.com/niko1221/strata", False),
])
def test_research_url_preserves_source_and_literal_identifier(source_host, url, valid):
    row = {"source_host": source_host, "repository": "Niko1221/Strata"}
    assert (url == _research_url(row)) is valid


def test_research_identity_rejects_unknown_sources():
    with pytest.raises(KeyError):
        _research_identity({"source_host": "example", "repository": "Niko1221/Strata"})


def test_unaccepted_license_keeps_a_research_record_out_of_downloads():
    """Unaccepted license terms keep a researched repository off every download path.

    Retirement removed the original Swift Qwen3.8 case. An unaccepted review
    must still block acquisition and routing, regardless of public availability.
    """

    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    reviewed = [row for row in inventory["additional_research_queue"]["entries"]
                if "license_review" in row]
    by_repo = {row["repository"]: row for row in reviewed}
    held = by_repo["dealignai/Nanbeige4.3-33B-UNCENSORED-GGUF"]
    assert held["license_review"]["accepted"] is False and held["selected_gguf_bytes"]
    retired = "ukisai/Swift-Qwen3.8-27B-GGUF"
    assert retired not in {row["repository"] for row in inventory["additional_research_queue"]["entries"]}
    queues = sorted((ROOT / "verification/local-coverage-foundation").glob("download-queue*.json"))
    assert queues, "no download queue manifests to check against"
    queued = {artifact["repository"].lower()
              for queue in queues for artifact in json.loads(queue.read_text())["artifacts"]}
    assert retired.lower() not in queued
    loaded = {name for preset in model_catalog.presets(ROOT / "llama-models.ini").values()
              for name in model_catalog.artifacts(preset)}
    problems = []
    for row in reviewed:
        accepted = row["license_review"].get("accepted")
        if not isinstance(accepted, bool):
            problems.append((row["repository"], "license review does not state acceptance"))
            continue
        if accepted:
            continue
        if row.get("download_admission") != "blocked":
            problems.append((row["repository"], "terms unaccepted but download not blocked"))
        if row["repository"].lower() in queued:
            problems.append((row["repository"], "named by a download queue"))
        for name in sorted(set(row.get("selected_gguf_bytes", {})) & loaded):
            problems.append((row["repository"], f"a router preset loads {name}"))
    assert problems == [], problems


def test_recorded_research_hashes_pair_with_recorded_sizes():
    """A recorded SHA-256 names exactly the files whose sizes are recorded.

    Swift's publisher ships two checksum files that disagree at the pinned
    revision: ``SHA256SUMS`` matches the LFS SHA-256 of every GGUF, while
    ``SHA256SUMS.quants`` still lists three superseded uploads. The record keeps
    the LFS values. A digest with no size beside it, or a size with no digest, is
    how a later transfer ends up checking one file against another's hash.
    """
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    hashed = [row for row in inventory["additional_research_queue"]["entries"]
              if "selected_gguf_sha256" in row]
    assert hashed, "no research record carries pinned hashes"
    problems = []
    for row in hashed:
        hashes, sizes = row["selected_gguf_sha256"], row.get("selected_gguf_bytes", {})
        if set(hashes) != set(sizes):
            problems.append((row["repository"], "hashed and sized files differ"))
        for name, digest in hashes.items():
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                problems.append((row["repository"], name, "not a SHA-256 digest"))
        for name, size in sizes.items():
            if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
                problems.append((row["repository"], name, "not a byte count"))
    assert problems == [], problems


def test_coverage_map_contains_all_outer_tracked_files():
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")) - {"", "upstream/llama.cpp"}
    tracked = {path for path in tracked if not (
        path.startswith('proofs/') and path.endswith('/.gitkeep')
        or (ROOT / path).is_symlink() and (ROOT / path).resolve().is_relative_to(ROOT / 'proofs'))}
    coverage = (ROOT / "docs/reference/COVERAGE-MAP.md").read_text()
    mapped = set(re.findall(r"\| \[`([^`]+)`\]", coverage))
    assert tracked == mapped, {"missing": sorted(tracked - mapped), "obsolete": sorted(mapped - tracked)}


def test_amdgpu_profiles_are_one_current_copy_per_pci_identity():
    directory = ROOT / "config/hardware/amdgpu"
    profile_names = {
        "amdgpu-custom-state.pci:0000:03:00.0",
        "amdgpu-custom-state.pci:0000:07:00.0",
        "amdgpu-custom-state.pci:0000:0a:00.0",
    }
    tracked = {
        path for path in subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")
        if path.startswith("config/hardware/amdgpu/")
    }
    expected = {
        "config/hardware/amdgpu/README.md",
        "config/hardware/amdgpu/SHA256SUMS",
        *(f"config/hardware/amdgpu/{name}" for name in profile_names),
    }
    assert tracked == expected
    assert {path.name for path in directory.glob("amdgpu-custom-state.*")} == profile_names
    checksums = (directory / "SHA256SUMS").read_text().splitlines()
    assert len(checksums) == len(profile_names)
    names = {line.split("  ", 1)[1] for line in checksums}
    assert names == profile_names
    for line in checksums:
        digest, name = line.split("  ", 1)
        assert re.fullmatch(r"[0-9a-f]{64}", digest)
        assert hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest


def test_documentation_audit_inventory_and_disposition_counts():
    audit = json.loads((ROOT / "docs/reference/documentation-audit-2026-09-07.json").read_text())
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")
    expected = {path for path in tracked if path.endswith(".md") or (
        path.startswith("docs/reference/") and path.endswith(".json"))}
    entries = audit["entries"]
    paths = [entry["path"] for entry in entries]
    assert len(paths) == len(set(paths)) == audit["inventory_count"]
    assert set(paths) == expected
    counts = {}
    for entry in entries:
        disposition = entry["disposition"]
        assert disposition in audit["dispositions"]
        assert entry["source_evidence"] and entry["finding"] and entry["change"]
        counts[disposition] = counts.get(disposition, 0) + 1
    assert counts == audit["disposition_counts"]


def test_agent_worktrees_are_ignored_and_not_tracked():
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")
    assert not any(path.startswith(".claude/worktrees/") for path in tracked)
    probe = ".claude/worktrees/documentation-ignore-probe/README.md"
    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", probe], cwd=ROOT,
        capture_output=True, text=True, check=False)
    assert ignored.returncode == 0, ignored.stderr
    assert ignored.stdout.strip() == probe


def test_download_intake_does_not_claim_transfer_admission():
    inventory = json.loads((ROOT / "docs/reference/candidate-research-inventory.json").read_text())
    queue = inventory["additional_research_queue"]
    batch = next(row for row in queue["intake_batches"] if row["batch"] == "2026-09-14")
    records = {row["repository"]: row for row in queue["entries"]}
    assert batch["requested_actions"] == ["research", "investigate", "download"]
    # The original batch also contained two now-retired Qwen3.6 derivatives.
    assert batch["submitted_url_count"] == batch["unique_repository_count"] == 1
    assert [item["repository"] for item in batch["entries"]] == [
        "dealignai/DeepSeek-V4.1-Flash-UNCENSORED-FP8"
    ]
    for owner in ("jan1k", "LuffyTheFox"):
        prefix = owner + "/Qwen3.6-35B-A3B-Uncensored-Genesis-Hermes-Final"
        assert not any(name.startswith(prefix) for name in records)
    # The retained FP8 request has no artifact candidates. Keep the digest
    # and size checks live on blocked requests that do have selected files.
    blocked = [row for row in records.values()
               if row.get("download_request", {}).get("state") == "blocked"
               and "artifact_candidates" in row["download_request"]]
    assert records[batch["entries"][0]["repository"]] in blocked
    assert any(row["download_request"]["artifact_candidates"] for row in blocked)
    for record in blocked:
        request = record["download_request"]
        assert request["requested"] is True
        assert request["state"] == "blocked" and request["blockers"]
        assert request["downloaded"] is False and request["admitted"] is False
        assert record["qualified"] is False
        for artifact in request["artifact_candidates"]:
            assert artifact["size"] > 0
            assert re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"])
            assert not artifact["path"].endswith("-v2.gguf")


def test_gate_output_directories_are_not_tracked():
    """Gate output is evidence about one run, not repository state.

    Every ``evidence/`` directory is ignored, and so is the TTS gate's
    ``artifacts/``, which holds waveforms it re-synthesises on every run. Four of
    those were committed by an unscoped ``git add`` in e86383b. Two things broke:
    the tracked-file inventory above went red, and -- less visibly -- the gate
    started dirtying the working tree that
    ``run_qualification.qualification_inputs_fingerprint`` hashes, so running it
    invalidated every step that had already passed.

    The coverage map alone does not catch this; a second unscoped commit that
    also added a row would satisfy it. Tracked-ness is the property that matters.
    """
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")) - {""}
    generated = sorted(
        path for path in tracked
        if (re.search(r"(^|/)(evidence|verification/tts-local/artifacts)/", path)
            or path.startswith('proofs/'))
        and not (path.startswith('proofs/') and path.endswith('/.gitkeep')))
    assert generated == [], generated

    # The ignore rule has to be narrow enough to leave the gate's *inputs* alone:
    # the reference clips the TTS gate clones a voice from are tracked fixtures.
    fixtures = sorted(path for path in tracked if path.endswith(".wav"))
    assert fixtures == [
        "verification/local-coverage-foundation/fixtures/asr/librispeech-mr-quilter.wav",
        "verification/local-coverage-foundation/fixtures/asr/qwen-asr-en.wav",
    ], fixtures
    # check-ignore echoes only the paths it would ignore, so an empty result is
    # the assertion. --quiet is not usable here: it takes a single pathname.
    ignored = subprocess.run(["git", "check-ignore", *fixtures],
                             cwd=ROOT, check=False, capture_output=True, text=True)
    assert ignored.stdout == "", ignored.stdout


def test_signalled_gate_exit_is_not_documented_as_a_pass():
    """A non-zero or signalled exit is a failed run until proven otherwise.

    An artifact persists between runs, so a gate that crashes can leave an older
    ``"pass": true`` on disk -- the same hazard the runner's exit 5 already fails
    closed on. Documentation that says to prefer the artifact over the exit code
    without first pinning the artifact to *this* run teaches operators to launder
    a crash into a verdict, which on a host that is retiring corrupt pages is how
    a hardware fault gets recorded as a passing model.
    """
    troubleshooting = (ROOT / "docs/reference/TROUBLESHOOTING.md").read_text()
    for phrase in ("Trust the artifact, not the exit code",
                   "trust the artifact, not the exit code"):
        assert phrase not in troubleshooting, phrase

    section = troubleshooting.partition("## A failed process outranks a passing artifact")[2]
    section = section.partition("\n## ")[0]
    assert section, "the section the signalled-exit row points at is missing"
    for required in ("recorded_at", "boot_id", "exit_after_verdict",
                     "BUG: Bad page state"):
        assert required in section, required
