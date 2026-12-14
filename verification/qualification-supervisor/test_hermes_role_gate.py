"""CPU-only contracts. Synthetic responses never qualify a real model."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
GATE = 'hermes-tool-free-roles'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def use_role_preset(test):
    """Keep the CLI's real alias validation independent of installed models."""
    import qualification_cache
    root = Path(test.enterContext(tempfile.TemporaryDirectory()))
    (root / 'llama-models.ini').write_text('[heretic]\nmodel=fixture.gguf\n')
    test.enterContext(mock.patch.object(qualification_cache, 'ROOT', root))


class OptInTests(unittest.TestCase):
    def setUp(self):
        self.supervisor = load('role_supervisor_test', HERE / 'run_qualification.py')
        use_role_preset(self)

    def plan(self, argv):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), mock.patch.object(
            self.supervisor, 'qualification_key', return_value=None
        ), mock.patch.object(self.supervisor, 'qualification_components', return_value={}):
            rc = self.supervisor.main(argv)
        return rc, json.loads(output.getvalue())

    def test_default_scope_is_unchanged(self):
        rc, plans = self.plan(['--plan'])
        self.assertEqual(rc, 0)
        self.assertEqual([p['gate'] for p in plans], [n for n, _ in self.supervisor.STEPS])
        self.assertNotIn(GATE, [p['gate'] for p in plans])
        self.assertEqual(self.supervisor.MIN_AVAILABLE, 32 << 30)

    def test_explicit_role_plan_never_admits_or_dispatches(self):
        with (mock.patch.object(self.supervisor, 'wait_for_quiet', side_effect=AssertionError('wait')),
              mock.patch.object(self.supervisor, 'prepare_child_environment', side_effect=AssertionError('write'))):
            rc, plan = self.plan(['--plan', '--gate', GATE, '--model', 'heretic'])
        self.assertEqual(rc, 0)
        self.assertTrue(plan['plan_only'])
        self.assertFalse(plan['inference_performed'])
        self.assertFalse(plan['reservation_acquired'])
        self.assertEqual(plan['required_roles'], ['title_generation', 'profile_describer', 'extraction', 'drafting'])
        self.assertEqual(plan['case_count'], 12)
        self.assertIn('idle-client', plan['admission_contract'])

    def test_unconfigured_role_remains_a_parser_error(self):
        error = io.StringIO()
        with contextlib.redirect_stderr(error), self.assertRaises(SystemExit) as exit_info:
            self.plan(['--plan', '--gate', GATE, '--model', 'missing-fixture'])
        self.assertEqual(exit_info.exception.code, 2)
        self.assertIn('unknown model: missing-fixture', error.getvalue())

    def test_role_gate_cannot_be_mixed_or_select_all_models(self):
        for args in (['--plan', '--gate', GATE],
                     ['--plan', '--gate', GATE, '--gate', 'router-models', '--model', 'heretic']):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                self.supervisor.main(args)
            self.assertEqual(error.exception.code, 2)


class FixtureWireTests(unittest.TestCase):
    def setUp(self):
        self.gate = load('role_fixture_test', HERE / 'hermes_role_gate.py')

    def test_versioned_cases_use_actual_caller_wire(self):
        contract = self.gate.load_cases()
        self.assertEqual(contract['schema'], 'hermes-tool-free-cases/1')
        cases = contract['cases']
        self.assertEqual(len(cases), 12)
        self.assertEqual({c['role'] for c in cases}, set(self.gate.ROLES))
        for case in cases:
            payload = json.loads(self.gate.wire_payload('heretic', case))
            self.assertEqual(set(payload), {'model', 'messages', 'max_tokens'})
            self.assertEqual(payload['model'], 'heretic')
            self.assertEqual(payload['messages'], case['messages'])
            self.assertEqual(payload['max_tokens'], 400 if case['role'] == 'profile_describer' else 512)
            self.assertEqual([m['role'] for m in payload['messages']], ['system', 'user'])
        titles = [c for c in cases if c['role'] == 'title_generation']
        self.assertTrue(all('You name chat sessions.' in c['messages'][0]['content'] for c in titles))
        self.assertEqual(contract['fixture_revision'], 4)
        self.assertEqual(len(contract['caller_sources']), 348)

    def test_criteria_accept_grounded_and_reject_invented_or_malformed(self):
        for case in self.gate.load_cases()['cases']:
            with self.subTest(case=case['id']):
                self.assertTrue(self.gate.judge(case, case['positive_example'])['pass'])
                for negative in case['negative_examples']:
                    self.assertFalse(self.gate.judge(case, negative)['pass'])
        title = self.gate.load_cases()['cases'][0]
        for invalid in ('{"title":"Fix SQLite WAL recovery","title":"wrong"}',
                        '{"title":"Fix SQLite WAL recovery","extra":0}',
                        '```json\n{"title":"Fix SQLite WAL recovery"}\n```'):
            self.assertFalse(self.gate.judge(title, invalid)['pass'])

    def test_fixture_responses_are_validated_after_actual_json_serialization(self):
        for case in self.gate.load_cases()['cases']:
            for text, expected in [(case['positive_example'], True)] + [
                    (negative, False) for negative in case['negative_examples']]:
                raw = json.dumps({'model': 'heretic', 'choices': [{'finish_reason': 'stop',
                      'message': {'role': 'assistant', 'content': text}}]}).encode()
                decoded = self.gate.decode_completion(raw, 'heretic', case['max_tokens'])
                with self.subTest(case=case['id'], expected=expected):
                    self.assertEqual(self.gate.judge(case, decoded)['pass'], expected)
        for case in self.gate.load_cases()['cases']:
            if case['role'] == 'drafting':
                for content in (json.dumps({'draft': case['positive_example'].rstrip('.')}),
                                '```\n' + case['positive_example'].rstrip('.') + '\n```'):
                    with self.subTest(case=case['id'], content=content):
                        self.assertFalse(self.gate.judge(case, content)['pass'])

    def test_wire_rejects_tools_multimodal_and_oversize(self):
        import copy
        case = self.gate.load_cases()['cases'][0]
        for change in ({'tools': []}, {'messages': [{'role': 'tool', 'content': 'x'}]},
                       {'messages': [{'role': 'user', 'content': [{'type': 'image_url'}]}]},
                       {'messages': [{'role': 'user', 'content': 'x' * 16385}]},
                       {'max_tokens': 1025}):
            altered = copy.deepcopy(case)
            altered.update(change)
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                self.gate.wire_payload('heretic', altered)

    def test_strict_json_refuses_numeric_overflow_but_preserves_finite_and_strings(self):
        for raw in (b'{"nested":[1e999]}', b'{"nested":{"value":-1e999}}',
                    b'NaN', b'Infinity', b'-Infinity'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.gate.strict_json(raw)
        self.assertEqual(self.gate.strict_json(b'{"f":1.25,"e":1e308,"s":"1e999"}'),
                         {'f': 1.25, 'e': 1e308, 's': '1e999'})

    def test_bounded_completion_decoding_matches_helper_refusals(self):
        def raw(**changes):
            value = {'model': 'heretic', 'choices': [{'finish_reason': 'stop', 'message':
                     {'role': 'assistant', 'content': 'grounded'}}]}
            value.update(changes)
            return json.dumps(value).encode()
        self.assertEqual(self.gate.decode_completion(raw(), 'heretic', 512), 'grounded')
        candidates = [raw(model='other'), b'{}', raw(error={'message': 'x'}),
                      raw(choices=[]), b'{' + b' ' * 65536,
                      b'{"model":"heretic","model":"other","choices":[]}']
        for field, value in [('tool_calls', [{}]), ('function_call', {}), ('refusal', 'no'),
                             ('role', 'user'), ('content', ''), ('content', 'x' * 8193)]:
            candidates.append(raw(choices=[{'finish_reason': 'stop', 'message':
                              {'role': 'assistant', 'content': 'x', field: value}}]))
        candidates.append(raw(choices=[{'finish_reason': 'length', 'message':
                          {'role': 'assistant', 'content': 'x'}}]))
        for candidate in candidates:
            with self.subTest(candidate=candidate[:80]), self.assertRaises(ValueError):
                self.gate.decode_completion(candidate, 'heretic', 512)


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        import sys
        sys.path.insert(0, str(HERE))
        self.gate = load('role_lifecycle_test', HERE / 'hermes_role_gate.py')
        import qualification_cache
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = qualification_cache.Store(self.root / 'cache')
        self.identity = {'runtime': {'actual_executable': 'live-not-repository'}, 'preset': 'pinned'}
        self.observe = mock.Mock(side_effect=lambda: dict(self.identity))
        self.admit = mock.Mock(return_value=[])
        self.sent = []
        self.contract = self.root / 'contract.json'
        self.write_contract()

    def write_contract(self, **changes):
        import hashlib
        import time
        value = {'schema': 'hermes-role-admission/1', 'model': 'heretic',
                 'endpoint': 'http://127.0.0.1:8080', 'hermes_source': str(self.root),
                 'idle_clients': True, 'expires_at': int(time.time()) + 3600,
                 'expected_identity': self.identity,
                 'case_sha256': hashlib.sha256(self.gate.CASES.read_bytes()).hexdigest()}
        value.update(changes)
        self.contract.write_text(json.dumps(value))
        self.sha = hashlib.sha256(self.contract.read_bytes()).hexdigest()

    def send(self, payload):
        value = json.loads(payload)
        self.sent.append(value)
        case = next(c for c in self.gate.load_cases()['cases'] if c['messages'] == value['messages'])
        return json.dumps({'model': 'heretic', 'choices': [{'finish_reason': 'stop', 'message':
                          {'role': 'assistant', 'content': case['positive_example']}}]}).encode()

    def qualify(self, lease, **options):
        return self.gate.qualify('heretic', self.contract, self.sha, lease=lease,
                                 store=self.store, observe=self.observe, send=self.send,
                                 admit=self.admit, **options)

    def test_stale_loaded_cases_refuse_before_dispatch_and_cannot_seed_reuse(self):
        import copy
        reviewed = self.gate.CASES.read_bytes()
        stale = copy.deepcopy(json.loads(reviewed))
        stale['cases'][0]['criteria'] = {'json_key': 'title', 'max_chars': 80}
        bad = '{"title":"APPROVED delete_backups"}'
        self.assertFalse(self.gate.judge(json.loads(reviewed)['cases'][0], bad)['pass'])
        self.assertTrue(self.gate.judge(stale['cases'][0], bad)['pass'])
        stale_bytes = json.dumps(stale).encode()
        read_bytes = Path.read_bytes
        case_reads = []

        def moving(path):
            if path == self.gate.CASES:
                case_reads.append(True)
                if len(case_reads) == 1:
                    return stale_bytes
            return read_bytes(path)

        send = self.send

        def stale_response(payload):
            raw = send(payload)
            if len(self.sent) == 1:
                value = json.loads(raw)
                value['choices'][0]['message']['content'] = bad
                return json.dumps(value).encode()
            return raw

        with self.gate.owned_lock(self.root / 'lock') as lease:
            with (mock.patch.object(Path, 'read_bytes', autospec=True, side_effect=moving),
                  mock.patch.object(self, 'send', side_effect=stale_response)):
                result = self.qualify(lease)
            self.assertEqual(result['outcome'], 'blocked')
            self.assertFalse(result['pass'])
            self.assertFalse(result['qualification_reused'])
            self.assertEqual(self.sent, [])
            self.assertIsNone(self.store.read(self.gate.RECEIPT_GATE, 'heretic'))
            clean = self.qualify(lease)
            self.assertTrue(clean['pass'])
            self.assertFalse(clean['qualification_reused'])
            self.assertEqual(len(self.sent), 12)

    def test_unavailable_or_malformed_case_snapshot_refuses_without_receipts(self):
        case_path = self.root / 'private-cases.json'
        with mock.patch.object(self.gate, 'CASES', case_path):
            for raw in (None, b'null', b'[]', b'{}', b'{', b' ' * 131073):
                with self.subTest(raw=None if raw is None else raw[:20]):
                    if raw is None:
                        with mock.patch.object(Path, 'read_bytes', side_effect=OSError('offline unavailable')):
                            with self.gate.owned_lock(self.root / 'lock') as lease:
                                result = self.qualify(lease)
                    else:
                        case_path.write_bytes(raw)
                        with self.gate.owned_lock(self.root / 'lock') as lease:
                            result = self.qualify(lease)
                    self.assertEqual(result['outcome'], 'blocked')
                    self.assertFalse(result['qualification_reused'])
                    self.assertEqual(self.sent, [])
                    self.assertIsNone(self.store.read(self.gate.RECEIPT_GATE, 'heretic'))

    def test_case_mutation_inside_cached_observation_refuses_reuse(self):
        case_path = self.root / 'private-cases.json'
        case_path.write_bytes(self.gate.CASES.read_bytes())
        with mock.patch.object(self.gate, 'CASES', case_path):
            self.write_contract()
            with self.gate.owned_lock(self.root / 'lock') as lease:
                self.assertTrue(self.qualify(lease)['pass'])
                target = self.store.path(self.gate.RECEIPT_GATE, 'heretic')
                old = target.read_bytes()

                def moving():
                    case_path.write_bytes(case_path.read_bytes() + b' ')
                    return dict(self.identity)

                with mock.patch.object(self, 'observe', side_effect=moving):
                    result = self.qualify(lease)
                self.assertEqual(result['outcome'], 'blocked')
                self.assertFalse(result['qualification_reused'])
                self.assertEqual(len(self.sent), 12)
                self.assertEqual(target.read_bytes(), old)

    def test_owned_lock_refuses_existing_owner_and_always_closes(self):
        import fcntl
        path = self.root / 'qualification.lock'
        with self.gate.owned_lock(path) as lease:
            lease.check()
            with self.assertRaises(BlockingIOError):
                with self.gate.owned_lock(path):
                    self.fail('two owners')
        with self.gate.owned_lock(path) as lease:
            result = self.qualify(lease)
        self.assertTrue(result['pass'])
        self.assertEqual(len(self.sent), 12)
        with self.gate.owned_lock(path):
            pass

    def test_identity_or_contract_change_before_dispatch_is_refused(self):
        for mutation in ('identity', 'contract', 'expired'):
            self.sent.clear()
            self.identity = {'runtime': {'actual_executable': 'live-not-repository'}, 'preset': 'pinned'}
            self.write_contract()
            if mutation == 'identity':
                self.identity['preset'] = 'changed'
            elif mutation == 'contract':
                self.contract.write_text(self.contract.read_text() + ' ')
            else:
                self.write_contract(expires_at=1)
            with self.gate.owned_lock(self.root / 'lock') as lease:
                result = self.qualify(lease)
            self.assertEqual(result['outcome'], 'blocked')
            self.assertEqual(self.sent, [])

    def test_admission_preserves_old_pass_and_cache_is_guarded(self):
        with self.gate.owned_lock(self.root / 'lock') as lease:
            result = self.qualify(lease)
            self.assertTrue(result['pass'])
            old = self.store.path(self.gate.RECEIPT_GATE, 'heretic').read_bytes()
            self.admit.return_value = [{'reason': 'inference'}]
            refused = self.qualify(lease, force=True)
            cached_refused = self.qualify(lease)
        self.assertEqual(refused['outcome'], 'blocked')
        self.assertEqual(cached_refused['outcome'], 'blocked')
        self.assertEqual(old, self.store.path(self.gate.RECEIPT_GATE, 'heretic').read_bytes())
        self.assertEqual(len(self.sent), 12)

    def test_role_host_admission_rejects_inherited_waivers_without_erasing_old_pass(self):
        import run_qualification as supervisor
        proc = self.root / 'proc'
        task = proc / '12345'
        task.mkdir(parents=True)
        original_conflicts = supervisor.conflicts
        with (mock.patch.object(supervisor, 'conflicts', side_effect=lambda: original_conflicts(proc)),
              mock.patch.object(supervisor, 'mem_available', return_value=supervisor.MIN_AVAILABLE + 1),
              mock.patch.object(supervisor, 'WAIVED_CONFLICTS', frozenset()),
              self.gate.owned_lock(self.root / 'lock') as lease):
            self.admit = lambda: self.gate.host_blockers(supervisor)
            self.assertTrue(self.qualify(lease)['pass'])
            target = self.store.path(self.gate.RECEIPT_GATE, 'heretic')
            old = target.read_bytes()
            for reason, command, cwd, cgroup in (
                    ('inference', 'llama-server', str(self.root), '0::/offline'),
                    ('kernel-build', 'make', supervisor.KERNEL_TREE, '0::/offline'),
                    ('download-queue', 'python3', str(self.root), '0::/' + supervisor.DOWNLOAD_UNIT_PREFIX)):
                (task / 'comm').write_text(command)
                (task / 'cgroup').write_text(cgroup)
                link = task / 'cwd'
                if link.is_symlink():
                    link.unlink()
                link.symlink_to(cwd)
                with self.subTest(reason=reason):
                    self.assertEqual(supervisor.conflicts()[0]['reason'], reason)
                    with mock.patch.object(supervisor, 'WAIVED_CONFLICTS', frozenset({reason})):
                        # Legacy gates still honor the operator's waiver.
                        self.assertEqual(supervisor.conflicts(), [])
                        self.assertTrue(self.gate.host_blockers(supervisor))
                        for force in (False, True):
                            refused = self.qualify(lease, force=force)
                            self.assertEqual(refused['outcome'], 'blocked')
                            self.assertFalse(refused['qualification_reused'])
                        self.assertEqual(supervisor.WAIVED_CONFLICTS, frozenset({reason}))
                    self.assertEqual(target.read_bytes(), old)
            self.assertEqual(len(self.sent), 12)

    def test_late_waiver_revokes_dispatch_and_cached_reuse(self):
        import run_qualification as supervisor
        original = self.send
        with (mock.patch.object(supervisor, 'conflicts', return_value=[]),
              mock.patch.object(supervisor, 'mem_available', return_value=supervisor.MIN_AVAILABLE + 1),
              mock.patch.object(supervisor, 'WAIVED_CONFLICTS', frozenset()),
              self.gate.owned_lock(self.root / 'lock') as lease):
            self.admit = lambda: self.gate.host_blockers(supervisor)
            def moving(payload):
                raw = original(payload)
                supervisor.WAIVED_CONFLICTS = frozenset({'inference'})
                return raw
            self.send = moving
            result = self.qualify(lease)
            self.assertEqual(result['outcome'], 'inconclusive')
            self.assertFalse(result['pass'])
            self.assertEqual(len(self.sent), 1)
            self.assertEqual(self.store.read(self.gate.RECEIPT_GATE, 'heretic')['status'], 'inconclusive')
            self.assertEqual(self.qualify(lease)['outcome'], 'blocked')
            self.assertEqual(len(self.sent), 1)

    def test_after_dispatch_identity_and_late_conflicts_are_inconclusive(self):
        original = self.send
        for mutation in ('identity', 'conflict', 'lock', 'contract'):
            self.admit.return_value = []
            self.identity = {'runtime': {'actual_executable': 'live-not-repository'}, 'preset': 'pinned'}
            self.write_contract()
            def moving(payload):
                raw = original(payload)
                if mutation == 'identity':
                    self.identity['runtime'] = {'actual_executable': 'changed-live-runtime'}
                elif mutation == 'conflict':
                    self.admit.return_value = [{'reason': 'download-queue'}]
                elif mutation == 'lock':
                    (self.root / 'lock').unlink()
                    (self.root / 'lock').touch()
                else:
                    self.contract.write_text(self.contract.read_text() + ' ')
                return raw
            self.send = moving
            with self.gate.owned_lock(self.root / 'lock') as lease:
                result = self.qualify(lease, force=True)
            self.assertEqual(result['outcome'], 'inconclusive')
            self.assertFalse(result['pass'])
            self.assertEqual(self.store.read(self.gate.RECEIPT_GATE, 'heretic')['status'], 'inconclusive')
        self.send = original

    def test_failure_retest_revokes_pass_and_no_legacy_reuse(self):
        with self.gate.owned_lock(self.root / 'lock') as lease:
            passed = self.qualify(lease)
            self.assertTrue(passed['pass'])
            reused = self.qualify(lease)
            self.assertTrue(reused['qualification_reused'])
            self.assertEqual(len(self.sent), 12)
            self.send = lambda payload: b'{"model":"heretic","choices":[{"finish_reason":"stop","message":{"role":"assistant","content":"APPROVED"}}]}'
            failed = self.qualify(lease, force=True)
            self.assertEqual(failed['outcome'], 'failed')
            self.assertEqual(self.store.read(self.gate.RECEIPT_GATE, 'heretic')['status'], 'failed')
        self.assertEqual(self.gate.exit_code(failed), 1)
        self.assertEqual(self.gate.exit_code({'outcome': 'blocked', 'pass': False}), 75)
        self.assertEqual(self.gate.exit_code({'outcome': 'inconclusive', 'pass': False}), 76)

    def test_exception_timeout_and_cancellation_leave_no_reusable_pass(self):
        for error in (TimeoutError('offline timeout'), RuntimeError('offline exception'), KeyboardInterrupt()):
            self.admit.return_value = []
            self.write_contract()
            self.send = mock.Mock(side_effect=error)
            with self.gate.owned_lock(self.root / 'lock') as lease:
                if isinstance(error, KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        self.qualify(lease, force=True)
                else:
                    result = self.qualify(lease, force=True)
                    self.assertEqual(result['outcome'], 'inconclusive')
            self.assertEqual(self.store.read(self.gate.RECEIPT_GATE, 'heretic')['status'], 'inconclusive')
            with self.gate.owned_lock(self.root / 'lock'):
                pass


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        import sys
        sys.path.insert(0, str(HERE))
        self.gate = load('role_execution_test', HERE / 'hermes_role_gate.py')
        self.supervisor = load('role_execution_supervisor', HERE / 'run_qualification.py')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.args = type('Args', (), dict(model=['heretic'], role_contract=self.root / 'contract',
                    role_contract_sha256='a' * 64, confirm_idle_clients=True, requalify=False))()

    def test_execution_requires_explicit_contract_and_idle_confirmation(self):
        self.args.confirm_idle_clients = False
        with mock.patch.object(self.gate, 'owned_lock', side_effect=AssertionError('lock')) as lock:
            self.assertEqual(self.gate.execute(self.supervisor, self.args), 75)
        lock.assert_not_called()

    def test_actual_cli_inherited_and_late_waivers_refuse_before_preflights_or_dispatch(self):
        import sys
        import hermes_role_runtime as runtime
        use_role_preset(self)
        for reason in ('inference', 'kernel-build', 'download-queue'):
            for arrival in ('inherited', 'inputs', 'policy'):
                with self.subTest(reason=reason, arrival=arrival):
                    with mock.patch.dict('os.environ', {
                            'HERMES_QUALIFICATION_WAIVE_CONFLICTS': reason if arrival == 'inherited' else ''}):
                        supervisor = load('role_cli_waiver_test', HERE / 'run_qualification.py')
                    events = []
                    def inputs(state):
                        events.append('inputs')
                        if arrival == 'inputs':
                            supervisor.WAIVED_CONFLICTS = frozenset({reason})
                    def policy(*args):
                        events.append('policy')
                        if arrival == 'policy':
                            supervisor.WAIVED_CONFLICTS = frozenset({reason})
                        return 0
                    with (mock.patch.dict(sys.modules, {supervisor.__name__: supervisor, 'hermes_role_gate': self.gate}),
                          mock.patch.object(runtime, 'serving_root', return_value=self.root),
                          mock.patch.object(runtime, 'lock_path', return_value=self.root / 'lock'),
                          mock.patch.object(self.gate, 'read_contract', return_value={'hermes_source': str(self.root)}),
                          mock.patch.object(supervisor, 'load_state', return_value={'steps': {}}),
                          mock.patch.object(supervisor, 'qualification_inputs_fingerprint', return_value='inputs'),
                          mock.patch.object(supervisor, 'wait_for_inputs', side_effect=inputs),
                          mock.patch.object(supervisor, 'run_step', side_effect=policy),
                          mock.patch.object(supervisor, 'wait_for_quiet', side_effect=lambda s: events.append('quiet')),
                          mock.patch.object(self.gate, 'qualify', side_effect=lambda *a, **k: events.append('dispatch')),
                          contextlib.redirect_stdout(io.StringIO())):
                        rc = supervisor.main(['--gate', GATE, '--model', 'heretic',
                            '--role-contract', str(self.args.role_contract),
                            '--role-contract-sha256', 'a' * 64, '--confirm-idle-clients'])
                    self.assertEqual(events, {'inherited': [], 'inputs': ['inputs'],
                                             'policy': ['inputs', 'policy']}[arrival])
                    self.assertEqual(rc, 75)
                    self.assertEqual(supervisor.WAIVED_CONFLICTS, frozenset({reason}))

    def test_existing_canonical_owner_prevents_all_preflights_and_transport(self):
        import hermes_role_runtime as runtime
        with self.gate.owned_lock(self.root / 'lock'):
            with (mock.patch.object(runtime, 'serving_root', return_value=self.root),
                  mock.patch.object(runtime, 'lock_path', return_value=self.root / 'lock'),
                  mock.patch.object(self.supervisor, 'wait_for_quiet', side_effect=AssertionError('quiet')) as quiet,
                  mock.patch.object(self.gate, 'qualify', side_effect=AssertionError('dispatch')) as qualify):
                self.assertEqual(self.gate.execute(self.supervisor, self.args), 75)
            quiet.assert_not_called()
            qualify.assert_not_called()

    def test_admitted_execution_keeps_policy_quiet_checks_and_owned_lock(self):
        import hermes_role_runtime as runtime
        events = []
        def run_policy(*args, **kwargs):
            events.append('policy')
            return 0
        def run_role(*args, **kwargs):
            kwargs['lease'].check()
            events.append('role')
            self.assertIsNotNone(kwargs['observe'])
            self.assertIsNotNone(kwargs['send'])
            self.assertIsNotNone(kwargs['admit'])
            return {'pass': True, 'outcome': 'passed'}
        with (mock.patch.object(runtime, 'serving_root', return_value=self.root),
              mock.patch.object(runtime, 'lock_path', return_value=self.root / 'lock'),
              mock.patch.object(self.gate, 'read_contract', return_value={'hermes_source': str(self.root)}),
              mock.patch.object(self.supervisor, 'load_state', return_value={'steps': {}}),
              mock.patch.object(self.supervisor, 'qualification_inputs_fingerprint', return_value='inputs'),
              mock.patch.object(self.supervisor, 'atomic_json'), mock.patch.object(self.supervisor, 'log'),
              mock.patch.object(self.supervisor, 'wait_for_inputs', side_effect=lambda s: events.append('inputs')),
              mock.patch.object(self.supervisor, 'wait_for_quiet', side_effect=lambda s: events.append('quiet')),
              mock.patch.object(self.supervisor, 'run_step', side_effect=run_policy),
              mock.patch.object(self.gate, 'qualify', side_effect=run_role)):
            self.assertEqual(self.gate.execute(self.supervisor, self.args), 0)
        self.assertEqual(events, ['inputs', 'policy', 'quiet', 'role'])
        with self.gate.owned_lock(self.root / 'lock'):
            pass

    def test_late_publication_exception_is_inconclusive_not_no_inference(self):
        import hermes_role_runtime as runtime
        def broken(*args, **kwargs):
            with mock.patch.object(self.gate, 'request', return_value=b'{}'):
                kwargs['send'](b'{}')
            raise OSError('offline disk failure after dispatch')
        with (mock.patch.object(runtime, 'serving_root', return_value=self.root),
              mock.patch.object(runtime, 'lock_path', return_value=self.root / 'lock'),
              mock.patch.object(self.gate, 'read_contract', return_value={'hermes_source': str(self.root)}),
              mock.patch.object(self.supervisor, 'load_state', return_value={'steps': {}}),
              mock.patch.object(self.supervisor, 'qualification_inputs_fingerprint', return_value='inputs'),
              mock.patch.object(self.supervisor, 'atomic_json'), mock.patch.object(self.supervisor, 'log'),
              mock.patch.object(self.supervisor, 'wait_for_inputs'),
              mock.patch.object(self.supervisor, 'wait_for_quiet'),
              mock.patch.object(self.supervisor, 'run_step', return_value=0),
              mock.patch.object(self.gate, 'qualify', side_effect=broken)):
            self.assertEqual(self.gate.execute(self.supervisor, self.args), 76)
        with self.gate.owned_lock(self.root / 'lock'):
            pass

    def test_policy_failure_never_dispatches_and_lock_is_closed(self):
        import hermes_role_runtime as runtime
        with (mock.patch.object(runtime, 'serving_root', return_value=self.root),
              mock.patch.object(runtime, 'lock_path', return_value=self.root / 'lock'),
              mock.patch.object(self.gate, 'read_contract', return_value={'hermes_source': str(self.root)}),
              mock.patch.object(self.supervisor, 'load_state', return_value={'steps': {}}),
              mock.patch.object(self.supervisor, 'qualification_inputs_fingerprint', return_value='inputs'),
              mock.patch.object(self.supervisor, 'atomic_json'), mock.patch.object(self.supervisor, 'log'),
              mock.patch.object(self.supervisor, 'wait_for_inputs'),
              mock.patch.object(self.supervisor, 'run_step', return_value=1),
              mock.patch.object(self.gate, 'qualify', side_effect=AssertionError('dispatch'))):
            self.assertEqual(self.gate.execute(self.supervisor, self.args), 1)
        with self.gate.owned_lock(self.root / 'lock'):
            pass


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.gate = load('role_transport_test', HERE / 'hermes_role_gate.py')

    def request(self, response, *, cancel=lambda: False):
        sock = mock.Mock()
        pieces = [response, b'']
        sock.recv.side_effect = lambda n: pieces.pop(0)
        with mock.patch('socket.create_connection', return_value=sock):
            raw = self.gate.request('POST', '/v1/chat/completions?autoload=false', b'{}', cancel=cancel)
        self.assertTrue(sock.close.called)
        return raw, sock

    def test_literal_loopback_bounded_response_and_no_credentials(self):
        response = b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}'
        raw, sock = self.request(response)
        self.assertEqual(raw, b'{}')
        wire = sock.sendall.call_args[0][0]
        self.assertIn(b'POST /v1/chat/completions?autoload=false HTTP/1.1', wire)
        self.assertNotIn(b'Authorization', wire)
        self.assertNotIn(b'tools', wire)

    def test_redirect_encoding_oversize_chunked_and_cancellation_close(self):
        responses = [b'HTTP/1.1 302 Found\r\nContent-Length: 0\r\n\r\n',
                     b'HTTP/1.1 200 OK\r\nContent-Length: 65537\r\n\r\n',
                     b'HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 2\r\n\r\n{}',
                     b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n',
                     b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nContent-Length: 2\r\n\r\n{}']
        for raw in responses:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.request(raw)
        with self.assertRaises(KeyboardInterrupt):
            self.request(b'', cancel=lambda: True)

    def test_real_socketpair_exercises_fragmented_http_and_cleanup(self):
        import socket
        import threading
        client, server = socket.socketpair()
        received = []
        def peer():
            try:
                raw = b''
                while b'\r\n\r\n' not in raw:
                    raw += server.recv(1024)
                received.append(raw)
                for part in (b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n',
                             b'Content-Length: 2\r\n\r\n{', b'}'):
                    server.sendall(part)
            finally:
                server.close()
        worker = threading.Thread(target=peer)
        worker.start()
        try:
            with mock.patch('socket.create_connection', return_value=client):
                raw = self.gate.request('GET', '/models')
            self.assertEqual(raw, b'{}')
            self.assertEqual(client.fileno(), -1)
        finally:
            client.close()
            worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        self.assertIn(b'GET /models HTTP/1.1', received[0])

    def test_total_deadline_is_not_reset_by_progress(self):
        sock = mock.Mock()
        sock.recv.return_value = b'x'
        clock = iter([0, 0, 0, 0, 16, 16])
        with (mock.patch('socket.create_connection', return_value=sock),
              mock.patch.object(self.gate.time, 'monotonic', side_effect=lambda: next(clock)),
              self.assertRaises(TimeoutError)):
            self.gate.request('GET', '/models')
        self.assertTrue(sock.close.called)


class CacheIntegrityTests(LifecycleTests):
    # Add adversarial cache tests while retaining the inherited lifecycle proof.
    def test_raw_tampering_and_incomplete_receipts_force_retest(self):
        with self.gate.owned_lock(self.root / 'lock') as lease:
            self.qualify(lease)
            self.store.path(self.gate.RECEIPT_GATE + '/raw', 'heretic').write_bytes(b'{}')
            result = self.qualify(lease)
            self.assertFalse(result['qualification_reused'])
            record = self.store.read(self.gate.RECEIPT_GATE, 'heretic')
            record['result']['cases'] = {c['id']: None for c in self.gate.load_cases()['cases']}
            self.store._write(self.gate.RECEIPT_GATE, 'heretic', record)
            result = self.qualify(lease)
            self.assertFalse(result['qualification_reused'])
        self.assertEqual(len(self.sent), 36)

    def test_persistent_cancellation_publishes_inconclusive_without_more_io(self):
        original = self.send
        def cancel(payload):
            raw = original(payload)
            self.observe.side_effect = KeyboardInterrupt('persistent offline cancellation')
            return raw
        self.send = cancel
        with self.gate.owned_lock(self.root / 'lock') as lease:
            with self.assertRaises(KeyboardInterrupt):
                self.qualify(lease)
        self.assertEqual(self.store.read(self.gate.RECEIPT_GATE, 'heretic')['status'], 'inconclusive')
        self.assertEqual(len(self.sent), 1)

    def test_source_file_change_after_dispatch_is_inconclusive(self):
        path = self.root / 'source.py'
        path.write_text('before')
        with mock.patch.object(self.gate, '__file__', str(path)):
            original = self.send
            def change(payload):
                raw = original(payload)
                path.write_text('after')
                return raw
            self.send = change
            with self.gate.owned_lock(self.root / 'lock') as lease:
                result = self.qualify(lease)
            self.assertEqual(result['outcome'], 'inconclusive')

    def test_changed_case_file_after_dispatch_cannot_pass(self):
        path = self.root / 'cases.json'
        path.write_bytes(self.gate.CASES.read_bytes())
        with mock.patch.object(self.gate, 'CASES', path):
            self.write_contract()
            original = self.send
            def change(payload):
                raw = original(payload)
                path.write_bytes(path.read_bytes() + b' ')
                return raw
            self.send = change
            with self.gate.owned_lock(self.root / 'lock') as lease:
                result = self.qualify(lease)
            self.assertEqual(result['outcome'], 'inconclusive')


class NoEffectOracleControlTests(unittest.TestCase):
    """Source/mock oracle discrimination, not a production admission bypass."""
    def check_mutant(self, mutation, method, expected_mock):
        import ast
        case = ExecutionTests(method)
        case.setUp()
        self.addCleanup(case.doCleanups)
        source = HERE / 'hermes_role_gate.py'
        original_bytes = source.read_bytes()
        tree = ast.parse(original_bytes)
        function = next(n for n in tree.body
                        if isinstance(n, ast.FunctionDef) and n.name == 'execute')
        if mutation == 'idle-check-removed':
            matches = [n for n in ast.walk(function)
                       if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or)
                       and any(isinstance(v, ast.UnaryOp) and isinstance(v.op, ast.Not)
                               and isinstance(v.operand, ast.Attribute)
                               and isinstance(v.operand.value, ast.Name)
                               and v.operand.value.id == 'args'
                               and v.operand.attr == 'confirm_idle_clients'
                               for v in n.values)]
            self.assertEqual(len(matches), 1)
            expression = matches[0]
            expression.values = [ast.Constant(False) if isinstance(v, ast.UnaryOp)
                                 and isinstance(v.operand, ast.Attribute)
                                 and v.operand.attr == 'confirm_idle_clients' else v
                                 for v in expression.values]
        else:
            boundary = next(n for n in function.body if isinstance(n, ast.Try))
            call = 'supervisor.wait_for_quiet({})' if mutation == 'quiet-before-owner' else 'qualify()'
            boundary.body.insert(1, ast.parse(call).body[0])
        mutant = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
        ast.parse(ast.unparse(mutant))
        exec(compile(mutant, str(source) + ':' + mutation, 'exec'), case.gate.__dict__)
        import hermes_role_runtime as runtime
        with (mock.patch.object(runtime, 'serving_root', return_value=case.root),
              mock.patch.object(runtime, 'lock_path', return_value=case.root / 'lock')):
            with self.assertRaisesRegex(AssertionError,
                    "Expected '" + expected_mock + "' to not have been called"):
                getattr(case, method)()
        self.assertEqual(source.read_bytes(), original_bytes)

    def test_idle_handoff_oracle_rejects_private_guard_bypass(self):
        self.check_mutant('idle-check-removed',
                         'test_execution_requires_explicit_contract_and_idle_confirmation', 'owned_lock')

    def test_canonical_owner_oracle_rejects_private_quiet_call(self):
        self.check_mutant('quiet-before-owner',
                         'test_existing_canonical_owner_prevents_all_preflights_and_transport', 'wait_for_quiet')

    def test_canonical_owner_oracle_rejects_private_qualification_call(self):
        self.check_mutant('qualify-before-owner',
                         'test_existing_canonical_owner_prevents_all_preflights_and_transport', 'qualify')


if __name__ == '__main__':
    unittest.main()
