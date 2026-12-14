"""Real public consumers, in-process HTTP serialization; never model qualification.

Run in a disposable byte-bound Hermes source copy with its canonical runner and
native home guard. The only substituted production boundary is network I/O.
"""
from __future__ import annotations

import asyncio
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys

import pytest

httpcore = pytest.importorskip(
    "httpcore", reason="runs in the Hermes role gate's source copy, which provides httpcore")

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / 'verification/qualification-supervisor'
sys.path.insert(0, str(GATE))
import hermes_role_gate as gate
import hermes_role_runtime as runtime


def completion(case):
    return json.dumps({'model': 'heretic', 'choices': [{'finish_reason': 'stop',
        'message': {'role': 'assistant', 'content': case['positive_example']}}]}).encode()


class MemoryStream(httpcore.NetworkStream):
    def __init__(self, response, record):
        self.record = record
        self.response = (b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: '
                         + str(len(response)).encode() + b'\r\nConnection: close\r\n\r\n' + response)

    def read(self, max_bytes, timeout=None):
        part, self.response = self.response[:max_bytes], self.response[max_bytes:]
        return part

    def write(self, buffer, timeout=None):
        self.record['http'] += bytes(buffer)

    def close(self):
        self.record['closed'] = True

    def get_extra_info(self, info):
        return False if info == 'is_readable' else None


class MemoryBackend(httpcore.NetworkBackend):
    def __init__(self, response, record):
        self.response, self.record = response, record

    def connect_tcp(self, host, port, **kwargs):
        self.record['connections'].append([host, port])
        return MemoryStream(self.response, self.record)


class AsyncMemoryStream(MemoryStream, httpcore.AsyncNetworkStream):
    async def read(self, max_bytes, timeout=None):
        return super().read(max_bytes, timeout)

    async def write(self, buffer, timeout=None):
        super().write(buffer, timeout)

    async def aclose(self):
        super().close()


class AsyncMemoryBackend(httpcore.AsyncNetworkBackend):
    def __init__(self, response, record):
        self.response, self.record = response, record

    async def connect_tcp(self, host, port, **kwargs):
        self.record['connections'].append([host, port])
        return AsyncMemoryStream(self.response, self.record)


@pytest.fixture
def consumer(monkeypatch, tmp_path):
    from agent import auxiliary_client as aux, qualified_local_helper as helper
    from agent import title_generator as title
    from hermes_cli import profile_describer as profile
    from hermes_constants import get_hermes_home
    home = Path(get_hermes_home())
    home.mkdir(parents=True, exist_ok=True)
    config = {'auxiliary': {task: {'provider': 'llama.cpp', 'model': 'heretic',
              'base_url': 'http://127.0.0.1:8080', 'fallback_enabled': False,
              'local_helper_caps': gate.load_cases()['caps'], 'max_concurrency': 1}
              for task in ('title_generation', 'profile_describer', 'local_helper')}}
    (home / 'config.yaml').write_text(json.dumps(config))
    # Ordinary discovery/credentials/fallback must never be reached by these
    # consumers; real config resolution, caller shaping, observers and decode run.
    hits = []
    monkeypatch.setattr(aux, 'forbidden_calls', hits, raising=False)
    def guard(name):
        def forbidden(*args, **kwargs):
            hits.append(name)
            raise AssertionError('premature ordinary provider/credential/fallback dispatch')
        setattr(forbidden, '_ordinary_guard', True)
        return forbidden
    for name in ('_call_llm_impl', '_async_call_llm_impl', '_resolve_call_client',
                 '_get_cached_client', '_resolve_auto_route', '_scoped_key_env',
                 '_relay_sync_completion', '_relay_async_completion', '_relay_sync_stream'):
        # Missing seams are a broken proof, not a reason to skip a guard.
        assert callable(getattr(aux, name)), name
        monkeypatch.setattr(aux, name, guard(name))
    spec = importlib.util.spec_from_file_location('actual_local_helper_cli', ROOT / 'scripts/local_helper.py')
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    return aux, helper, title, profile, cli, home, config


def invoke(consumer, case, monkeypatch):
    aux, helper, title, profile, cli, home, _ = consumer
    if case['role'] == 'title_generation':
        return title.generate_title(case['messages'][1]['content'])
    if case['role'] == 'profile_describer':
        lines = case['messages'][1]['content'].splitlines()
        name = lines[0].removeprefix('Profile name: ')
        path = home / 'profiles' / name
        path.mkdir(parents=True, exist_ok=True)
        (path / 'profile.yaml').write_text('{}')
        for line in lines:
            if line.startswith('  - '):
                target = path / 'skills' / line[4:] / 'SKILL.md'
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text('---\nname: offline\ndescription: offline\n---\n')
        return profile.describe_profile(name)
    monkeypatch.setattr(sys, 'stdin', io.StringIO(case['messages'][1]['content']))
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return cli.main(['--instruction', case['messages'][0]['content']])


def capture(consumer, case, monkeypatch, *, asynchronous=False):
    _, helper, *_ = consumer
    record = {'http': b'', 'connections': [], 'closed': False, 'calls': []}
    prepare = helper.prepare_local_call
    def observed_prepare(*args, **kwargs):
        call = prepare(*args, **kwargs)
        if call is not None:
            record['calls'].append({'task': call.task, 'provider': call.provider, 'model': call.model,
                'url': call.url, 'timeout': call.timeout, 'max_tokens': call.max_tokens,
                'max_response_bytes': call.max_response_bytes, 'concurrency': call.concurrency,
                'payload_hex': call.payload.hex(), 'title_json': call.title_json})
        return call
    monkeypatch.setattr(helper, 'prepare_local_call', observed_prepare)
    monkeypatch.setattr(helper, '_DeadlineBackend', lambda call, deadline: MemoryBackend(completion(case), record))
    pool = httpcore.AsyncConnectionPool
    monkeypatch.setattr(httpcore, 'AsyncConnectionPool', lambda **kw: pool(
        **kw, network_backend=AsyncMemoryBackend(completion(case), record)))
    aux = consumer[0]
    try:
        if asynchronous:
            # Keep the real public export and its local-policy branch running.
            result = asyncio.run(aux.async_call_llm(task='local_helper', messages=case['messages']))
        else:
            result = invoke(consumer, case, monkeypatch)
    finally:
        # Consumer catches cannot turn a swallowed sentinel into a valid refusal.
        assert not aux.forbidden_calls, f'ordinary provider dispatch reached: {aux.forbidden_calls}'
    record['http_hex'] = record.pop('http').hex()
    record['result'] = str(result)
    record['forbidden_hit'] = bool(aux.forbidden_calls)
    return record


def persist(label, value):
    dest = ROOT / 'offline-harness/observations'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (label + '.json')).write_text(json.dumps(value, indent=2) + '\n')


def test_guards_cover_real_ordinary_dispatch(consumer):
    aux = consumer[0]
    for name in ('_call_llm_impl', '_async_call_llm_impl', '_resolve_call_client',
                 '_get_cached_client', '_resolve_auto_route', '_scoped_key_env',
                 '_relay_sync_completion', '_relay_async_completion', '_relay_sync_stream'):
        assert getattr(getattr(aux, name), '_ordinary_guard', False), name
    assert aux.call_llm.__module__ == 'agent.auxiliary_client'
    assert aux.async_call_llm.__module__ == 'agent.auxiliary_client'
    assert aux._get_auxiliary_task_config.__module__ == 'agent.auxiliary_task_config'


@pytest.mark.parametrize('role', ['title_generation', 'profile_describer', 'extraction', 'drafting'])
def test_detector_rejects_swallowed_ordinary_dispatch(consumer, monkeypatch, role):
    aux, helper, *_ = consumer
    case = next(c for c in gate.load_cases()['cases'] if c['role'] == role)
    def inject_ordinary_dispatch(*args, **kwargs):
        return aux._get_cached_client('offline-forbidden-provider')
    monkeypatch.setattr(helper, 'prepare_local_call', inject_ordinary_dispatch)
    with pytest.raises(AssertionError, match='ordinary provider dispatch reached'):
        capture(consumer, case, monkeypatch)
    assert aux.forbidden_calls == ['_get_cached_client']


def test_async_detector_rejects_ordinary_dispatch(consumer, monkeypatch):
    aux, helper, *_ = consumer
    case = next(c for c in gate.load_cases()['cases'] if c['role'] == 'extraction')
    def inject_ordinary_dispatch(*args, **kwargs):
        return aux._scoped_key_env('OFFLINE_FORBIDDEN_KEY')
    monkeypatch.setattr(helper, 'prepare_local_call', inject_ordinary_dispatch)
    with pytest.raises(AssertionError, match='ordinary provider dispatch reached'):
        capture(consumer, case, monkeypatch, asynchronous=True)
    assert aux.forbidden_calls == ['_scoped_key_env']


def test_public_consumers_serialize_all_role_cases(consumer, monkeypatch):
    contract = gate.load_cases()
    comparisons = []
    for case in contract['cases']:
        with monkeypatch.context() as patch:
            record = capture(consumer, case, patch)
        http = bytes.fromhex(record['http_hex'])
        headers, payload = http.split(b'\r\n\r\n', 1)
        matches = payload == gate.wire_payload('heretic', case)
        comparisons.append({'id': case['id'], 'matches': matches, **record,
                            'expected_payload_hex': gate.wire_payload('heretic', case).hex()})
        assert record['connections'] == [['127.0.0.1', 8080]]
        assert record['closed'] is True
        assert headers.startswith(b'POST /v1/chat/completions HTTP/1.1\r\n')
        for line in (b'Content-Type: application/json', b'Accept: application/json',
                     b'Accept-Encoding: identity', b'Connection: close', b'Host: 127.0.0.1:8080',
                     b'Content-Length: ' + str(len(payload)).encode()):
            assert line in headers.split(b'\r\n')
        assert b'Authorization' not in headers
        call = record['calls'][0]
        assert call['timeout'] == 15 and call['max_response_bytes'] == 65536
        assert call['max_tokens'] == case['max_tokens'] and call['concurrency'] == 1
        assert len(json.loads(payload)['messages'][1]['content']) <= contract['caps']['max_input_chars']
    origins = {name: {'path': str(Path(module.__file__).resolve()),
               'sha256': hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()}
               for name, module in sys.modules.items() if getattr(module, '__file__', None)
               and Path(module.__file__).resolve().is_relative_to(ROOT)
               and Path(module.__file__).suffix == '.py'}
    origins['actual_local_helper_cli'] = {
        'path': str(Path(consumer[4].__file__).resolve()),
        'sha256': hashlib.sha256(Path(consumer[4].__file__).read_bytes()).hexdigest()}
    assert Path(origins['actual_local_helper_cli']['path']).is_relative_to(ROOT)
    persist('actual-wire', {'contract_sha256': hashlib.sha256(gate.CASES.read_bytes()).hexdigest(),
            'comparisons': comparisons, 'origins': origins, 'model_qualification': False})
    assert all(c['matches'] for c in comparisons), [c['id'] for c in comparisons if not c['matches']]
    assert set(runtime.caller_contract(ROOT)) == set(contract['caller_sources'])


@pytest.mark.parametrize('role', ['title_generation', 'profile_describer', 'extraction', 'drafting'])
@pytest.mark.parametrize('bad', ['policy-shape', 'provider', 'model', 'endpoint', 'tokens', 'input', 'deadline', 'wire'])
def test_public_consumers_refuse_before_transport(consumer, monkeypatch, role, bad):
    case = next(c for c in gate.load_cases()['cases'] if c['role'] == role)
    task = role if role in ('title_generation', 'profile_describer') else 'local_helper'
    config = consumer[-1]
    policy = config['auxiliary'][task]
    if bad == 'policy-shape':
        config['auxiliary'][task] = []
    elif bad == 'provider':
        policy['provider'] = 'openai'
    elif bad == 'model':
        policy['model'] = 'auto'
    elif bad == 'endpoint':
        policy['base_url'] = 'https://example.invalid'
    elif bad in ('tokens', 'input', 'deadline'):
        key, value = {'tokens': ('max_tokens', 0), 'input': ('max_input_chars', 1),
                      'deadline': ('timeout', 0)}[bad]
        policy['local_helper_caps'][key] = value
    else:
        policy['extra_body'] = {'tools': []}
    (consumer[-2] / 'config.yaml').write_text(json.dumps(config))
    record = capture(consumer, case, monkeypatch)
    assert record['connections'] == [] and record['http_hex'] == '' and record['calls'] == []
    assert record['result'] == 'None' if role == 'title_generation' else (
        'ok=False' in record['result'] if role == 'profile_describer' else record['result'] == '1')


def test_async_public_helper_serializes_same_bounded_wire(consumer, monkeypatch):
    case = next(c for c in gate.load_cases()['cases'] if c['role'] == 'extraction')
    record = capture(consumer, case, monkeypatch, asynchronous=True)
    assert bytes.fromhex(record['http_hex']).split(b'\r\n\r\n', 1)[1] == gate.wire_payload('heretic', case)
    assert record['closed'] is True and len(record['connections']) == 1
    assert len(record['calls']) == 1
    call = record['calls'][0]
    assert call['timeout'] == 15 and call['max_response_bytes'] == 65536
    assert call['max_tokens'] == case['max_tokens'] and call['concurrency'] == 1
    persist('actual-async-wire', record)


@pytest.mark.parametrize('mutation', ['stale-v1', 'stale-v2', 'identity', 'waiver', 'source', 'case', 'late-source', 'late-case'])
def test_actual_sender_gate_receipts_fail_closed(consumer, monkeypatch, tmp_path, mutation):
    """Actual caller success feeds the gate; changed inputs revoke receipt eligibility."""
    import shutil
    import time
    from types import SimpleNamespace
    from qualification_cache import Store
    caller_root = tmp_path / 'caller-identity'
    for relative in gate.load_cases()['caller_sources']:
        target = caller_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, target)
    case_path = tmp_path / gate.CASES.name
    shutil.copy2(gate.CASES, case_path)
    monkeypatch.setattr(gate, 'CASES', case_path)
    identity = runtime.caller_contract(caller_root)
    policy = SimpleNamespace(WAIVED_CONFLICTS=set(), QUALIFICATION_BLOCKING_REASONS={'kernel-build'},
                             MIN_AVAILABLE=32 << 30, conflicts=lambda: [], mem_available=lambda: 32 << 30)
    contract = {'schema': 'hermes-role-admission/1', 'model': 'heretic',
                'endpoint': 'http://127.0.0.1:8080', 'hermes_source': str(caller_root),
                'idle_clients': True, 'expires_at': int(time.time()) + 100,
                'expected_identity': identity, 'case_sha256': hashlib.sha256(case_path.read_bytes()).hexdigest()}
    contract_path = tmp_path / 'admission.json'
    def write_contract():
        contract_path.write_text(json.dumps(contract))
        return hashlib.sha256(contract_path.read_bytes()).hexdigest()
    contract_sha = write_contract()
    # Prove the unmutated fixture is admitted before testing its revocation.
    gate.read_contract(contract_path, contract_sha, 'heretic')
    store = Store(tmp_path / 'receipts')
    sends = []
    def mutate_inputs():
        if mutation.endswith('source'):
            # Newly bound dependency in a separate provenance-only fixture,
            # never a primary, accepted source, or imported helper edit.
            with (caller_root / 'hermes_cli/config_read_errors.py').open('a') as handle:
                handle.write('\n# offline identity mutation\n')
        else:
            value = json.loads(case_path.read_bytes())
            value['revision_reason'] += '; offline case mutation'
            case_path.write_text(json.dumps(value))
    def send(payload):
        case = next(c for c in gate.load_cases()['cases'] if gate.wire_payload('heretic', c) == payload)
        with monkeypatch.context() as patch:
            record = capture(consumer, case, patch)
        assert bytes.fromhex(record['http_hex']).split(b'\r\n\r\n', 1)[1] == payload
        sends.append(record)
        if mutation.startswith('late-') and len(sends) == 1:
            mutate_inputs()
        return completion(case)
    def qualify():
        with gate.owned_lock(tmp_path / 'canonical.lock') as lease:
            return gate.qualify('heretic', contract_path, contract_sha, lease=lease, store=store,
                observe=lambda: runtime.caller_contract(caller_root), send=send,
                admit=lambda: gate.host_blockers(policy))
    if mutation in ('stale-v1', 'stale-v2'):
        stale = GATE / f'hermes-role-cases-{mutation.removeprefix("stale-")}.json'
        contract['case_sha256'] = hashlib.sha256(stale.read_bytes()).hexdigest()
        contract_sha = write_contract()
    elif mutation == 'identity':
        contract['expected_identity'] = {'wrong-serving-identity': True}
        contract_sha = write_contract()
    elif mutation == 'waiver':
        policy.WAIVED_CONFLICTS.add('kernel-build')
    elif not mutation.startswith('late-'):
        first = qualify()
        assert first['pass'] is True and len(sends) == 12, first
        cached = qualify()
        assert cached['pass'] is True and cached['qualification_reused'] is True and len(sends) == 12
        sends.clear()
        mutate_inputs()
    result = qualify()
    assert result['pass'] is False and result.get('qualification_reused') is not True
    assert result['outcome'] == ('inconclusive' if mutation.startswith('late-') else 'blocked')
    assert len(sends) == (1 if mutation.startswith('late-') else 0)
    if mutation.startswith('late-'):
        durable = json.loads(store.path(gate.RECEIPT_GATE, 'heretic').read_bytes())
        assert durable['result']['pass'] is False
    persist('gate-' + mutation, {'result': result, 'transport_count': len(sends),
                                'actual_caller_capture_count': len(sends), 'model_qualification': False})
