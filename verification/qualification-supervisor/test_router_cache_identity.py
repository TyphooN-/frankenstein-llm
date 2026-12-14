"""Offline identity checks: no model store, network or systemd contact."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import pytest
import qualification_cache as cache


@pytest.fixture
def preset(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, 'ROOT', tmp_path)
    (tmp_path / 'config').mkdir()
    (tmp_path / 'models').mkdir()
    (tmp_path / 'config/qualification-integrity.json').write_text(
        json.dumps({'schema': 1, 'excluded': [], 'pins': {}}))
    target = tmp_path / 'models/main.gguf'
    draft = tmp_path / 'models/draft-00001-of-00002.gguf'
    second = draft.with_name('draft-00002-of-00002.gguf')
    target.write_bytes(b'weights')
    draft.write_bytes(b'first')
    second.write_bytes(b'x' * (cache.MAX_RECORD + 1))
    (tmp_path / 'llama-models.ini').write_text(
        f'[*]\nmodel-draft={draft}\n[a]\nmodel={target}\n')
    return target, second


def test_reuse_requires_both_draft_shards_and_live_generation(preset, tmp_path, monkeypatch):
    target, second = preset
    store = cache.Store(tmp_path / 'receipts')
    generation = {'pid': 101, 'manifest': 'first'}
    monkeypatch.setattr(cache, 'router_identity', lambda: generation.copy(), raising=False)
    calls = []

    def gate():
        calls.append(True)
        return {'model': 'a', 'pass': True}

    def invoke():
        key = cache.model_key('router-models', 'a', [target])
        return cache.run_cached('router-models', 'a', key, gate, store=store)

    invoke()
    assert invoke()['qualification_reused']
    second.write_bytes(b'y' * (cache.MAX_RECORD + 1))
    assert not invoke()['qualification_reused']
    generation['manifest'] = 'changed'
    assert not invoke()['qualification_reused']
    assert invoke()['qualification_reused'] and len(calls) == 3
    second.unlink()
    with pytest.raises(OSError):
        invoke()
    assert len(calls) == 3


def test_draft_uses_full_content_not_timestamp(preset):
    _, second = preset
    assert hashlib.sha256(second.read_bytes()).hexdigest() in json.dumps(cache.preset_identity('a'))


def test_excluded_hardlink_refused_before_read(preset, tmp_path):
    target, _ = preset
    alias = target.with_name('excluded.gguf')
    alias.hardlink_to(target)
    (tmp_path / 'config/qualification-integrity.json').write_text(json.dumps({
        'schema': 1, 'excluded': ['models/excluded.gguf'], 'pins': {}}))
    original = Path.open

    def checked(path, *args, **kwargs):
        if path in (target, alias):
            pytest.fail('excluded data was opened')
        return original(path, *args, **kwargs)

    with patch.object(Path, 'open', checked), pytest.raises(ValueError, match='excluded'):
        cache.preset_identity('a')


def test_expected_digest_mismatch_does_not_remove_file(preset, tmp_path):
    target, _ = preset
    (tmp_path / 'config/qualification-integrity.json').write_text(json.dumps({
        'schema': 1, 'excluded': [], 'pins': {'models/main.gguf': [7, '0' * 64]}}))
    with pytest.raises(ValueError, match='digest'):
        cache.preset_identity('a')
    assert target.read_bytes() == b'weights'


def test_split_count_zero_never_produces_empty_proof(preset, tmp_path):
    (tmp_path / 'llama-models.ini').write_text('[a]\nmodel=missing-00001-of-00000.gguf\n')
    with pytest.raises(ValueError):
        cache.preset_identity('a')


def test_missing_serving_identity_has_no_checkout_fallback(preset, tmp_path):
    exe = tmp_path / 'upstream/llama.cpp/build/bin/llama-server'
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b'not live')
    with patch.object(cache, 'router_identity', create=True, side_effect=ValueError('no listener')):
        with pytest.raises(ValueError, match='no listener'):
            cache.model_key('repository-agent', 'a', [exe])


def test_absent_policy_refuses_before_hash(preset, tmp_path):
    (tmp_path / 'config/qualification-integrity.json').unlink()
    with pytest.raises(OSError):
        cache.preset_identity('a')


def test_manifest_covers_every_serving_file(tmp_path):
    names = ['llama-server', 'libllama-server-impl.so', 'libllama.so.1', 'libggml.so.1',
             'libggml-base.so.1', 'libggml-cpu.so.1', 'libggml-hip.so.1',
             'libmtmd.so.1', 'libllama-common.so.1']
    bindir = tmp_path / 'bin'
    bindir.mkdir()
    rows = []
    for name in names:
        (bindir / name).write_bytes(b'good')
        rows.append({'kind': 'regular', 'path': name, 'bytes': 4,
                     'sha256': hashlib.sha256(b'good').hexdigest()})
    manifest = {'runtime': str(tmp_path), 'files': rows}
    mapped = {bindir / name for name in names}
    assert len(cache._serving_members(tmp_path, manifest, mapped)) == len(names)
    with pytest.raises(ValueError):
        cache._serving_members(tmp_path, manifest, mapped - {bindir / names[1]})
    with pytest.raises(ValueError):
        cache._serving_members(tmp_path, manifest, mapped | {tmp_path / 'libllama.so.1'})
    (bindir / names[1]).write_bytes(b'evil')
    with pytest.raises(ValueError):
        cache._serving_members(tmp_path, manifest, mapped)


@pytest.mark.parametrize('policy', [
    '{"schema":true,"excluded":[],"pins":{}}',
    '{"schema":1.0,"excluded":[],"pins":{}}',
    '{"schema":1,"excluded":["models/main.gguf"],"excluded":[],"pins":{}}',
    '{"schema":1,"excluded":[],"pins":{"models/main.gguf":null,"models/main.gguf":[7,"'
    + hashlib.sha256(b'weights').hexdigest() + '"]}}',
], ids=['boolean-schema', 'float-schema', 'shadowed-exclusion', 'shadowed-pin'])
def test_ambiguous_integrity_policy_stops_before_payload(preset, tmp_path, policy):
    target, _ = preset
    (tmp_path / 'config/qualification-integrity.json').write_text(policy)
    original = Path.open

    def checked(path, *args, **kwargs):
        if path.parent == target.parent:
            pytest.fail('payload opened despite ambiguous policy')
        return original(path, *args, **kwargs)

    with patch.object(Path, 'open', checked), pytest.raises(ValueError, match='integrity policy'):
        cache.preset_identity('a')


def test_excluded_last_draft_shard_blocks_even_the_primary(preset, tmp_path):
    target, second = preset
    (tmp_path / 'held.gguf').hardlink_to(second)
    (tmp_path / 'config/qualification-integrity.json').write_text(json.dumps({
        'schema': 1, 'excluded': ['held.gguf'], 'pins': {}}))
    original = Path.open

    def checked(path, *args, **kwargs):
        if path.parent == target.parent or path.suffix == '.gguf':
            pytest.fail('payload opened before preflighting the final draft shard')
        return original(path, *args, **kwargs)

    with patch.object(Path, 'open', checked), pytest.raises(ValueError, match='excluded'):
        cache.preset_identity('a')
