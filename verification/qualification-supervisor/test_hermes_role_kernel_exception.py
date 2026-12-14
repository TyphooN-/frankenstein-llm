"""Offline kernel-only admission regression; no live endpoint or model proof."""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

from test_hermes_role_gate import load, use_role_preset
from qualification_cache import Store
import hermes_role_runtime as runtime

HERE = Path(__file__).resolve().parent
GATE = 'hermes-tool-free-roles'
KERNEL = frozenset({'kernel-build'})


class KernelExceptionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.gate = load('kernel_exception_gate', HERE / 'hermes_role_gate.py')
        self.supervisor = load('kernel_exception_supervisor', HERE / 'run_qualification.py')
        setattr(self.supervisor, 'HERE', self.root / 'supervisor')
        setattr(self.supervisor, 'STATE', self.root / 'state.json')
        setattr(self.supervisor, 'LOG', self.root / 'supervisor.log')
        self.supervisor.HERE.mkdir()
        setattr(self.supervisor, 'SCRATCH', self.root / 'tmp')
        use_role_preset(self)
        self.identity = {'runtime': {'executable': 'OFFLINE_SYNTHETIC'}, 'preset': 'pinned'}
        self.contract = self.root / 'contract.json'
        self.store = Store(self.root / 'cache')
        self.sent = []
        self.proc = self.root / 'proc'
        task = self.proc / '12345'
        task.mkdir(parents=True)
        (task / 'comm').write_text('make\n')
        (task / 'cgroup').write_text('0::/offline\n')
        (task / 'cwd').symlink_to(self.supervisor.KERNEL_TREE)
        conflicts = self.supervisor.conflicts
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        patches = (
            mock.patch.dict(sys.modules, {self.supervisor.__name__: self.supervisor,
                                         'hermes_role_gate': self.gate}),
            mock.patch.object(self.supervisor, 'conflicts', side_effect=lambda: conflicts(self.proc)),
            mock.patch.object(self.supervisor, 'mem_available', return_value=32 << 30),
            mock.patch.object(self.supervisor, 'wait_for_inputs'),
            mock.patch.object(self.supervisor, 'qualification_inputs_fingerprint', return_value='offline-inputs'),
            mock.patch.object(runtime, 'serving_root', return_value=self.root),
            mock.patch.object(runtime, 'lock_path', return_value=self.root / 'canonical.lock'),
            mock.patch.object(runtime, 'observe_serving', side_effect=lambda *a: copy.deepcopy(self.identity)),
            mock.patch.object(self.gate, 'Store', return_value=self.store),
            mock.patch.object(self.gate, 'request', side_effect=self.request),
        )
        for patch in patches:
            self.stack.enter_context(patch)
        self.log = self.stack.enter_context(mock.patch.object(self.supervisor, 'log'))
        self.sleep = self.stack.enter_context(mock.patch.object(self.supervisor.time, 'sleep'))
        self.popen = self.stack.enter_context(mock.patch.object(self.supervisor.subprocess, 'Popen'))
        self.popen.return_value.wait.return_value = 0
        self.write_contract()

    def write_contract(self, **changes):
        value = {'schema': 'hermes-role-admission/2', 'model': 'heretic',
                 'endpoint': 'http://127.0.0.1:8080', 'hermes_source': str(self.root),
                 'idle_clients': True, 'expires_at': int(time.time()) + 3600,
                 'expected_identity': copy.deepcopy(self.identity),
                 'case_sha256': hashlib.sha256(self.gate.CASES.read_bytes()).hexdigest(),
                 'allowed_conflicts': ['kernel-build']}
        value.update(changes)
        self.contract.write_text(json.dumps(value))
        self.sha = hashlib.sha256(self.contract.read_bytes()).hexdigest()

    def request(self, method, path, payload=b'', **options):
        self.assertEqual((method, path), ('POST', '/v1/chat/completions?autoload=false'))
        value = json.loads(payload)
        self.sent.append(value)
        case = next(c for c in self.gate.load_cases()['cases'] if c['messages'] == value['messages'])
        return json.dumps({'model': 'heretic', 'choices': [{'finish_reason': 'stop',
                          'message': {'role': 'assistant', 'content': case['positive_example']}}]}).encode()

    def cli(self, *, allow=True) -> tuple[int, dict]:
        argv = ['--gate', GATE, '--model', 'heretic', '--role-contract', str(self.contract),
                '--role-contract-sha256', self.sha, '--confirm-idle-clients']
        if allow:
            argv.append('--allow-kernel-compile')
        output, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            try:
                rc = self.supervisor.main(argv)
            except SystemExit as failure:
                assert isinstance(failure.code, int)
                rc = failure.code
        return rc, json.loads(output.getvalue()) if output.getvalue() else {'parser_error': error.getvalue()}

    def test_reviewed_kernel_only_cli_executes_bounded_cases_and_labels_receipts(self):
        # Real CLI, schema parser, owned flock, maintained run_step/two-poll waits,
        # cache and 12-case judgement. Only host/runtime/transport/child are offline.
        rc, result = self.cli()
        self.assertEqual(rc, 0, result)
        self.assertTrue(result['pass'])
        self.assertEqual(len(self.sent), 12)
        self.assertEqual(self.sleep.call_count, 2)
        self.assertEqual(self.popen.call_args.args[0], self.supervisor.STEPS[0][1])
        self.assertEqual(self.supervisor.WAIVED_CONFLICTS, frozenset())
        policy = result['admission_policy']
        self.assertEqual(policy['mode'], 'kernel-build-only-exception')
        self.assertEqual(policy['allowed_conflicts'], ['kernel-build'])
        self.assertIn('not clean/unwaived-host proof', result['claims'])
        record = self.store.read(self.gate.RECEIPT_GATE, 'heretic')
        assert record is not None
        self.assertEqual(record['result']['admission_policy'], policy)
        state = json.loads(self.supervisor.STATE.read_bytes())
        self.assertEqual(state['steps'][GATE]['admission_policy'], policy)
        self.assertEqual(state['steps']['candidate-policy']['allowed_conflicts'], ['kernel-build'])

    def qualify(self, lease, *, allow=True, observe=None, **options):
        return self.gate.qualify('heretic', self.contract, self.sha, lease=lease, store=self.store,
            observe=observe or (lambda: copy.deepcopy(self.identity)),
            send=lambda payload: self.request('POST', '/v1/chat/completions?autoload=false', payload),
            admit=lambda: self.gate.host_blockers(self.supervisor, allow_kernel_compile=allow),
            allow_kernel_compile=allow, **options)

    def test_waiver_arriving_inside_final_observation_revokes_cached_reuse(self):
        with self.gate.owned_lock(self.root / 'canonical.lock') as lease:
            self.assertTrue(self.qualify(lease)['pass'])
            target = self.store.path(self.gate.RECEIPT_GATE, 'heretic')
            old = target.read_bytes()
            observations = []
            def observe():
                observations.append(True)
                if len(observations) == 2:
                    setattr(self.supervisor, 'WAIVED_CONFLICTS', frozenset({'inference'}))
                return copy.deepcopy(self.identity)
            result = self.qualify(lease, observe=observe)
        self.assertEqual(result['outcome'], 'blocked')
        self.assertFalse(result['qualification_reused'])
        self.assertEqual(len(self.sent), 12)
        self.assertEqual(target.read_bytes(), old)

    def test_contract_mutating_during_pass_publication_revokes_new_pass(self):
        publish = self.store.publish
        def moving(gate, model, key, result=None, components=None):
            publish(gate, model, key, result, components)
            if gate == self.gate.RECEIPT_GATE and result and result.get('pass'):
                self.contract.write_bytes(self.contract.read_bytes() + b' ')
        with (mock.patch.object(self.store, 'publish', side_effect=moving),
              self.gate.owned_lock(self.root / 'canonical.lock') as lease):
            result = self.qualify(lease)
        self.assertEqual(result['outcome'], 'inconclusive')
        self.assertFalse(result['pass'])
        self.assertEqual(self.store.read(self.gate.RECEIPT_GATE, 'heretic')['status'], 'inconclusive')
        self.assertEqual(len(self.sent), 12)

    def test_transfer_commands_in_kernel_cwd_are_never_compile_exempt(self):
        task = self.proc / '12345'
        for command in sorted(self.supervisor.TRANSFER_COMMANDS):
            with self.subTest(command=command):
                (task / 'comm').write_text(command + '\n')
                blockers = self.gate.host_blockers(self.supervisor, allow_kernel_compile=True)
                self.assertTrue(blockers, command)
                self.assertEqual(self.cli()[0], 75)
        self.assertEqual(self.sent, [])
        self.popen.assert_not_called()
        self.sleep.assert_not_called()

    def test_unknown_and_packaging_kernel_tasks_remain_blocking(self):
        task = self.proc / '12345'
        for command in ('bash', 'python3', 'sleep', 'makepkg', 'pacman', 'paru',
                        'yay', 'cmake', 'meson', 'scons', 'cargo', 'go', 'nvcc', 'hipcc'):
            with self.subTest(command=command):
                (task / 'comm').write_text(command + '\n')
                self.assertTrue(self.gate.host_blockers(self.supervisor, allow_kernel_compile=True))
                self.assertEqual(self.cli()[0], 75)
                with self.assertRaisesRegex(RuntimeError, 'still blocked by'):
                    self.supervisor.wait_for_quiet({}, timeout=0, allowed_conflicts=KERNEL)
        self.assertEqual(self.sent, [])
        self.popen.assert_not_called()
        self.sleep.assert_not_called()

    def test_compile_command_exception_retains_two_admitted_polls(self):
        task = self.proc / '12345'
        for command in ('make', 'gcc', 'clang', 'ld.lld', 'rustc'):
            with self.subTest(command=command):
                (task / 'comm').write_text(command + '\n')
                self.assertEqual(self.gate.host_blockers(self.supervisor, allow_kernel_compile=True), [])
                self.sleep.reset_mock()
                self.supervisor.wait_for_quiet({}, allowed_conflicts=KERNEL)
                self.assertEqual(self.sleep.call_count, 1)
        self.assertEqual(self.sent, [])
        self.popen.assert_not_called()

    def test_inference_identity_outranks_kernel_cwd_for_cli_admission(self):
        task = self.proc / '12345'
        commands = sorted(self.supervisor.INFERENCE_COMMANDS | {'llama-server', 'llama-quantize'})
        for command in commands:
            with self.subTest(command=command):
                (task / 'comm').write_text(command + '\n')
                self.assertEqual(self.supervisor.classify_conflict(command, self.supervisor.KERNEL_TREE,
                    '0::/offline'), 'inference')
                rc, result = self.cli()
                self.assertEqual(rc, 75, result)
        self.assertEqual(self.sent, [])
        self.popen.assert_not_called()
        self.assertEqual(self.supervisor.WAIVED_CONFLICTS, frozenset())

    def test_overflow_refuses_both_admission_schemas_before_preflight(self):
        for allow in (True, False):
            for token in (b'1e999', b'-1e999'):
                with self.subTest(allow=allow, token=token):
                    self.identity['generation'] = {'nested': [float('inf')]}
                    self.write_contract()
                    value = json.loads(self.contract.read_bytes())
                    if not allow:
                        value['schema'] = 'hermes-role-admission/1'
                        value.pop('allowed_conflicts')
                    raw = json.dumps(value).encode().replace(b'Infinity', token)
                    self.contract.write_bytes(raw)
                    self.sha = hashlib.sha256(raw).hexdigest()
                    with self.assertRaises(ValueError):
                        self.gate.read_contract(self.contract, self.sha, 'heretic', allow_kernel_compile=allow)
                    self.assertEqual(self.cli(allow=allow)[0], 75)
        self.popen.assert_not_called()
        self.assertEqual(self.sent, [])

    def test_kernel_cwd_does_not_hide_download_queue_or_memory_floor(self):
        task = self.proc / '12345'
        (task / 'cgroup').write_text('0::/local-ai-model-downloads-offline.service\n')
        self.assertEqual(self.supervisor.conflicts()[0]['reason'], 'download-queue')
        self.assertEqual(self.cli()[0], 75)
        (task / 'cgroup').write_text('0::/offline\n')
        with mock.patch.object(self.supervisor, 'mem_available', return_value=self.supervisor.MIN_AVAILABLE - 1):
            self.assertEqual(self.cli()[0], 75)
        self.assertEqual(self.sent, [])
        self.popen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
