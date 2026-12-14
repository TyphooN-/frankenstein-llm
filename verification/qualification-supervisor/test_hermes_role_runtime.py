"""Disposable Linux proc/files only: never inspect or contact a live server."""
import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


def load_runtime():
    spec = importlib.util.spec_from_file_location('role_runtime_test', HERE / 'hermes_role_runtime.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proc = self.root / 'proc'
        self.entry = self.proc / '1234'
        self.entry.mkdir(parents=True)
        self.exe = self.root / 'llama-server'
        self.lib = self.root / 'libllama.so'
        self.exe.write_bytes(b'actual live executable')
        self.lib.write_bytes(b'actual live library')
        (self.entry / 'exe').symlink_to(self.exe)
        (self.entry / 'comm').write_text('llama-server\n')
        (self.entry / 'cgroup').write_text('0::/user.slice/llama-router.service\n')
        fields = ['S', '100'] + ['0'] * 17 + ['991'] + ['0'] * 30
        (self.entry / 'stat').write_text('1234 (llama-server) ' + ' '.join(fields))
        self.maps()
        self.runtime = load_runtime()

    def maps(self, deleted=False, wrong_inode=False):
        st = self.lib.stat()
        line = f"100-200 r-xp 00000000 {os.major(st.st_dev):02x}:{os.minor(st.st_dev):02x} {st.st_ino + int(wrong_inode)} {self.lib}"
        (self.entry / 'maps').write_text(line + (' (deleted)' if deleted else '') + '\n')

    def test_fingerprints_actual_executable_and_all_mapped_libraries(self):
        identity = self.runtime.process_identity(1234, self.proc)
        self.assertEqual(identity['pid'], 1234)
        self.assertEqual(identity['start_ticks'], '991')
        self.assertEqual(identity['executable']['sha256'], hashlib.sha256(self.exe.read_bytes()).hexdigest())
        self.assertEqual(identity['libraries'][0]['sha256'], hashlib.sha256(self.lib.read_bytes()).hexdigest())
        self.assertNotIn('repository_binary', identity)
        self.lib.write_bytes(b'changed live library')
        self.assertNotEqual(identity, self.runtime.process_identity(1234, self.proc))
        self.exe.write_bytes(b'changed live executable')
        self.assertNotEqual(identity, self.runtime.process_identity(1234, self.proc))

    def test_cpu_accounting_changes_do_not_change_process_identity(self):
        from unittest import mock
        before = self.runtime.process_fields(self.entry)
        after = list(before)
        after[0] = 'R'
        after[11] = '12345'
        after[21] = '67890'
        with mock.patch.object(self.runtime, 'process_fields', side_effect=[before, after]):
            identity = self.runtime.process_identity(1234, self.proc)
        self.assertEqual(identity['start_ticks'], '991')

    def test_unreadable_deleted_or_replaced_provenance_refuses(self):
        for kwargs in ({'deleted': True}, {'wrong_inode': True}):
            self.maps(**kwargs)
            with self.subTest(kwargs=kwargs), self.assertRaises((OSError, ValueError)):
                self.runtime.process_identity(1234, self.proc)
        self.maps()
        (self.entry / 'cgroup').write_text('0::/unmanaged\n')
        with self.assertRaises(ValueError):
            self.runtime.process_identity(1234, self.proc)

    def test_live_preset_requires_exact_effective_disk_preset(self):
        expected = {'model': '/weights.gguf', 'parallel': '1', 'load-mode': 'none', 'jinja': '1'}
        self.assertEqual(self.runtime.live_preset('[heretic]\nmodel=/weights.gguf\nparallel=1\nload-mode=none\njinja=1\n', 'heretic', expected), expected)
        for ini in ('[other]\nmodel=/weights.gguf\n',
                    '[heretic]\nmodel=/different.gguf\nparallel=1\nload-mode=none\njinja=1\n',
                    '[heretic]\nmodel=/weights.gguf\nparallel=2\nload-mode=none\njinja=1\n'):
            with self.subTest(ini=ini), self.assertRaises(ValueError):
                self.runtime.live_preset(ini, 'heretic', expected)

    def test_worktree_resolves_primary_cooperative_lock(self):
        # Real git-common-dir lookup, but only in disposable metadata. Never
        # resolve or inspect the operator's primary checkout to test isolation.
        primary = self.root / 'primary'
        common = primary / '.git'
        (common / 'objects').mkdir(parents=True)
        (common / 'refs').mkdir()
        (common / 'HEAD').write_text('ref: refs/heads/offline\n')
        (common / 'config').write_text('[core]\nrepositoryformatversion = 0\nbare = false\n')
        candidate = self.root / 'candidate'
        candidate.mkdir()
        metadata = common / 'worktrees' / 'candidate'
        metadata.mkdir(parents=True)
        (metadata / 'HEAD').write_text('0' * 40 + '\n')
        (metadata / 'commondir').write_text('../..\n')
        (metadata / 'gitdir').write_text(str(candidate / '.git') + '\n')
        (candidate / '.git').write_text('gitdir: ' + str(metadata) + '\n')
        self.assertEqual(self.runtime.serving_root(primary), primary)
        resolved = self.runtime.serving_root(candidate)
        self.assertEqual(resolved, primary)
        canonical = primary / 'verification/qualification-supervisor/qualification.lock'
        self.assertEqual(self.runtime.lock_path(resolved), canonical)
        canonical.parent.mkdir(parents=True)
        import hermes_role_gate as gate
        with gate.owned_lock(canonical):
            with self.assertRaises(BlockingIOError):
                with gate.owned_lock(self.runtime.lock_path(self.runtime.serving_root(candidate))):
                    self.fail('worktree bypassed the canonical cooperative lock')


class ObservationTests(ProvenanceTests):
    def setUp(self):
        super().setUp()
        self.router = self.proc / '100'
        self.router.mkdir()
        for name in ('comm', 'cgroup', 'maps'):
            (self.router / name).write_bytes((self.entry / name).read_bytes())
        (self.router / 'exe').symlink_to(self.exe)
        fields = ['S', '1'] + ['0'] * 17 + ['887'] + ['0'] * 30
        (self.router / 'stat').write_text('100 (llama-server) ' + ' '.join(fields))
        (self.router / 'cmdline').write_bytes(str(self.exe).encode() + b'\0--port\08080\0')
        self.argv = [str(self.exe), '--model', str(self.root / 'weights.gguf'), '--alias', 'heretic']
        (self.entry / 'cmdline').write_bytes(b'\0'.join(x.encode() for x in self.argv) + b'\0')
        (self.router / 'fd').mkdir()
        (self.router / 'fd' / '3').symlink_to('socket:[9999]')
        (self.proc / 'net').mkdir()
        (self.proc / 'net' / 'tcp').write_text('header\n0: 0100007F:1F90 00000000:0000 0A 0:0 0:0 0 1000 0 9999\n')
        (self.root / 'weights.gguf').write_bytes(b'offline weight fixture')
        st = (self.root / 'weights.gguf').stat()
        with (self.entry / 'maps').open('a') as handle:
            handle.write(f'200-300 r--p 00000000 {os.major(st.st_dev):02x}:{os.minor(st.st_dev):02x} {st.st_ino} {self.root / "weights.gguf"}\n')
        (self.root / 'llama-models.ini').write_text('[*]\nparallel=1\nload-mode=none\n[heretic]\nmodel=' + str(self.root / 'weights.gguf') + '\n')
        import hermes_role_gate as gate
        cases = gate.load_cases()
        self.callers = {}
        for relative in cases['caller_sources']:
            p = self.root / 'hermes' / relative
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('offline caller fixture ' + relative)
            self.callers[relative] = hashlib.sha256(p.read_bytes()).hexdigest()
        self.metadata = {'data': [{'id': 'heretic', 'architecture': {'input_modalities': ['text']},
                          'status': {'value': 'loaded', 'args': self.argv, 'preset':
                          '[heretic]\nparallel=1\nload-mode=none\nmodel=' + str(self.root / 'weights.gguf') + '\n'}}]}
        self.props = {'default_generation_settings': {'seed': 42, 'params': {'temperature': 0.8}},
                      'model_alias': 'heretic', 'model_path': str(self.root / 'weights.gguf'),
                      'chat_template': 'offline template', 'total_slots': 1}

    def observe(self):
        from unittest import mock
        with mock.patch.object(self.runtime, 'caller_contract', return_value=self.callers):
            return self.runtime.observe_serving(self.root, self.root / 'hermes', 'heretic',
                       lambda path: self.metadata if path == '/models' else self.props, proc_root=self.proc)

    def test_consumer_binds_router_listener_child_argv_weights_and_generation(self):
        original = self.observe()
        self.assertEqual(original['router']['pid'], 100)
        self.assertEqual(original['child']['pid'], 1234)
        self.props['default_generation_settings']['seed'] = 99
        self.assertNotEqual(original, self.observe())
        (self.root / 'weights.gguf').write_bytes(b'changed offline weight fixture')
        self.assertNotEqual(original, self.observe())
        self.metadata['data'][0]['status']['args'] = ['wrong']
        with self.assertRaises(ValueError):
            self.observe()

    def test_unloaded_foreign_preset_or_listener_cannot_be_admitted(self):
        import copy
        pristine = copy.deepcopy(self.metadata)
        for mutate in ('unloaded', 'preset', 'foreign'):
            self.metadata = copy.deepcopy(pristine)
            row = self.metadata['data'][0]
            if mutate == 'unloaded':
                row['status']['value'] = 'unloaded'
            elif mutate == 'preset':
                row['status']['preset'] = '[heretic]\nmodel=/foreign\n'
            else:
                self.metadata['data'].append(dict(row, id='other'))
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                self.observe()
        self.metadata = pristine
        (self.router / 'fd' / '3').unlink()
        with self.assertRaises(ValueError):
            self.observe()

    def test_props_model_binding_and_missing_template_are_refused(self):
        for field, value in (('model_path', '/foreign'), ('model_alias', 'other'),
                             ('chat_template', ''), ('total_slots', 2)):
            original = self.props.get(field)
            self.props[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.observe()
            if original is None:
                del self.props[field]
            else:
                self.props[field] = original

    def test_caller_contract_checks_declared_content_hashes(self):
        with self.assertRaises(ValueError):
            self.runtime.caller_contract(self.root / 'hermes')


class CallerIdentityTests(unittest.TestCase):
    def test_identical_bytes_replaced_inode_revokes_caller_identity(self):
        from unittest import mock
        import hermes_role_gate as gate
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'caller.py'
            source.write_bytes(b'offline caller')
            cases = {'caller_sources': {'caller.py': hashlib.sha256(source.read_bytes()).hexdigest()}}
            runtime = load_runtime()
            with mock.patch.object(gate, 'load_cases', return_value=cases):
                before = runtime.caller_contract(root)
                replacement = root / 'replacement.py'
                replacement.write_bytes(source.read_bytes())
                os.utime(replacement, ns=(source.stat().st_atime_ns, source.stat().st_mtime_ns))
                replacement.replace(source)
                after = runtime.caller_contract(root)
            self.assertNotEqual(before, after)

    def test_identical_hardlinked_caller_at_other_root_has_distinct_identity(self):
        from unittest import mock
        import hermes_role_gate as gate
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first, second = root / 'first', root / 'second'
            first.mkdir()
            second.mkdir()
            source = first / 'caller.py'
            source.write_bytes(b'offline caller')
            (second / 'caller.py').hardlink_to(source)
            cases = {'caller_sources': {'caller.py': hashlib.sha256(source.read_bytes()).hexdigest()}}
            runtime = load_runtime()
            with mock.patch.object(gate, 'load_cases', return_value=cases):
                self.assertNotEqual(runtime.caller_contract(first), runtime.caller_contract(second))


if __name__ == '__main__':
    unittest.main()
