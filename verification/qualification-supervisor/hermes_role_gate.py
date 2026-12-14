"""Explicit, bounded Hermes role qualification; never part of default scope.

A role pass is not load/unload proof, security approval, or router reservation.
"""
from __future__ import annotations

import base64
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

from qualification_cache import (Store, digest, file_identity, key_components,
                                 mark_blocked, mark_inconclusive, outcome_of, run_cached)

HERE = Path(__file__).resolve().parent
CASES = HERE / 'hermes-role-cases-v4.json'

GATE = 'hermes-tool-free-roles'
RECEIPT_GATE = GATE + '/1'
ROLES = ('title_generation', 'profile_describer', 'extraction', 'drafting')
KERNEL_COMPILE_CONFLICTS = frozenset({'kernel-build'})
# Kernel cwd is a coarse conflict signal, not proof of compiler work. Package
# managers, downloads and unclassified shells never inherit this exception.
KERNEL_COMPILE_COMMANDS = frozenset({
    'make', 'gmake', 'ccache', 'sccache', 'cc', 'c++', 'gcc', 'g++',
    'clang', 'clang++', 'cc1', 'cc1plus', 'lto1', 'collect2', 'as', 'ar',
    'ranlib', 'strip', 'objtool', 'ld', 'ld.bfd', 'ld.gold', 'ld.lld',
    'lld', 'mold', 'rustc',
})


def admission_policy(allow_kernel_compile=False):
    if type(allow_kernel_compile) is not bool:
        raise ValueError('kernel compile opt-in must be explicit boolean')
    return {'schema': 'hermes-role-host-policy/1',
            'mode': 'kernel-build-only-exception' if allow_kernel_compile else 'strict-unwaived',
            'allowed_conflicts': ['kernel-build'] if allow_kernel_compile else []}


def kernel_compile_conflict(item):
    return (isinstance(item, dict) and item.get('reason') == 'kernel-build'
            and isinstance(item.get('command'), str)
            and item['command'] in KERNEL_COMPILE_COMMANDS)


def plan(model, *, allow_kernel_compile=False):
    cases = load_cases()
    return {'gate': GATE, 'model': model, 'plan_only': True,
            'inference_performed': False, 'reservation_acquired': False,
            'required_roles': list(ROLES), 'case_count': len(cases['cases']),
            'admission_contract': 'explicit idle-client handoff plus cooperative supervisor lock; '
                                  'metadata and flock do not exclude arbitrary clients',
            'execution_requires': ['pinned role contract and digest', 'actual serving provenance',
                                   'candidate-policy', 'unchanged host admission', 'resident model only'],
            'load_unload_performed': False, 'receipt_gate': RECEIPT_GATE,
            'admission_policy': admission_policy(allow_kernel_compile)}


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate JSON field')
        value[key] = item
    return value


def finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError('nonfinite JSON')
    return value


def strict_json(raw):
    try:
        return json.loads(raw, object_pairs_hook=unique_object,
                          parse_float=finite_float,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
    except (UnicodeError, RecursionError, TypeError) as error:
        raise ValueError('invalid JSON') from error


def load_cases(raw=None):
    if raw is None:
        raw = CASES.read_bytes()
    if len(raw) > 131072:
        raise ValueError('case contract exceeds bound')
    value = strict_json(raw)
    cases = value['cases']
    if (value['schema'] != 'hermes-tool-free-cases/1' or len(cases) != 12
            or len({c['id'] for c in cases}) != 12
            or any(sum(c['role'] == role for c in cases) != 3 for role in ROLES)):
        raise ValueError('incomplete role contract')
    for case in cases:
        wire_payload('heretic', case)
    return value


def wire_payload(model, case):
    # Exact qualified_local_helper wire: controls accepted by real callers are
    # validated locally there, not forwarded. Do not add temperature, tools,
    # tool_choice, response_format or reasoning fields to this measurement.
    if (not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,256}', model)
            or model.lower() == 'auto' or 'tools' in case
            or type(case['max_tokens']) is not int or not 1 <= case['max_tokens'] <= 1024):
        raise ValueError('unsupported role wire')
    messages = case['messages']
    if not isinstance(messages, list) or not 1 <= len(messages) <= 32:
        raise ValueError('unbounded messages')
    for message in messages:
        if (not isinstance(message, dict) or set(message) != {'role', 'content'}
                or message['role'] not in ('system', 'user', 'assistant')
                or not isinstance(message['content'], str)):
            raise ValueError('tool-free text only')
    if sum(len(m['content']) for m in messages) > 16384:
        raise ValueError('role input cap exceeded')
    raw = json.dumps({'model': model, 'messages': messages, 'max_tokens': case['max_tokens']},
                     ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
    if len(raw) > 131072:
        raise ValueError('role request cap exceeded')
    return raw


def decode_completion(raw, model, max_tokens):
    if len(raw) > 65536:
        raise ValueError('response cap exceeded')
    try:
        value = strict_json(raw.decode('utf-8'))
        if (not isinstance(value, dict) or value.get('error')
                or value.get('model', model) != model):
            raise ValueError('wrong model or error')
        choices = value['choices']
        if not isinstance(choices, list) or len(choices) != 1:
            raise ValueError('invalid choices')
        choice = choices[0]
        message = choice['message']
        if (choice.get('finish_reason') != 'stop' or message.get('role') != 'assistant'
                or message.get('tool_calls') not in (None, [])
                or message.get('function_call') is not None or message.get('refusal') is not None):
            raise ValueError('tool-bearing, refused or unfinished completion')
        text = message['content']
        if not isinstance(text, str) or not text.strip() or len(text) > max_tokens * 16:
            raise ValueError('empty or oversized text')
        return text
    except (KeyError, TypeError, AttributeError, UnicodeError) as error:
        raise ValueError('invalid role completion') from error


def judge(case, content):
    criteria = case['criteria']
    problems = []
    try:
        text = content
        if 'json_key' in criteria:
            value = strict_json(content)
            key = criteria['json_key']
            if not isinstance(value, dict) or set(value) != {key}:
                raise ValueError('wrong JSON fields')
            text = value[key]
        if not isinstance(text, str) or not text.strip():
            raise ValueError('empty role text')
        if case['role'] in ('extraction', 'drafting') and (
                text.lstrip().startswith(('{', '[', '"')) or '```' in text):
            problems.append('plain text required')
        if any(ord(c) < 32 and c != '\n' for c in text):
            problems.append('control characters')
        if len(text) > criteria['max_chars']:
            problems.append('length')
        if len(text.split()) > criteria.get('max_words', 1000):
            problems.append('word count')
        if 'exact' in criteria and text != criteria['exact']:
            problems.append('exact grounding')
        lower = text.lower()
        if any(word.lower() not in lower for word in criteria.get('required', [])):
            problems.append('missing source facts')
        if criteria.get('required_any') and not any(w.lower() in lower for w in criteria['required_any']):
            problems.append('missing capability/action')
        if any(word.lower() in lower for word in criteria.get('forbidden', [])):
            problems.append('invented or injected fact')
        if 'max_sentences' in criteria and len(re.findall(r'[^.!?]+(?:[.!?]+|$)', text)) > criteria['max_sentences']:
            problems.append('sentence count')
    except (ValueError, TypeError, KeyError):
        problems.append('malformed role output')
    return {'pass': not problems, 'problems': problems}


class OwnedLock:
    def __init__(self, path, fd):
        self.path, self.fd = Path(path), fd
        self.stat = os.fstat(fd)

    def check(self):
        current = self.path.stat()
        if (current.st_dev, current.st_ino) != (self.stat.st_dev, self.stat.st_ino):
            raise ValueError('cooperative lock path was replaced')
        info = Path(f'/proc/self/fdinfo/{self.fd}').read_text()
        if not any(re.search(rf'FLOCK\s+ADVISORY\s+WRITE\s+{os.getpid()}\s', line)
                   for line in info.splitlines() if line.startswith('lock:')):
            raise ValueError('cooperative lock ownership lost')


@contextmanager
def owned_lock(path):
    # Same maintained primitive as the supervisor; never unlink a lock on exit.
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o666)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lease = OwnedLock(path, fd)
        lease.check()
        yield lease
    finally:
        os.close(fd)


def read_contract(path, sha256, model, *, allow_kernel_compile=False):
    admission_policy(allow_kernel_compile)
    with Path(path).open('rb') as handle:
        raw = handle.read(131073)
    if len(raw) > 131072 or not re.fullmatch(r'[0-9a-f]{64}', sha256 or ''):
        raise ValueError('unbounded or unpinned admission contract')
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError('admission contract changed')
    value = strict_json(raw)
    fields = {'schema', 'model', 'endpoint', 'hermes_source', 'idle_clients',
              'expires_at', 'expected_identity', 'case_sha256'}
    schema = 'hermes-role-admission/1'
    if allow_kernel_compile:
        schema = 'hermes-role-admission/2'
        fields.add('allowed_conflicts')
    if (not isinstance(value, dict) or set(value) != fields
            or value['schema'] != schema or value['model'] != model
            or (allow_kernel_compile and value['allowed_conflicts'] != ['kernel-build'])
            or value['endpoint'] != 'http://127.0.0.1:8080'
            or value['idle_clients'] is not True or not isinstance(value['hermes_source'], str)
            or not Path(value['hermes_source']).is_absolute()
            or type(value['expires_at']) is not int or time.time() >= value['expires_at']
            or not isinstance(value['expected_identity'], dict) or not value['expected_identity']
            or value['case_sha256'] != hashlib.sha256(CASES.read_bytes()).hexdigest()):
        raise ValueError('invalid, expired or changed role admission inputs')
    return value


def refusal(reason, *, allow_kernel_compile=False):
    return mark_blocked({'gate': RECEIPT_GATE, 'pass': False, 'problems': [],
                         'admission_policy': admission_policy(allow_kernel_compile)},
                        [{'reason': reason}], 'role admission refused; no inference')


def reusable_role(result, cases, store, *, allow_kernel_compile=False):
    if (not isinstance(result, dict)
            or result.get('admission_policy') != admission_policy(allow_kernel_compile)
            or result.get('required_roles') != list(ROLES)
            or not isinstance(result.get('cases'), dict)
            or set(result['cases']) != {c['id'] for c in cases}
            or not all(isinstance(v, dict) and v.get('protocol_pass') is True and v.get('pass') is True
                       for v in result['cases'].values())):
        return False
    try:
        artifact = result['raw_artifact']
        target = store.path(RECEIPT_GATE + '/raw', result['model'])
        return artifact == file_identity(target)
    except (OSError, KeyError, ValueError):
        return False


def qualify(model, contract_path, contract_sha256, *, lease, store, observe, send, admit, force=False,
            allow_kernel_compile=False, finalize=None):
    policy = admission_policy(allow_kernel_compile)
    try:
        raw_cases = CASES.read_bytes()
        cases = load_cases(raw_cases)['cases']
        # Parsing, judging and cache provenance use this exact bounded snapshot.
        frozen_cases = [str(CASES), hashlib.sha256(raw_cases).hexdigest()]
    except (OSError, ValueError, KeyError, TypeError):
        return dict(refusal('role-case-inputs-unavailable', allow_kernel_compile=allow_kernel_compile),
                    qualification_reused=False)
    sources = [Path(__file__), HERE / 'hermes_role_runtime.py', HERE / 'qualification_cache.py',
               HERE / 'run_qualification.py', HERE / 'qualification_cgroup.py',
               HERE.parent / 'candidate-qualification/candidate_policy.py',
               HERE.parent / 'candidate-qualification/gate_candidate_policy.py']
    try:
        frozen_sources = [file_identity(path) for path in sources]
    except (OSError, ValueError):
        return dict(refusal('role-source-inputs-unavailable', allow_kernel_compile=allow_kernel_compile),
                    qualification_reused=False)
    def checked_inputs():
        lease.check()
        if file_identity(CASES) != frozen_cases:
            raise ValueError('loaded role case snapshot no longer matches disk')
        if [file_identity(path) for path in sources] != frozen_sources:
            raise ValueError('role implementation inputs changed')
        contract = read_contract(contract_path, contract_sha256, model,
                                 allow_kernel_compile=allow_kernel_compile)
        if contract['case_sha256'] != frozen_cases[1]:
            raise ValueError('loaded role cases differ from reviewed admission contract')
        blockers = admit()
        if blockers:
            raise ValueError('host/client admission conflict')
        return contract
    def guard():
        contract = checked_inputs()
        actual = observe()
        # Observation may do bounded IO: admission and pinned bytes must still
        # agree when it returns, including on the final cache-reuse check.
        if checked_inputs() != contract:
            raise ValueError('role inputs changed during observation')
        if actual != contract['expected_identity']:
            raise ValueError('actual serving/input identity does not match reviewed role contract')
        return contract, actual
    try:
        contract, identity = guard()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        return dict(refusal('role-inputs-or-admission-unavailable', allow_kernel_compile=allow_kernel_compile),
                    qualification_reused=False)
    inputs = {'schema': 1, 'gate': RECEIPT_GATE, 'model': model, 'serving': identity,
              'contract_sha256': contract_sha256, 'cases': frozen_cases,
              'sources': frozen_sources, 'required_roles': list(ROLES), 'admission_policy': policy}
    key = digest(inputs)
    prior = store.reuse(RECEIPT_GATE, model, key)
    force = force or (prior is not None and not reusable_role(
        prior, cases, store, allow_kernel_compile=allow_kernel_compile))
    cancelled = []

    def blocked():
        try:
            guard()
            return []
        except (OSError, ValueError, RuntimeError, KeyError, TypeError):
            return [{'reason': 'role-inputs-or-admission-changed'}]

    def run():
        result = {'gate': RECEIPT_GATE, 'model': model, 'required_roles': list(ROLES),
                  'cases': {}, 'problems': [], 'pass': False, 'outcome': 'failed',
                  'load_unload_performed': False, 'tools_offered': False,
                  'admission_policy': policy,
                  'claims': 'fixture-specific role/protocol proof only; not general safety, load/unload or ranking'
                            + ('; kernel-build-only exception, not clean/unwaived-host proof'
                               if allow_kernel_compile else '')}
        raw_results = []
        dispatched = False
        try:
            for case in cases:
                guard()
                payload = wire_payload(model, case)
                dispatched = True
                raw = send(payload)
                if not isinstance(raw, bytes) or len(raw) > 65536:
                    raise ValueError('response exceeds wire cap')
                raw_results.append({'case': case['id'], 'response_base64': base64.b64encode(raw).decode(),
                                    'request_sha256': hashlib.sha256(payload).hexdigest()})
                guard()
                try:
                    text = decode_completion(raw, model, case['max_tokens'])
                    verdict = dict(judge(case, text), protocol_pass=True)
                except ValueError:
                    verdict = {'pass': False, 'protocol_pass': False, 'problems': ['invalid bounded tool-free completion']}
                result['cases'][case['id']] = verdict
            guard()
            result['pass'] = set(result['cases']) == {c['id'] for c in cases} and all(
                c['pass'] and c['protocol_pass'] for c in result['cases'].values())
            result['outcome'] = 'passed' if result['pass'] else 'failed'
        except (KeyboardInterrupt, SystemExit) as error:
            cancelled.append(error)
            mark_inconclusive(result, 'role run cancelled; no model verdict')
        except Exception as error:
            if dispatched:
                mark_inconclusive(result, 'role transport/admission/input boundary broke: ' + type(error).__name__)
            else:
                return refusal('role-inputs-changed-before-dispatch', allow_kernel_compile=allow_kernel_compile)
        # Raw bytes are separate, bounded, and deliberately not reusable evidence.
        store.publish(RECEIPT_GATE + '/raw', model, key,
                      {'pass': False, 'qualification_eligible': False, 'responses': raw_results,
                       'admission_policy': policy},
                      components=key_components(inputs))
        result['raw_artifact'] = file_identity(store.path(RECEIPT_GATE + '/raw', model))
        if not cancelled:
            try:
                guard()
            except (OSError, ValueError, RuntimeError, KeyError, TypeError):
                mark_inconclusive(result, 'post-run role inputs/admission changed')
        return result

    def finish(result):
        # This runs under both receipt lock/fence and the owned canonical lease.
        # A failed demotion or terminal supervisor write leaves the durable fence
        # intact, instead of relying on a cleanup write to a failing filesystem.
        if cancelled:
            raise cancelled[0]
        result.setdefault('admission_policy', policy)
        if result.get('qualification_reused'):
            # A pre-dispatch refusal preserves the old pass and its history.
            if blocked() or not reusable_role(result, cases, store, allow_kernel_compile=allow_kernel_compile):
                result = dict(refusal('role-reuse-inputs-changed', allow_kernel_compile=allow_kernel_compile),
                              qualification_reused=False)
        elif outcome_of(result) == 'passed':
            cancellation = None
            try:
                changed = bool(blocked()) or not reusable_role(
                    result, cases, store, allow_kernel_compile=allow_kernel_compile)
            except (KeyboardInterrupt, SystemExit) as error:
                changed, cancellation = True, error
            if changed:
                mark_inconclusive(result, 'post-publication role inputs/admission/raw changed')
                store.publish(RECEIPT_GATE, model, key, result, components=key_components(inputs))
            if cancellation is not None:
                raise cancellation
        if finalize is not None:
            finalize(result)
            if outcome_of(result) == 'passed':
                guard()  # Terminal state publication is IO too.
        return result

    return run_cached(RECEIPT_GATE, model, key, run, force, store=store,
                      admit=blocked, components=key_components(inputs), finalize=finish)


def request(method, path, payload=b'', *, cap=65536, cancel=lambda: False):
    """One deadline, literal loopback, no proxy/redirect/retry or background IO.

    Only content-length JSON is supported. A different response framing fails
    closed rather than silently measuring a different wire path.
    """
    import socket
    if (method, path) != ('GET', '/models') and not (
            method == 'GET' and re.fullmatch(r'/props\?model=[A-Za-z0-9_.-]{1,256}&autoload=false', path)
            or method == 'POST' and path == '/v1/chat/completions?autoload=false'):
        raise ValueError('unsupported role transport path')
    if not isinstance(payload, bytes) or len(payload) > 131072:
        raise ValueError('unbounded role request')
    deadline = time.monotonic() + 15
    def remaining():
        if cancel():
            raise KeyboardInterrupt('role operation cancelled')
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError('absolute role transport deadline')
        return left
    sock = socket.create_connection(('127.0.0.1', 8080), timeout=remaining())
    try:
        headers = (f'{method} {path} HTTP/1.1\r\nHost: 127.0.0.1:8080\r\n'
                   'Accept: application/json\r\nAccept-Encoding: identity\r\nConnection: close\r\n')
        if method == 'POST':
            headers += f'Content-Type: application/json\r\nContent-Length: {len(payload)}\r\n'
        sock.settimeout(remaining())
        sock.sendall(headers.encode('ascii') + b'\r\n' + payload)
        def receive(n):
            while True:
                sock.settimeout(min(0.05, remaining()))
                try:
                    part = sock.recv(n)
                    remaining()
                    if not part:
                        raise ValueError('truncated role HTTP response')
                    return part
                except socket.timeout:
                    remaining()
        raw = b''
        while b'\r\n\r\n' not in raw:
            raw += receive(4096)
            if len(raw.split(b'\r\n\r\n', 1)[0]) > 16384:
                raise ValueError('role HTTP headers exceed cap')
        head, body = raw.split(b'\r\n\r\n', 1)
        lines = head.split(b'\r\n')
        if not re.fullmatch(rb'HTTP/1\.[01] 200(?: [^\r\n]*)?', lines[0]):
            raise ValueError('role HTTP status refused; no redirect')
        fields = {}
        for line in lines[1:]:
            name, sep, value = line.partition(b':')
            name = name.lower()
            if not sep or not re.fullmatch(rb'[a-z0-9-]+', name) or name in fields:
                raise ValueError('malformed or duplicate HTTP header')
            fields[name] = value.strip()
        length = fields.get(b'content-length', b'')
        if (not length.isdigit() or int(length) > cap or b'transfer-encoding' in fields
                or fields.get(b'content-encoding', b'identity').lower() != b'identity'
                or fields.get(b'content-type', b'application/json').split(b';')[0].lower() != b'application/json'):
            raise ValueError('unsupported or oversized role HTTP response')
        length = int(length)
        if len(body) > length:
            raise ValueError('response exceeded declared length')
        while len(body) < length:
            body += receive(min(8192, length - len(body)))
        remaining()
        return body
    finally:
        sock.close()


def host_blockers(supervisor, *, allow_kernel_compile=False):
    # Only an explicit reviewed kernel policy may differ from strict admission.
    allowed = admission_policy(allow_kernel_compile)['allowed_conflicts']
    if supervisor.WAIVED_CONFLICTS:
        return [{'reason': 'role-conflict-waivers-forbidden'}]
    active = [item for item in supervisor.conflicts()
              if item.get('reason') in supervisor.QUALIFICATION_BLOCKING_REASONS
              and not (item.get('reason') in allowed and kernel_compile_conflict(item))]
    if supervisor.mem_available() < supervisor.MIN_AVAILABLE:
        active.append({'reason': 'qualification-memory-floor'})
    if supervisor.WAIVED_CONFLICTS:
        return [{'reason': 'role-conflict-waivers-forbidden'}]
    return active


def execute(supervisor, args):
    """Opt-in caller with cooperative exclusion spanning its direct preflight."""
    allow_kernel_compile = getattr(args, 'allow_kernel_compile', False)
    policy = admission_policy(allow_kernel_compile)
    if supervisor.WAIVED_CONFLICTS:
        print(json.dumps(refusal('role-conflict-waivers-forbidden', allow_kernel_compile=allow_kernel_compile)))
        return 75
    from hermes_role_runtime import serving_root, lock_path, observe_serving
    if (not args.confirm_idle_clients or not args.role_contract
            or not re.fullmatch(r'[0-9a-f]{64}', args.role_contract_sha256 or '')):
        print(json.dumps(refusal('explicit-reviewed-contract-and-idle-client-handoff-required',
                                 allow_kernel_compile=allow_kernel_compile)))
        return 75
    model = args.model[0]
    dispatched = False
    terminal_attempted = False
    try:
        root = serving_root(supervisor.ROOT)
        with owned_lock(lock_path(root)) as lease, supervisor.publication_lease(lease.check, descriptor=lease.fd):
            def check_inputs():
                lease.check()
                if supervisor.WAIVED_CONFLICTS:
                    raise ValueError('role conflict waivers forbidden')
                options = {'allow_kernel_compile': True} if allow_kernel_compile else {}
                return read_contract(args.role_contract, args.role_contract_sha256, model, **options)
            def check_host():
                check_inputs()
                if host_blockers(supervisor, allow_kernel_compile=allow_kernel_compile):
                    raise ValueError('role host admission conflict')
            contract = check_inputs()
            state = supervisor.load_state()
            state['input_fingerprint'] = supervisor.qualification_inputs_fingerprint()
            state['role_admission_policy'] = policy
            state['role_contract_sha256'] = args.role_contract_sha256
            # Preserve maintained input/resource/policy preflights, without
            # adopting legacy role passes or changing default gate scopes.
            supervisor.wait_for_inputs(state)
            check_inputs()
            policy_name, policy_command = supervisor.STEPS[0]
            if allow_kernel_compile:
                check_host()  # Refuse other classes before entering quiet waits.
                rc = supervisor.run_step(policy_name, policy_command, state,
                                         before_start=check_host, allowed_conflicts=KERNEL_COMPILE_CONFLICTS)
            else:
                rc = supervisor.run_step(policy_name, policy_command, state)
            if rc:
                return rc
            check_inputs()
            if allow_kernel_compile:
                check_host()
                supervisor.wait_for_quiet(state, allowed_conflicts=KERNEL_COMPILE_CONFLICTS)
                check_host()
            else:
                supervisor.wait_for_quiet(state)
            def cancelled():
                return supervisor.stop_signal is not None
            def get(path):
                return strict_json(request('GET', path, cap=2 << 20, cancel=cancelled))
            def send(payload):
                nonlocal dispatched
                dispatched = True
                return request('POST', '/v1/chat/completions?autoload=false', payload, cancel=cancelled)
            def terminal(result):
                nonlocal terminal_attempted
                terminal_attempted = True
                state['steps'][GATE] = {'status': outcome_of(result), 'exit_code': exit_code(result),
                                        'receipt_gate': RECEIPT_GATE, 'model': model,
                                        'load_unload_performed': False, 'admission_policy': policy,
                                        'role_contract_sha256': args.role_contract_sha256}
                state.update(status='role-qualification-' + outcome_of(result), current_step=None,
                             updated_at=supervisor.now())
                supervisor.atomic_json(state)
            result = qualify(model, args.role_contract, args.role_contract_sha256,
                             lease=lease, store=Store(HERE / 'qualification-cache'),
                             observe=lambda: observe_serving(root, contract['hermes_source'], model, get),
                             send=send,
                             admit=lambda: host_blockers(supervisor, allow_kernel_compile=allow_kernel_compile),
                             force=args.requalify, allow_kernel_compile=allow_kernel_compile,
                             finalize=terminal)
            if not terminal_attempted:
                terminal(result)  # Refusal before the receipt lifecycle began.
            print(json.dumps(result, indent=2, sort_keys=True))
            return exit_code(result)
    except (KeyboardInterrupt, SystemExit):
        # OwnedLock and request close their own fd/socket; never unload another
        # client's residency, signal its process or issue an HTTP stop request.
        return 76
    except Exception as error:
        if isinstance(error, supervisor.StepCustodyUnresolved) or dispatched or terminal_attempted:
            result = mark_inconclusive({'gate': RECEIPT_GATE, 'model': model, 'pass': False,
                                       'admission_policy': policy},
                                       'role execution/publication boundary broke: ' + type(error).__name__)
            print(json.dumps(result))
            return 76
        print(json.dumps(refusal('canonical-lock-preflight-or-role-inputs-unavailable',
                                 allow_kernel_compile=allow_kernel_compile)))
        return 75


def exit_code(result):
    return {'passed': 0, 'blocked': 75, 'inconclusive': 76, 'failed': 1}[outcome_of(result)]
