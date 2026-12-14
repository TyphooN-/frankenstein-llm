"""Synthetic exact-router boundary regressions; never live process provenance."""
import json
from pathlib import Path
import shutil
import signal
import unittest
from unittest import mock

import test_hermes_role_kernel_exception as role_fixtures
import test_hermes_role_runtime as runtime_fixtures

HERE = Path(__file__).resolve().parent


INVALID_ROUTER_GROUPS = (
    '0::/user.slice/not-llama-router.service\n',
    '0::/user.slice/llama-router.service-other\n',
    '0::/user.slice/llama-router.service.backup\n',
    '0::/user.slice/prefix-llama-router.service\n',
    '0::/user.slice/llama-router.service/../other.service\n',
    '0::/user.slice//llama-router.service\n',
    '0::user.slice/llama-router.service\n',
    'not-a-hierarchy::/user.slice/llama-router.service\n',
    'llama-router.service\n',
    '0:llama-router.service:/user.slice/other.service\n',
    '0::/user.slice/llama-router.service\nmalformed\n',
)
VALID_ROUTER_GROUPS = (
    '0::/user.slice/llama-router.service\n',
    '0::/user.slice/llama-router.service/worker\n',
    '1:name=systemd:/user.slice/llama-router.service\n',
    '7:cpu,cpuacct:/user.slice/llama-router.service/worker\n',
    '7:cpu,cpuacct:/other\n0::/user.slice/llama-router.service\n',
)


class RouterMembershipTests(unittest.TestCase):
    def setUp(self):
        self.f = role_fixtures.KernelExceptionTests('test_reviewed_kernel_only_cli_executes_bounded_cases_and_labels_receipts')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def test_unrelated_or_malformed_group_cannot_hide_inference(self):
        f = self.f
        task = f.proc / '12345'
        (task / 'comm').write_text('llama-server\n')
        for group in INVALID_ROUTER_GROUPS:
            with self.subTest(group=group):
                (task / 'cgroup').write_text(group)
                self.assertEqual(f.supervisor.classify_conflict('llama-server', f.supervisor.KERNEL_TREE, group), 'inference')
                self.assertEqual(f.cli()[0], 75)
        self.assertEqual(f.sent, [])
        f.popen.assert_not_called()

    def test_exact_unit_component_keeps_v1_v2_and_descendant_membership(self):
        for group in VALID_ROUTER_GROUPS:
            with self.subTest(group=group):
                self.assertIsNone(self.f.supervisor.classify_conflict('llama-server', '/offline', group))


class RuntimeMembershipTests(unittest.TestCase):
    def setUp(self):
        self.f = runtime_fixtures.ProvenanceTests('test_fingerprints_actual_executable_and_all_mapped_libraries')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def test_provenance_refuses_unrelated_or_malformed_router_groups(self):
        for group in INVALID_ROUTER_GROUPS:
            with self.subTest(group=group):
                (self.f.entry / 'cgroup').write_text(group)
                with self.assertRaises(ValueError):
                    self.f.runtime.process_identity(1234, self.f.proc)

    def test_provenance_accepts_exact_router_unit_and_descendants(self):
        for group in VALID_ROUTER_GROUPS:
            with self.subTest(group=group):
                (self.f.entry / 'cgroup').write_text(group)
                self.assertEqual(self.f.runtime.process_identity(1234, self.f.proc)['pid'], 1234)


class SignalPublicationTests(unittest.TestCase):
    def setUp(self):
        self.f = role_fixtures.KernelExceptionTests('test_reviewed_kernel_only_cli_executes_bounded_cases_and_labels_receipts')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        setattr(self.f.supervisor, 'LOCK', self.f.root / 'canonical.lock')
        setattr(self.f.supervisor, 'child', None)
        self.other = {'schema': 'frankenstein-functional-qualification/1', 'steps': {},
                      'status': 'running', 'owner': 'OTHER_OFFLINE_OWNER'}
        self.f.supervisor.STATE.write_text(json.dumps(self.other) + '\n')

    def callback(self, *args):
        self.f.supervisor.on_signal(signal.SIGTERM, None)

    def assert_unowned_signal_preserves(self, signum=signal.SIGINT):
        before = self.f.supervisor.STATE.read_bytes()
        with self.assertRaises(SystemExit) as caught:
            self.f.supervisor.on_signal(signum, None)
        self.assertEqual(caught.exception.code, 128 + signum)
        self.assertEqual(self.f.supervisor.STATE.read_bytes(), before)

    def assert_canonical_owned(self):
        with self.assertRaises(BlockingIOError):
            with self.f.gate.owned_lock(self.f.supervisor.LOCK):
                self.fail('publication occurred outside canonical lease')

    def test_signal_before_role_root_resolution_preserves_other_owner(self):
        f = self.f
        before = f.supervisor.STATE.read_bytes()
        with f.gate.owned_lock(f.supervisor.LOCK) as owner:
            with mock.patch.object(role_fixtures.runtime, 'serving_root', side_effect=self.callback):
                self.assertEqual(f.cli()[0], 76)
            owner.check()
            self.assertEqual(f.supervisor.STATE.read_bytes(), before)
        self.assertEqual(f.sent, [])
        f.popen.assert_not_called()

    def test_signal_during_failed_role_acquisition_preserves_other_owner(self):
        f = self.f
        before = f.supervisor.STATE.read_bytes()
        with f.gate.owned_lock(f.supervisor.LOCK) as owner:
            with mock.patch.object(role_fixtures.runtime, 'lock_path', side_effect=self.callback):
                self.assertEqual(f.cli()[0], 76)
            owner.check()
            self.assertEqual(f.supervisor.STATE.read_bytes(), before)
        self.assertEqual(f.sent, [])

    def test_owned_role_signal_publishes_then_resets_owner(self):
        f = self.f
        original = f.supervisor.atomic_json
        publications = []
        def publish(state):
            self.assert_canonical_owned()
            publications.append(state['status'])
            original(state)
        with (mock.patch.object(f.supervisor, 'wait_for_inputs', side_effect=self.callback),
              mock.patch.object(f.supervisor, 'atomic_json', side_effect=publish)):
            self.assertEqual(f.cli()[0], 76)
        self.assertEqual(publications, ['interrupted'])
        self.assertEqual(json.loads(f.supervisor.STATE.read_bytes())['signal'], signal.SIGTERM)
        with f.gate.owned_lock(f.supervisor.LOCK) as owner:
            owner.check()
            self.assert_unowned_signal_preserves()

    def test_completed_role_leaves_no_signal_publication_authority(self):
        f = self.f
        self.assertEqual(f.cli()[0], 0)
        self.assert_unowned_signal_preserves()
        with f.gate.owned_lock(f.supervisor.LOCK) as owner:
            owner.check()

    def test_retained_legacy_preflight_traceback_does_not_retain_lock(self):
        f = self.f
        kept = []
        def fail():
            raise RuntimeError('synthetic retained legacy preflight traceback')
        with mock.patch.object(f.supervisor, 'load_state', side_effect=fail):
            try:
                f.supervisor.main(['--gate', 'candidate-policy', '--migrate-passes'])
            except RuntimeError as error:
                self.assertIn('retained legacy', str(error))
                kept.append(error.__traceback__)
            else:
                self.fail('preflight must propagate its real exception')
        self.assertIsNotNone(kept[0])
        try:
            with f.gate.owned_lock(f.supervisor.LOCK) as owner:
                owner.check()
                self.assert_unowned_signal_preserves()
        except BlockingIOError:
            self.fail('retained preflight traceback retained the legacy lock descriptor')

    def test_unexpected_legacy_error_publishes_before_releasing_lock(self):
        f = self.f
        original = f.supervisor.atomic_json
        publications = []
        def publish(state):
            self.assert_canonical_owned()
            publications.append(state['status'])
            original(state)
        with (mock.patch.object(f.supervisor, 'adopt_legacy_step', return_value=False),
              mock.patch.object(f.supervisor, 'qualification_inputs_fingerprint',
                                side_effect=RuntimeError('synthetic unexpected legacy failure')),
              mock.patch.object(f.supervisor, 'atomic_json', side_effect=publish)):
            with self.assertRaisesRegex(RuntimeError, 'unexpected legacy'):
                f.supervisor.main(['--gate', 'candidate-policy'])
        self.assertEqual(publications, ['failed'])
        self.assertEqual(json.loads(f.supervisor.STATE.read_bytes())['status'], 'failed')
        self.assert_unowned_signal_preserves()
        with f.gate.owned_lock(f.supervisor.LOCK) as owner:
            owner.check()

    def test_legacy_busy_refusal_never_gains_signal_publication_authority(self):
        f = self.f
        before = f.supervisor.STATE.read_bytes()
        with f.gate.owned_lock(f.supervisor.LOCK) as owner:
            self.assertEqual(f.supervisor.main(['--gate', 'candidate-policy', '--migrate-passes']), 75)
            owner.check()
            self.assertEqual(f.supervisor.STATE.read_bytes(), before)
            self.assert_unowned_signal_preserves()


class RouterSourceBindingTests(unittest.TestCase):
    def setUp(self):
        self.f = role_fixtures.KernelExceptionTests('test_reviewed_kernel_only_cli_executes_bounded_cases_and_labels_receipts')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        target = self.f.root / 'binding' / 'qualification-supervisor'
        target.mkdir(parents=True)
        for name in ('hermes_role_runtime.py', 'qualification_cache.py',
                     'run_qualification.py', 'qualification_cgroup.py'):
            shutil.copyfile(HERE / name, target / name)
        policy = target.parent / 'candidate-qualification'
        policy.mkdir()
        for name in ('candidate_policy.py', 'gate_candidate_policy.py'):
            shutil.copyfile(HERE.parent / 'candidate-qualification' / name, policy / name)
        setattr(self.f.gate, 'HERE', target)
        self.source = target / 'qualification_cgroup.py'

    def test_router_membership_source_change_invalidates_cached_pass(self):
        f = self.f
        self.assertEqual(f.cli()[0], 0)
        self.source.write_bytes(self.source.read_bytes() + b'\n# synthetic input change\n')
        rc, result = f.cli()
        self.assertEqual(rc, 0)
        self.assertFalse(result['qualification_reused'])
        self.assertEqual(len(f.sent), 24)

    def test_missing_router_membership_source_refuses_without_inference(self):
        self.source.unlink()
        self.assertEqual(self.f.cli()[0], 75)
        self.assertEqual(self.f.sent, [])

    def test_late_router_membership_source_change_revokes_new_pass(self):
        f = self.f
        original = f.request
        def moving(*args, **kwargs):
            response = original(*args, **kwargs)
            if len(f.sent) == 1:
                self.source.write_bytes(self.source.read_bytes() + b'\n# synthetic late change\n')
            return response
        with mock.patch.object(f.gate, 'request', side_effect=moving):
            self.assertEqual(f.cli()[0], 76)
        self.assertEqual(len(f.sent), 1)
        record = f.store.read(f.gate.RECEIPT_GATE, 'heretic')
        assert record is not None
        self.assertIsNone(f.store.reuse(f.gate.RECEIPT_GATE, 'heretic', record['key']))
