import importlib.util
import io
import json
import runpy
import urllib.request
import os
import subprocess
from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
# Running the script puts scripts/ on sys.path; loading it out of band has to
# arrange the same thing, or its shared display module is not importable.
sys.path.insert(0, str(ROOT / 'scripts'))
spec = importlib.util.spec_from_file_location('serve_model', ROOT / 'scripts/serve-model.py')
assert spec is not None and spec.loader is not None
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)

import model_catalog


def test_listing_leads_with_the_weight_filename_not_the_alias(capsys):
    assert m.main(['--list']) == 0
    out = capsys.readouterr().out
    assert 'Gemma-4-12B-it-heretic-Q6_K.gguf + mmproj-Gemma-4-12B-it-BF16.gguf (Reader-only text and image analysis; no executable tools)' in out
    assert 'qwen2.5-coder-7b-q8_0.gguf' not in out and 'qwen25-coder-7b-fim' not in out
    assert 'Qwen4-35B-A3B-OBLITERATED-Q8_0.gguf + mmproj-F16.gguf' in out
    assert 'dflash-Qwen4-35B-A3B-Q8_0.gguf' in out
    assert '[compatibility alias: gemma4-heretic-vision]' in out
    assert 'Qwen3' not in out and '[compatibility alias: heretic]' not in out
    for line in out.splitlines():
        assert not line.startswith('gemma4-heretic-vision'), line


def test_every_listed_preset_leads_with_identity_and_tags_its_alias(capsys):
    assert m.main(['--list']) == 0
    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    registry = model_catalog.presets(ROOT / 'llama-models.ini')
    catalog = model_catalog.load_catalog(ROOT / 'config/model-catalog.json')
    assert len(lines) == len(registry)
    for line, (alias, preset) in zip(lines, sorted(registry.items())):
        first_artifact = model_catalog.artifacts(preset)[0]
        assert line.startswith(first_artifact), (alias, line)
        for artifact in model_catalog.artifacts(preset):
            assert artifact in line, (alias, artifact)
        assert f"({catalog[alias]['purpose']})" in line, alias
        assert line.rstrip().endswith(f"[compatibility alias: {alias}]"), alias


def test_listing_details_add_source_and_paths_without_replacing_identity(capsys):
    assert m.main(['--list', '--details']) == 0
    out = capsys.readouterr().out
    assert 'source: unsloth/Qwen4-35B-A3B-GGUF UD-Q6_K' in out
    assert 'source: huihui-ai/Huihui-Qwen4-35B-A3B-abliterated-GGUF' in out
    assert 'Gemma-4-12B-it-heretic-Q6_K.gguf + mmproj-Gemma-4-12B-it-BF16.gguf (Reader-only text and image analysis; no executable tools)' in out
    registry = model_catalog.presets(ROOT / 'llama-models.ini')
    for alias, preset in registry.items():
        block = out.split(f'[compatibility alias: {alias}]\n', 1)[1].splitlines()
        details = []
        for line in block:
            if not line.startswith('  '):
                break
            details.append(line.strip())
        assert f"model: {preset['model']}" in details
        for role, key in [('projector', 'mmproj'), ('draft', 'model-draft')]:
            paths = [line for line in details if line.startswith(role + ': ')]
            assert paths == ([f'{role}: {preset[key]}'] if key in preset else []), alias


def test_catalog_covers_every_preset():
    catalog = model_catalog.load_catalog(ROOT / 'config/model-catalog.json')
    assert set(catalog) == set(model_catalog.presets(ROOT / 'llama-models.ini'))


def test_listing_fails_closed_on_an_uncatalogued_preset(tmp_path, capsys):
    catalog = tmp_path / 'catalog.json'
    catalog.write_text('{"ridge": {"source": "s", "purpose": "p"}}')
    assert m.main(['--list', '--catalog', str(catalog)]) == 2
    assert 'missing a source and purpose' in capsys.readouterr().err


def test_listing_fails_closed_on_a_blank_catalog_field(tmp_path, capsys):
    catalog = tmp_path / 'catalog.json'
    catalog.write_text('{"ridge": {"source": "s", "purpose": "  "}}')
    assert m.main(['--list', '--catalog', str(catalog)]) == 2
    assert 'invalid catalog entry: ridge' in capsys.readouterr().err


def test_the_source_label_is_not_the_artifact_identity():
    registry = model_catalog.presets(ROOT / 'llama-models.ini')
    catalog = model_catalog.load_catalog(ROOT / 'config/model-catalog.json')
    identity = model_catalog.identity(registry['gemma4-heretic-vision'])
    assert identity.startswith('Gemma-4-12B-it-heretic-Q6_K.gguf')
    assert catalog['gemma4-heretic-vision']['source'] == 'Gemma-4-12B-it-Heretic Q6_K with its BF16 projector'
    assert catalog['gemma4-heretic-vision']['source'] != identity
    assert model_catalog.artifacts(registry['gemma4-heretic-vision']) == [
        'Gemma-4-12B-it-heretic-Q6_K.gguf', 'mmproj-Gemma-4-12B-it-BF16.gguf']
    # Unsloth and Huihui use identical basenames for different first shards.
    base, other = 'qwen4-35b-a3b', 'qwen4-35b-a3b-huihui'
    assert registry[base]['model'] != registry[other]['model']
    assert catalog[base]['source'] != catalog[other]['source']
    assert model_catalog.describe_alias(base, registry, catalog) != model_catalog.describe_alias(other, registry, catalog)


def test_every_preset_artifact_is_the_path_the_ini_serves():
    registry = model_catalog.presets(ROOT / 'llama-models.ini')
    for alias, preset in registry.items():
        cmd = m.command(alias, dict(preset), {'host': '127.0.0.1', 'port': 8080})
        served = [Path(cmd[cmd.index(f'--{key}') + 1]).name
                  for key in ('model', 'mmproj', 'model-draft') if f'--{key}' in cmd]
        assert served == model_catalog.artifacts(preset), alias


def test_local_registry_is_empty_rather_than_raising_on_unreadable_config(monkeypatch, tmp_path):
    monkeypatch.setattr(model_catalog, 'PRESETS', tmp_path / 'absent.ini')
    monkeypatch.setattr(model_catalog, 'CATALOG', tmp_path / 'absent.json')
    assert model_catalog.local_registry() == ({}, {})
    assert model_catalog.describe_alias('heretic', {}, {}) == 'heretic (not a configured preset)'


def test_the_alias_is_labelled_as_compatibility_metadata_not_as_a_name():
    registry = model_catalog.presets(ROOT / 'llama-models.ini')
    catalog = model_catalog.load_catalog(ROOT / 'config/model-catalog.json')
    line = model_catalog.labelled('gemma4-heretic-vision', registry, catalog)
    assert line.startswith('Gemma-4-12B-it-heretic-Q6_K.gguf')
    assert line.endswith('[compatibility alias: gemma4-heretic-vision]')
    # An id with no preset has no identity to lead with; that is the only case
    # where the bare handle is all there is to print.
    assert model_catalog.labelled('zeta', registry, catalog) == 'zeta (not a configured preset)'


@pytest.mark.parametrize('aliases', [[], ['ridge'], ['qwen25-coder-7b-fim'],
                                     ['gemma4-heretic-vision', 'heretic'], ['../missing']])
def test_direct_check_rejects_invalid_batch_before_io(aliases, tmp_path, monkeypatch):
    script = tmp_path / 'scripts' / 'verify-router-models.py'
    script.parent.mkdir()
    script.write_bytes((ROOT / 'scripts' / script.name).read_bytes())
    monkeypatch.setattr(sys, 'argv', [str(script), *aliases])
    calls = []
    monkeypatch.setattr(urllib.request, 'urlopen', lambda *a, **kw: calls.append(a))
    with pytest.raises(SystemExit) as error:
        runpy.run_path(str(script), run_name='__main__')
    assert error.value.code
    assert calls == [] and not (tmp_path / 'proofs').exists()


def test_direct_check_only_dispatches_the_requested_chat_alias(tmp_path, monkeypatch, capsys):
    script = tmp_path / 'scripts' / 'verify-router-models.py'
    script.parent.mkdir()
    script.write_bytes((ROOT / 'scripts' / script.name).read_bytes())
    monkeypatch.setattr(sys, 'argv', [str(script), 'qwen4-35b-a3b'])
    calls = []

    def reply(req, timeout):
        if isinstance(req, str):
            assert req == 'http://127.0.0.1:8080/models'
            return io.BytesIO(b'{"data": []}')
        assert req.full_url == 'http://127.0.0.1:8080/v1/chat/completions'
        calls.append(json.loads(req.data))
        return io.BytesIO(b'{"choices": [{"message": {"content": "pong"}}]}')

    monkeypatch.setattr(urllib.request, 'urlopen', reply)
    runpy.run_path(str(script), run_name='__main__')
    assert [body['model'] for body in calls] == ['qwen4-35b-a3b']
    assert 'tools' not in calls[0]
    assert 'dflash-Qwen4-35B-A3B-Q8_0.gguf' in capsys.readouterr().out
    assert (tmp_path / 'proofs/verification/manual/evidence/direct-qwen4-35b-a3b.json').is_file()


def test_all_presets_have_wrappers():
    for alias, preset in m.presets(ROOT / 'llama-models.ini').items():
        wrapper = ROOT / f'scripts/serve-{alias}.sh'
        assert wrapper.is_file() and os.access(wrapper, os.X_OK), alias
        plan = json.loads(subprocess.check_output([str(wrapper), '--port', '18129'],
                                                 cwd=ROOT.parent, text=True, timeout=10))
        assert plan['plan_only'] is True and plan['alias'] == alias
        assert plan['command'] == m.command(alias, preset, {'host': '127.0.0.1', 'port': 18129})


@pytest.mark.parametrize('fit', ['on', 'off'])
def test_fit_preserves_explicit_placement(fit):
    values = {'model': 'weights.gguf', 'fit': fit}
    cmd = m.command('test', values, {'host': '127.0.0.1', 'port': 18129})
    assert cmd.count('--fit') == 1
    assert cmd[cmd.index('--fit') + 1] == fit


@pytest.mark.parametrize('fit', ['--bad', '0', '', 'false'])
def test_fit_rejects_non_modes(fit):
    with pytest.raises(ValueError, match='fit must be on or off'):
        m.command('test', {'model': 'weights.gguf', 'fit': fit}, {'host': '127.0.0.1', 'port': 18129})


def test_fit_placement_keys_reach_the_command():
    # The DeepSeek V4.1 presets are placed by --fit against per-card margins and
    # read their largest tensors from the mapped file on demand. Dropping either
    # would serve a different placement than the one measured.
    values = {'model': 'weights-00001-of-00006.gguf', 'fit': 'on',
              'fit-target': '1280,1280,3840', 'lazy-mode': 'on', 'load-mode': 'mmap'}
    cmd = m.command('test', values, {'host': '127.0.0.1', 'port': 18129})
    assert cmd[7:] == ['--model', 'weights-00001-of-00006.gguf', '--fit', 'on',
                       '--fit-target', '1280,1280,3840', '--lazy-mode', 'on',
                       '--load-mode', 'mmap']



def test_shared_and_specific_settings_merge():
    presets = m.presets(ROOT / 'llama-models.ini')
    values = presets['qwen4-35b-a3b']
    assert values['ctx-size'] == '524288'
    assert values['tensor-split'] != presets['gemma4-heretic-vision']['tensor-split']
    assert len(values['tensor-split'].split(',')) == 3
    cmd = m.command('qwen4-35b-a3b', values, {'host': '127.0.0.1', 'port': 8080})
    assert cmd[cmd.index('--load-mode') + 1] == 'none'
    assert '--jinja' in cmd
    assert cmd[cmd.index('--alias') + 1] == 'qwen4-35b-a3b'
    assert cmd[cmd.index('--presence-penalty') + 1] == '1.5'
    assert cmd[cmd.index('--model-draft') + 1] == values['model-draft']
    assert cmd[cmd.index('--spec-type') + 1] == 'draft-dflash'


def test_draft_artifact_is_displayed_and_checked_before_execution(tmp_path, monkeypatch, capsys):
    profile = tmp_path / 'isolated.ini'
    weight = tmp_path / 'weights.gguf'
    weight.touch()
    profile.write_text(f'[test]\nmodel = {weight}\nrequire-server-binary = 1\n'
                       'model-draft = models/draft.gguf\nspec-type = draft-dflash\n')
    monkeypatch.setattr(m, 'ROOT', tmp_path)
    draft = tmp_path / 'models/draft.gguf'
    argv = ['test', '--presets', str(profile), '--port', '18129',
            '--server-binary', str(tmp_path / 'llama-server')]
    calls = []
    monkeypatch.setattr(m.os, 'execv', lambda *args: calls.append(args))
    assert m.main(argv) == 0
    cmd = json.loads(capsys.readouterr().out)['command']
    assert cmd[cmd.index('--model-draft') + 1] == str(draft)
    assert model_catalog.artifacts(m.presets(profile)['test']) == ['weights.gguf', 'draft.gguf']
    assert m.main(argv + ['--execute']) == 2
    assert f'missing model-draft: {draft}' in capsys.readouterr().err
    assert calls == []


def test_unknown_preset_key_fails_closed():
    with pytest.raises(ValueError):
        m.command('x', {'model': '/tmp/m.gguf', 'shell': 'evil'}, {'host': '127.0.0.1', 'port': 8080})


def test_non_loopback_is_rejected():
    with pytest.raises(ValueError):
        m.command('x', {'model': '/tmp/m.gguf'}, {'host': '0.0.0.0', 'port': 8080})


@pytest.mark.parametrize('kwargs', ['{"reasoning_effort":"none"}', '{"reasoning_effort": "none", "note": "a;b = c"}'])
def test_chat_template_kwargs_remain_one_literal_argument(kwargs):
    cmd = m.command('nex', {'model': '/tmp/m.gguf', 'chat-template-kwargs': kwargs},
                    {'host': '127.0.0.1', 'port': 8080})
    assert cmd[-2:] == ['--chat-template-kwargs', kwargs]


def test_arguments_remain_literal():
    cmd = m.command('x', {'model': '/tmp/a;touch bad.gguf'}, {'host': '127.0.0.1', 'port': 8080})
    assert cmd[cmd.index('--model') + 1] == '/tmp/a;touch bad.gguf'


def test_plan_does_not_launch(monkeypatch,capsys):
    def forbidden(*a, **kw):
        raise AssertionError('unexpected exec')
    monkeypatch.setattr(m.os, 'execv', forbidden)
    assert m.main(['gemma4-heretic-vision']) == 0
    assert 'plan_only' in capsys.readouterr().out


def test_unknown_alias_is_rejected():
    assert m.main(['unknown-alias']) == 2


def test_isolated_preset_previews_only_the_selected_server(tmp_path, monkeypatch, capsys):
    profile = tmp_path / 'isolated.ini'
    profile.write_text('[test]\nmodel = models/test.gguf\nrequire-server-binary = 1\n'
                       'device = none\ngpu-layers = 0\noffline = 1\nwebui = 0\nno-mmproj = 1\n')
    binary = tmp_path / 'foreign runtime' / 'llama-server'
    calls = []
    monkeypatch.setattr(m.os, 'execv', lambda *args: calls.append(args))
    assert m.main(['test', '--presets', str(profile), '--server-binary', str(binary), '--port', '18129']) == 0
    out = json.loads(capsys.readouterr().out)
    assert out['plan_only'] is True and calls == []
    assert out['command'] == [str(binary), '--host', '127.0.0.1', '--port', '18129', '--alias', 'test',
                              '--model', str(ROOT / 'models/test.gguf'), '--device', 'none',
                              '--gpu-layers', '0', '--offline', '--no-webui', '--no-mmproj']


def test_isolated_preset_cannot_fall_back_to_stock(tmp_path, capsys):
    profile = tmp_path / 'isolated.ini'
    profile.write_text('[test]\nmodel = models/test.gguf\nrequire-server-binary = 1\n')
    assert m.main(['test', '--presets', str(profile), '--port', '18129', '--execute']) == 2
    assert 'requires --server-binary' in capsys.readouterr().err
    assert m.main(['test', '--presets', str(profile), '--server-binary', str(m.BINARY), '--port', '18129']) == 2
    assert 'must differ from the pinned router binary' in capsys.readouterr().err


def test_alternate_server_requires_an_alternate_preset_and_port(tmp_path, capsys):
    binary = str(tmp_path / 'llama-server')
    profile = tmp_path / 'isolated.ini'
    profile.write_text('[test]\nmodel = models/test.gguf\n')
    assert m.main(['gemma4-heretic-vision', '--server-binary', binary, '--port', '18129']) == 2
    assert 'requires an alternate --presets' in capsys.readouterr().err
    assert m.main(['test', '--presets', str(profile), '--server-binary', binary]) == 2
    assert 'requires an explicit --port' in capsys.readouterr().err
    assert m.main(['test', '--presets', str(profile), '--server-binary', binary, '--port', '8080']) == 2
    assert 'must differ from the configured serving port' in capsys.readouterr().err


def test_alternate_serving_config_cannot_select_the_router_port(tmp_path, capsys):
    profile = tmp_path / 'isolated.ini'
    profile.write_text('[test]\nmodel = models/test.gguf\nrequire-server-binary = 1\n')
    other = tmp_path / 'serving.json'
    other.write_text('{"host": "127.0.0.1", "port": 18128}')
    router_port = json.loads(m.SERVING_CONFIG.read_text())['port']
    assert m.main(['test', '--presets', str(profile), '--config', str(other), '--port', str(router_port),
                   '--server-binary', str(tmp_path / 'llama-server')]) == 2
    assert 'must differ from the configured serving port' in capsys.readouterr().err


@pytest.mark.parametrize('override', [['--device', 'ROCm0'], ['--tensor-split', '1,1']])
def test_isolated_preset_refuses_cpu_placement_overrides(tmp_path, capsys, override):
    profile = tmp_path / 'isolated.ini'
    profile.write_text('[test]\nmodel = models/test.gguf\nrequire-server-binary = 1\ndevice = none\n')
    assert m.main(['test', '--presets', str(profile), '--port', '18129',
                   '--server-binary', str(tmp_path / 'llama-server'), *override]) == 2
    assert 'must come from the isolated preset' in capsys.readouterr().err


def test_isolated_execution_rejects_a_hard_link_to_stock(tmp_path, monkeypatch, capsys):
    model = tmp_path / 'weights.gguf'
    model.touch()
    profile = tmp_path / 'isolated.ini'
    profile.write_text(f'[test]\nmodel = {model}\nrequire-server-binary = 1\n')
    stock = tmp_path / 'stock'
    stock.touch(mode=0o700)
    alternate = tmp_path / 'alternate'
    alternate.hardlink_to(stock)
    monkeypatch.setattr(m, 'BINARY', stock)

    def forbidden(*args):
        raise AssertionError('stock server must not be executed')

    monkeypatch.setattr(m.os, 'execv', forbidden)
    assert m.main(['test', '--presets', str(profile), '--port', '18129',
                   '--server-binary', str(alternate), '--execute']) == 2
    assert 'must differ from the pinned router binary' in capsys.readouterr().err


def test_isolated_execution_uses_the_same_explicit_binary(tmp_path, monkeypatch):
    model = tmp_path / 'test.gguf'
    model.touch()
    profile = tmp_path / 'isolated.ini'
    profile.write_text(f'[test]\nmodel = {model}\nrequire-server-binary = 1\n')
    binary = tmp_path / 'llama-server'
    binary.touch(mode=0o700)
    calls = []

    class Socket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def bind(self, address):
            calls.append(('bind', address))

    monkeypatch.setattr(m.socket, 'socket', Socket)
    monkeypatch.setattr(m.os, 'execv', lambda path, argv: calls.append(('exec', path, argv)))
    assert m.main(['test', '--presets', str(profile), '--server-binary', str(binary),
                   '--port', '18129', '--execute']) == 0
    assert calls == [('bind', ('127.0.0.1', 18129)),
                     ('exec', str(binary), [str(binary), '--host', '127.0.0.1', '--port', '18129',
                                            '--alias', 'test', '--model', str(model)])]
