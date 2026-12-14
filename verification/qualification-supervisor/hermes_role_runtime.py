"""Reduced read-only serving provenance, not advisory reservation evidence.

Never read environment/credentials. Only managed llama-server process argv is
inspected; it is hashed, not dumped. Deleted/unresolvable mappings fail closed.
"""
from __future__ import annotations

import configparser
import copy
import hashlib
import os
from pathlib import Path
import subprocess

from qualification_cgroup import cgroup_has_unit
from qualification_cache import digest


def serving_root(checkout):
    result = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                            cwd=checkout, check=True, capture_output=True, text=True, timeout=15)
    common = Path(result.stdout.strip()).resolve(strict=True)
    if common.name != '.git':
        raise ValueError('cannot establish canonical serving checkout')
    return common.parent


def lock_path(root):
    return Path(root) / 'verification/qualification-supervisor/qualification.lock'


def bounded_read(path, cap=2 << 20):
    with Path(path).open('rb') as handle:
        raw = handle.read(cap + 1)
    if len(raw) > cap:
        raise ValueError('metadata exceeds bound')
    return raw


def content_identity(path):
    path = Path(path)
    before = path.stat()
    if not path.is_file():
        raise ValueError('not a regular provenance input')
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        opened = os.fstat(handle.fileno())
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
        after = os.fstat(handle.fileno())
    def stamp(st):
        return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    if stamp(before) != stamp(opened) or stamp(after) != stamp(path.stat()) or stamp(opened) != stamp(after):
        raise ValueError('provenance input changed while fingerprinting')
    return {'path': str(path), 'sha256': digest.hexdigest(), 'device': before.st_dev,
            'inode': before.st_ino, 'size': before.st_size,
            'mtime_ns': before.st_mtime_ns, 'ctime_ns': before.st_ctime_ns}


def process_fields(entry):
    raw = bounded_read(entry / 'stat', 8192).decode('utf-8')
    fields = raw.rsplit(')', 1)[1].split()
    if len(fields) < 20 or fields[0] in ('Z', 'X'):
        raise ValueError('invalid live process')
    return fields


def btrfs_mapping_device(entry, path, stat_device):
    # Btrfs stat uses a subvolume device; maps uses the mounted superblock.
    # Require the same namespace and its exact mount, not just a matching inode.
    own_namespace = entry.parent / 'self/ns/mnt'
    namespace = entry / 'ns/mnt'
    if not namespace.samefile(own_namespace):
        raise ValueError('mapped provenance uses another mount namespace')
    namespace_before = namespace.stat()
    raw = bounded_read(entry / 'mountinfo')
    target = Path(path).resolve(strict=True)
    candidates = []
    for line in raw.decode('utf-8').splitlines():
        fields = line.split()
        if len(fields) < 10 or '-' not in fields[6:]:
            raise ValueError('malformed provenance mountinfo')
        separator = fields.index('-', 6)
        if len(fields) != separator + 4:
            raise ValueError('malformed provenance filesystem record')
        name = fields[4]
        for escaped, value in (('\\040', ' '), ('\\011', '\t'),
                               ('\\012', '\n'), ('\\134', '\\')):
            name = name.replace(escaped, value)
        mountpoint = Path(name)
        if not mountpoint.is_absolute():
            raise ValueError('nonabsolute provenance mountpoint')
        if target == mountpoint or mountpoint in target.parents:
            candidates.append((len(mountpoint.parts), mountpoint, fields, separator))
    if not candidates:
        raise ValueError('no mount for mapped provenance')
    depth = max(candidate[0] for candidate in candidates)
    selected = [candidate for candidate in candidates if candidate[0] == depth]
    if len(selected) != 1:
        raise ValueError('ambiguous mapped provenance mount')
    _, mountpoint, fields, separator = selected[0]
    if fields[separator + 1] != 'btrfs' or mountpoint.stat().st_dev != stat_device:
        raise ValueError('device mismatch is not a verified Btrfs subvolume')
    major, minor = (int(value, 10) for value in fields[2].split(':'))
    after = namespace.stat()
    if (bounded_read(entry / 'mountinfo') != raw
            or (after.st_dev, after.st_ino) != (namespace_before.st_dev, namespace_before.st_ino)
            or not namespace.samefile(own_namespace)):
        raise ValueError('provenance mount topology changed')
    return os.makedev(major, minor)


def mapped_files(entry):
    found = {}
    for line in bounded_read(entry / 'maps').decode('utf-8').splitlines():
        fields = line.split(None, 5)
        if len(fields) < 6 or not fields[5].startswith('/'):
            continue
        path = fields[5]
        if path.endswith(' (deleted)'):
            raise ValueError('deleted mapped provenance')
        major, minor = (int(x, 16) for x in fields[3].split(':'))
        st = Path(path).stat()
        device = os.makedev(major, minor)
        if st.st_ino != int(fields[4]):
            raise ValueError('mapped file no longer matches disk inode')
        if st.st_dev != device:
            if btrfs_mapping_device(entry, path, st.st_dev) != device:
                raise ValueError('mapped file no longer matches filesystem device')
            # Only a kernel-held mapped object proves which subvolume was mapped.
            # Equal inode numbers on one Btrfs superblock are insufficient.
            mapped = (entry / 'map_files' / fields[0]).stat()
            if (mapped.st_dev, mapped.st_ino) != (st.st_dev, st.st_ino):
                raise ValueError('disk file no longer matches actual mapped object')
        found[path] = fields[1]
    if len(found) > 512:
        raise ValueError('too many provenance mappings')
    return found


def process_identity(pid, proc_root=Path('/proc')):
    if type(pid) is not int or pid <= 0:
        raise ValueError('invalid runtime pid')
    entry = Path(proc_root) / str(pid)
    if (bounded_read(entry / 'comm', 128).strip() != b'llama-server'
            or not cgroup_has_unit(bounded_read(entry / 'cgroup', 8192).decode(), 'llama-router.service')):
        raise ValueError('not a managed router runtime')
    fields = process_fields(entry)
    exe = os.readlink(entry / 'exe')
    if not exe.startswith('/') or exe.endswith(' (deleted)') or not (entry / 'exe').samefile(exe):
        raise ValueError('unresolved actual runtime executable')
    libraries = [content_identity(path) for path, permissions in sorted(mapped_files(entry).items())
                 if '.so' in Path(path).name or 'x' in permissions and path != exe]
    if not libraries:
        raise ValueError('necessary library provenance missing')
    result = {'pid': pid, 'parent_pid': int(fields[1]), 'start_ticks': fields[19],
              'executable': content_identity(exe), 'libraries': libraries}
    after = process_fields(entry)
    if ((after[1], after[19]) != (fields[1], fields[19])
            or not (entry / 'exe').samefile(exe)):
        raise ValueError('runtime process changed while fingerprinting')
    return result


def live_preset(ini, model, expected):
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(ini)
    if config.sections() != [model] or dict(config[model]) != expected:
        raise ValueError('live in-memory preset does not equal pinned effective preset')
    return dict(config[model])


def caller_contract(root):
    from hermes_role_gate import load_cases
    result = {}
    for relative, expected in load_cases()['caller_sources'].items():
        actual = content_identity(Path(root) / relative)
        if actual['sha256'] != expected:
            raise ValueError('Hermes caller implementation differs from frozen case contract')
        # Commit ALL path/inode/timestamp/content fields, without repeating long
        # absolute paths in every row of the separately bounded admission JSON.
        # Root aliases and same-content replacements still invalidate receipts.
        result[relative] = {'sha256': actual['sha256'], 'identity_sha256': digest(actual)}
    return result


def listener_owner(proc_root, processes):
    # Join the exact literal-loopback LISTEN inode to a managed runtime fd.
    rows = bounded_read(Path(proc_root) / 'net/tcp').decode().splitlines()[1:]
    inodes = [line.split()[9] for line in rows if len(line.split()) >= 10
              and line.split()[1] == '0100007F:1F90' and line.split()[3] == '0A']
    if len(inodes) != 1:
        raise ValueError('cannot establish unique literal-loopback router listener')
    owners = []
    for pid in processes:
        fdroot = Path(proc_root) / str(pid) / 'fd'
        if not fdroot.exists():
            continue
        for fd in fdroot.iterdir():
            try:
                if os.readlink(fd) == 'socket:[' + inodes[0] + ']':
                    owners.append(pid)
                    break
            except FileNotFoundError:
                continue
    if len(owners) != 1:
        raise ValueError('listener has no unique managed router owner')
    return owners[0]


def observe_serving(root, hermes_source, model, get, *, proc_root=Path('/proc')):
    from qualification_cache import file_identity, digest
    import re
    root = Path(root)
    # Root is selected through the consumer, not by monkeypatching cache.ROOT.
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(bounded_read(root / 'llama-models.ini').decode())
    if model not in config:
        raise ValueError('unknown pinned model')
    expected = dict(config['*']) if '*' in config else {}
    expected.update(config[model])
    if ('mmproj' in expected or expected.get('parallel') != '1'
            or expected.get('load-mode') != 'none'):
        raise ValueError('role gate requires a single-slot text-only no-load preset')
    metadata = get('/models')
    rows = metadata['data']
    if not isinstance(rows, list) or len(rows) > 256:
        raise ValueError('invalid router model inventory')
    selected = [row for row in rows if row.get('id') == model]
    active = [row for row in rows if row.get('status', {}).get('value') != 'unloaded']
    if len(selected) != 1 or active != selected:
        raise ValueError('candidate must be the only resident model; no load or switching')
    row = selected[0]
    status = row['status']
    if (status['value'] != 'loaded' or row['architecture']['input_modalities'] != ['text']):
        raise ValueError('candidate is not resident text-only')
    live_preset(status['preset'], model, expected)
    args = status['args']
    if not isinstance(args, list) or not args or not all(isinstance(a, str) for a in args):
        raise ValueError('unresolved actual model argv')
    processes = {}
    for entry in sorted(Path(proc_root).iterdir()):
        if not entry.name.isdigit():
            continue
        try:
            if bounded_read(entry / 'comm', 128).strip() != b'llama-server':
                continue
            group = bounded_read(entry / 'cgroup', 8192).decode()
            if not any(part == 'llama-router.service' for part in group.strip().split('/')):
                continue
            processes[int(entry.name)] = process_fields(entry)
        except FileNotFoundError:
            continue
    router_pid = listener_owner(proc_root, processes)
    children = [pid for pid, fields in processes.items() if int(fields[1]) == router_pid]
    if len(children) != 1:
        raise ValueError('ambiguous actual serving child')
    child_pid = children[0]
    child_entry = Path(proc_root) / str(child_pid)
    argv = bounded_read(child_entry / 'cmdline', 131072).rstrip(b'\0').decode().split('\0')
    if argv != args:
        raise ValueError('router model args do not equal actual child argv')
    mappings = mapped_files(child_entry)
    artifacts = []
    for name in ('model', 'chat-template-file'):
        if name not in expected:
            continue
        path = Path(expected[name])
        if not path.is_absolute():
            path = root / path
        paths = [path]
        match = re.search(r'-\d{5}-of-(\d{5})\.gguf$', path.name)
        if match:
            count = int(match[1])
            if not 1 <= count <= 128:
                raise ValueError('unbounded split artifacts')
            paths = [path.with_name(re.sub(r'-\d{5}-of-', f'-{i:05d}-of-', path.name))
                     for i in range(1, count + 1)]
        for artifact in paths:
            if name == 'model' and str(artifact.resolve(strict=True)) not in mappings:
                raise ValueError('weights are not mapped by the actual serving child')
            artifacts.append(file_identity(artifact))
    if not artifacts or 'model' not in expected:
        raise ValueError('missing actual serving artifacts')
    props = get('/props?model=' + model + '&autoload=false')
    if (not isinstance(props, dict) or type(props.get('total_slots')) is not int or props['total_slots'] != 1
            or props.get('model_alias') != model or props.get('model_path') != expected['model']
            or not isinstance(props.get('default_generation_settings'), dict)
            or not props['default_generation_settings']
            or not isinstance(props.get('chat_template'), str) or not props['chat_template']):
        raise ValueError('missing served generation/template contract')
    router = process_identity(router_pid, proc_root)
    child = process_identity(child_pid, proc_root)
    if child['parent_pid'] != router['pid']:
        raise ValueError('serving parent relationship changed')
    return {'schema': 'hermes-role-serving/1', 'endpoint': 'http://127.0.0.1:8080',
            'model': model, 'router': router, 'child': child,
            'argv_sha256': digest(args), 'preset': expected, 'artifacts': artifacts,
            'generation': copy.deepcopy(props['default_generation_settings']),
            'template_sha256': digest(props['chat_template']),
            'callers': caller_contract(hermes_source)}
