"""Offline proc/mount fixtures for kernel versus Btrfs stat device identity."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


class MountIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proc = self.root / 'proc'
        self.entry = self.proc / '42'
        (self.entry / 'ns').mkdir(parents=True)
        (self.proc / 'self/ns').mkdir(parents=True)
        self.namespace = self.root / 'mount-namespace'
        self.namespace.write_text('offline namespace identity')
        (self.entry / 'ns/mnt').symlink_to(self.namespace)
        (self.proc / 'self/ns/mnt').symlink_to(self.namespace)
        self.lib = self.root / 'libtest.so'
        self.lib.write_bytes(b'offline library bytes')
        (self.entry / 'map_files').mkdir()
        (self.entry / 'map_files/100-200').symlink_to(self.lib)
        self.device = os.makedev(0, 32)
        if self.device == self.lib.stat().st_dev:
            self.device = os.makedev(0, 33)
        self.mountpoint = str(self.root)
        self.write_mount()
        self.write_maps()
        spec = importlib.util.spec_from_file_location('mount_runtime_test', HERE / 'hermes_role_runtime.py')
        assert spec is not None and spec.loader is not None
        self.runtime = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.runtime)

    def write_maps(self, *, inode=None, path=None, device=None):
        path = path or self.lib
        device = self.device if device is None else device
        inode = path.stat().st_ino if inode is None else inode
        reference = self.entry / 'map_files/100-200'
        reference.unlink()
        reference.symlink_to(path)
        (self.entry / 'maps').write_text(
            f'100-200 r-xp 00000000 {os.major(device):02x}:{os.minor(device):02x} {inode} {path}\n')

    def write_mount(self, *, fstype='btrfs', device=None, mountpoint=None):
        device = self.device if device is None else device
        mountpoint = self.mountpoint if mountpoint is None else mountpoint
        (self.entry / 'mountinfo').write_text(
            f'24 10 {os.major(device)}:{os.minor(device)} /@fixture {mountpoint} rw - {fstype} /dev/offline rw\n')

    def test_btrfs_mount_device_accepts_identical_inode_with_synthetic_stat_device(self):
        self.assertNotEqual(self.lib.stat().st_dev, self.device)
        self.assertEqual(self.runtime.mapped_files(self.entry), {str(self.lib): 'r-xp'})

    def prepare_consumer(self):
        (self.entry / 'comm').write_text('llama-server\n')
        (self.entry / 'cgroup').write_text('0::/user.slice/llama-router.service\n')
        executable = self.root / 'llama-server'
        executable.write_bytes(b'offline executable fixture')
        (self.entry / 'exe').symlink_to(executable)
        fields = ['0'] * 20
        fields[1] = '1'
        fields[19] = '1234'
        return fields

    def test_snapshot_same_inode_different_mapped_subvolume_rejected_by_consumer(self):
        from unittest import mock
        from types import SimpleNamespace
        original = Path.stat
        reference = self.entry / 'map_files/100-200'
        inode = self.lib.stat().st_ino
        different_device = os.makedev(0, 241)
        self.assertNotEqual(different_device, self.lib.stat().st_dev)
        fields = self.prepare_consumer()
        def snapshot_stat(path, *args, **kwargs):
            if path == reference:
                return SimpleNamespace(st_dev=different_device, st_ino=inode)
            return original(path, *args, **kwargs)
        with mock.patch.object(Path, 'stat', snapshot_stat), \
                mock.patch.object(self.runtime, 'process_fields', return_value=fields), \
                mock.patch.object(self.runtime, 'content_identity', wraps=self.runtime.content_identity) as fingerprint:
            with self.assertRaisesRegex(ValueError, 'mapped object'):
                self.runtime.process_identity(42, self.proc)
            fingerprint.assert_not_called()

    def test_unavailable_mapped_reference_refuses_before_fingerprinting(self):
        from unittest import mock
        original = Path.stat
        reference = self.entry / 'map_files/100-200'
        fields = self.prepare_consumer()
        def inaccessible(path, *args, **kwargs):
            if path == reference:
                raise PermissionError(1, 'mapped object access denied')
            return original(path, *args, **kwargs)
        with mock.patch.object(Path, 'stat', inaccessible), \
                mock.patch.object(self.runtime, 'process_fields', return_value=fields), \
                mock.patch.object(self.runtime, 'content_identity', wraps=self.runtime.content_identity) as fingerprint:
            with self.assertRaises(PermissionError):
                self.runtime.process_identity(42, self.proc)
            fingerprint.assert_not_called()

    def test_wrong_inode_is_never_accepted_by_mount_fallback(self):
        self.write_maps(inode=self.lib.stat().st_ino + 1)
        with self.assertRaisesRegex(ValueError, 'disk inode'):
            self.runtime.mapped_files(self.entry)

    def test_non_btrfs_device_mismatch_remains_rejected(self):
        self.write_mount(fstype='ext4')
        with self.assertRaisesRegex(ValueError, 'verified Btrfs'):
            self.runtime.mapped_files(self.entry)

    def test_wrong_canonical_mount_device_is_rejected(self):
        self.write_mount(device=os.makedev(0, 91))
        with self.assertRaisesRegex(ValueError, 'filesystem device'):
            self.runtime.mapped_files(self.entry)

    def test_another_mount_namespace_is_rejected(self):
        different = self.root / 'different-namespace'
        different.write_text('another namespace')
        (self.entry / 'ns/mnt').unlink()
        (self.entry / 'ns/mnt').symlink_to(different)
        with self.assertRaisesRegex(ValueError, 'another mount namespace'):
            self.runtime.mapped_files(self.entry)

    def test_ambiguous_mountpoint_is_rejected(self):
        path = self.entry / 'mountinfo'
        path.write_text(path.read_text() * 2)
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            self.runtime.mapped_files(self.entry)

    def test_malformed_or_unresolved_mountinfo_is_rejected(self):
        for content in ('invalid mount metadata\n', '',
                        '24 10 0:32 /fixture relative rw - btrfs /dev/offline rw\n'):
            (self.entry / 'mountinfo').write_text(content)
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.runtime.mapped_files(self.entry)

    def test_missing_namespace_metadata_is_rejected(self):
        (self.entry / 'ns/mnt').unlink()
        with self.assertRaises(OSError):
            self.runtime.mapped_files(self.entry)

    def test_topology_change_during_observation_is_rejected(self):
        from unittest import mock
        original = self.runtime.bounded_read
        calls = []
        def changing(path, *args):
            value = original(path, *args)
            if Path(path).name == 'mountinfo':
                calls.append(path)
                if len(calls) == 2:
                    return value + b'\n'
            return value
        with mock.patch.object(self.runtime, 'bounded_read', side_effect=changing):
            with self.assertRaisesRegex(ValueError, 'topology changed'):
                self.runtime.mapped_files(self.entry)
        self.assertEqual(len(calls), 2)

    def test_mountpoint_prefix_collision_is_not_a_match(self):
        self.write_mount(mountpoint=str(self.root) + '-foreign')
        with self.assertRaisesRegex(ValueError, 'no mount'):
            self.runtime.mapped_files(self.entry)

    def test_deepest_mountpoint_wins_over_btrfs_parent(self):
        parent = self.root / 'nested'
        parent.mkdir()
        nested = parent / 'libnested.so'
        nested.write_bytes(b'nested fixture')
        self.write_maps(path=nested)
        raw = (self.entry / 'mountinfo').read_text()
        (self.entry / 'mountinfo').write_text(raw +
            f'25 24 0:91 /nested {parent} rw - ext4 /dev/foreign rw\n')
        with self.assertRaisesRegex(ValueError, 'verified Btrfs'):
            self.runtime.mapped_files(self.entry)

    def test_escaped_space_mountpoint_is_resolved(self):
        spaced = self.root / 'directory with spaces'
        spaced.mkdir()
        library = spaced / 'libspaces.so'
        library.write_bytes(b'space fixture')
        self.write_maps(path=library)
        self.write_mount(mountpoint=str(spaced).replace(' ', '\\040'))
        self.assertEqual(self.runtime.mapped_files(self.entry), {str(library): 'r-xp'})



if __name__ == '__main__':
    unittest.main()
