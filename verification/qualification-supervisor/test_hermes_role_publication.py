"""Synthetic offline publication failures; never real-model qualification."""
from __future__ import annotations

import json
from pathlib import Path
import unittest
from unittest import mock

import qualification_cache as cache
import test_hermes_role_kernel_exception as fixtures


class RolePublicationTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.KernelExceptionTests('test_reviewed_kernel_only_cli_executes_bounded_cases_and_labels_receipts')
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()

    def assert_revoked_and_retest(self, rc, result, before):
        f = self.f
        self.assertEqual(rc, 76, result)
        record = f.store.read(f.gate.RECEIPT_GATE, 'heretic')
        # A deleted receipt is also ineligible; do not subscript None in probes.
        key = record['key'] if record else 'absent'
        fresh = cache.Store(f.store.root)
        self.assertIsNone(f.store.reuse(f.gate.RECEIPT_GATE, 'heretic', key))
        self.assertIsNone(fresh.reuse(f.gate.RECEIPT_GATE, 'heretic', key))
        with mock.patch.object(f.gate, 'Store', return_value=fresh):
            recovery_rc, recovery = f.cli()
        self.assertEqual(recovery_rc, 0, recovery)
        self.assertFalse(recovery['qualification_reused'])
        self.assertEqual(len(f.sent), before + 12)
        recovered = fresh.read(f.gate.RECEIPT_GATE, 'heretic')
        assert recovered is not None
        self.assertIsNotNone(cache.Store(f.store.root).reuse(f.gate.RECEIPT_GATE, 'heretic', recovered['key']))

    def test_persistent_directory_fsync_failure_after_pass_rename(self):
        f = self.f
        original = f.store._fsync_directory
        failed = []
        def fsync():
            record = f.store.read(f.gate.RECEIPT_GATE, 'heretic')
            if record and record['status'] == 'passed':
                failed.append(True)
                raise OSError('offline persistent pass-directory fsync failure')
            return original()
        with mock.patch.object(f.store, '_fsync_directory', side_effect=fsync):
            rc, result = f.cli()
        self.assertTrue(failed)
        self.assertEqual(len(f.sent), 12)
        self.assert_revoked_and_retest(rc, result, 12)

    def test_late_conflict_with_persistent_demotion_replace_failure(self):
        f = self.f
        original_publish, original_replace = f.store.publish, cache.os.replace
        conflicts = f.supervisor.conflicts.side_effect
        failed = []
        def publish(gate, model, key, result=None, components=None):
            answer = original_publish(gate, model, key, result, components)
            if gate == f.gate.RECEIPT_GATE and result and result.get('pass'):
                f.supervisor.conflicts.side_effect = lambda: [{'reason': 'inference'}]
            return answer
        def replace(source, target):
            if Path(target) == f.store.path(f.gate.RECEIPT_GATE, 'heretic'):
                record = json.loads(Path(source).read_bytes())
                if record['status'] == 'inconclusive':
                    failed.append(True)
                    raise OSError('offline persistent demotion replace failure')
            return original_replace(source, target)
        with (mock.patch.object(f.store, 'publish', side_effect=publish),
              mock.patch.object(cache.os, 'replace', side_effect=replace)):
            rc, result = f.cli()
        self.assertTrue(failed, 'must fail at real receipt replacement, not mocked cleanup')
        f.supervisor.conflicts.side_effect = conflicts
        self.assert_revoked_and_retest(rc, result, 12)

    def test_terminal_replace_failure_keeps_revocation_inside_canonical_lease(self):
        f = self.f
        original = f.supervisor.os.replace
        failed = []
        def replace(source, target):
            if Path(target) == f.supervisor.STATE:
                state = json.loads(Path(source).read_bytes())
                if state['status'] == 'role-qualification-passed':
                    with self.assertRaises(BlockingIOError):
                        with f.gate.owned_lock(f.root / 'canonical.lock'):
                            self.fail('terminal publisher lost canonical lease')
                    failed.append(True)
                    raise OSError('offline persistent terminal replace failure')
            return original(source, target)
        with mock.patch.object(f.supervisor.os, 'replace', side_effect=replace):
            rc, result = f.cli()
        self.assertTrue(failed)
        self.assert_revoked_and_retest(rc, result, 12)

    def test_terminal_directory_fsync_failure_after_state_rename(self):
        f = self.f
        original = f.supervisor.os.fsync
        failed = []
        def fsync(fd):
            try:
                path = Path(f'/proc/self/fd/{fd}').resolve()
                state = json.loads(f.supervisor.STATE.read_bytes())
            except (OSError, ValueError):
                state = {}
                path = None
            if path == f.supervisor.STATE.parent and state.get('status') == 'role-qualification-passed':
                failed.append(True)
                raise OSError('offline persistent terminal directory fsync failure')
            return original(fd)
        with mock.patch.object(f.supervisor.os, 'fsync', side_effect=fsync):
            rc, result = f.cli()
        self.assertTrue(failed)
        self.assert_revoked_and_retest(rc, result, 12)

    def test_failed_terminal_publication_on_reuse_revokes_without_dispatch(self):
        f = self.f
        self.assertEqual(f.cli()[0], 0)
        atomic = f.supervisor.atomic_json
        def fail(state):
            if state.get('status') == 'role-qualification-passed':
                raise OSError('offline terminal failure during cache reuse')
            return atomic(state)
        with mock.patch.object(f.supervisor, 'atomic_json', side_effect=fail):
            rc, result = f.cli()
        self.assertEqual(len(f.sent), 12)
        self.assert_revoked_and_retest(rc, result, 12)


class CachePublicationTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = cache.Store(Path(self.temp.name))

    def test_failed_forced_retest_publication_preserves_historical_pass_only(self):
        store = self.store
        first = {'pass': True, 'tag': 'historical'}
        cache.run_cached('g', 'm', 'k', lambda: first, store=store)
        replace = cache.os.replace
        def fail(source, target):
            if Path(target) == store.path('g', 'm') and json.loads(Path(source).read_bytes())['status'] == 'failed':
                raise OSError('offline persistent failed-verdict replace failure')
            return replace(source, target)
        with mock.patch.object(cache.os, 'replace', side_effect=fail), self.assertRaises(OSError):
            cache.run_cached('g', 'm', 'k', lambda: {'pass': False}, force=True, store=store)
        record = store.read('g', 'm')
        assert record is not None
        self.assertEqual(record['last_pass'], first)
        self.assertIsNone(cache.Store(store.root).reuse('g', 'm', 'k'))
        # A legitimate pre-dispatch refusal must not clear a prior failure fence.
        refusal = {'pass': False, 'outcome': 'blocked'}
        cache.run_cached('g', 'm', 'k', lambda: refusal, store=store)
        self.assertIsNone(cache.Store(store.root).reuse('g', 'm', 'k'))

    def test_success_is_not_reusable_during_publication_or_terminal_finalize(self):
        store = self.store
        seen = []
        fsync = store._fsync_directory
        def observe():
            record = store.read('g', 'm')
            if record and record['status'] == 'passed':
                seen.append(cache.Store(store.root).reuse('g', 'm', 'k'))
            return fsync()
        with mock.patch.object(store, '_fsync_directory', side_effect=observe):
            cache.run_cached('g', 'm', 'k', lambda: {'pass': True}, store=store)
        self.assertTrue(seen)
        self.assertEqual(seen, [None] * len(seen))
        self.assertIsNotNone(cache.Store(store.root).reuse('g', 'm', 'k'))

    def test_existing_fence_must_be_synced_before_retry_writes_or_dispatch(self):
        store = self.store
        cache.run_cached('g', 'm', 'k', lambda: {'pass': True}, store=store)
        fence = store.path('g', 'm').with_suffix('.pending')
        fence.write_text('{}')  # Simulate interrupted/unsynced fence creation.
        fsync = cache.os.fsync
        sent = []
        def fail(fd):
            if Path(f'/proc/self/fd/{fd}').resolve() == fence:
                raise OSError('offline persistent fence file fsync failure')
            return fsync(fd)
        with mock.patch.object(cache.os, 'fsync', side_effect=fail), self.assertRaises(OSError):
            cache.run_cached('g', 'm', 'k', lambda: sent.append(True) or {'pass': True},
                             store=cache.Store(store.root))
        self.assertEqual(sent, [])

    def test_failed_running_replace_does_not_resurrect_old_pass_on_refusal(self):
        store = self.store
        first = {'pass': True, 'tag': 'historical'}
        cache.run_cached('g', 'm', 'k', lambda: first, store=store)
        replace = cache.os.replace
        sent = []
        def fail(source, target):
            if Path(target) == store.path('g', 'm'):
                raise OSError('offline persistent initial running replace failure')
            return replace(source, target)
        with mock.patch.object(cache.os, 'replace', side_effect=fail), self.assertRaises(OSError):
            cache.run_cached('g', 'm', 'k', lambda: sent.append(True), force=True, store=store)
        self.assertEqual(sent, [])
        self.assertIsNone(cache.Store(store.root).reuse('g', 'm', 'k'))
        cache.run_cached('g', 'm', 'k', lambda: {'pass': False, 'outcome': 'blocked'}, store=cache.Store(store.root))
        self.assertIsNone(cache.Store(store.root).reuse('g', 'm', 'k'))
        cache.run_cached('g', 'm', 'k', lambda: {'pass': False}, store=cache.Store(store.root))
        record = store.read('g', 'm')
        assert record is not None
        self.assertEqual(record['last_pass'], first)


if __name__ == '__main__':
    unittest.main()
