"""CUS follow-up: source decisions against effect-free lifecycle schedules only."""
import ast
import builtins
import errno
import json
import math
from pathlib import Path
import signal
from types import SimpleNamespace

import pytest

from test_operator_runs import m, runnable_benchmark
from test_run_custody import (Kernel, LEADER, NATIVE_ROWS, PARENT, Proc,
                              group_member, healthy_storage, moved_member, run_execute)


@pytest.mark.parametrize('moment', ['control', 'constructor-oserror', 'creation-unknown',
                                    'stdout-close', 'stderr-close', 'dispatch-record'])
def test_cus1_creation_adoption_close_and_receipt_are_distinct(
        tmp_path, monkeypatch, capsys, moment):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    open_path, popen, publish = Path.open, kernel.popen, m.publish
    snapshots = []

    def capture(target, report):
        snapshots.append(json.loads(json.dumps(report)))
        if moment == 'dispatch-record' and report['status'] == 'running' and len(snapshots) == 2:
            kernel.events.append(('dispatch-record-refused',))
            raise OSError(errno.EIO, 'synthetic dispatch record refusal')
        return publish(target, report)

    def creation(cmd, **kwargs):
        if moment == 'constructor-oserror':
            kernel.events.append(('constructor-refused-before-creation',))
            raise OSError(errno.ENOENT, 'synthetic exec refusal; constructor cleaned up')
        child = popen(cmd, **kwargs)
        kernel.events.append(('creation-effect', LEADER))
        if moment == 'creation-unknown':
            # An explicitly indeterminate constructor seam, not a claim that
            # arbitrary post-fork/MemoryError failures have no live child.
            raise RuntimeError('synthetic creation effect without returned handle')
        kernel.events.append(('returned-handle', LEADER))
        return child

    class Stdio:
        def __init__(self, handle, name):
            self.handle, self.name = handle, name

        def __enter__(self):
            return self.handle.__enter__()

        def __exit__(self, *exception):
            result = self.handle.__exit__(*exception)
            kernel.events.append(('stdio-close', self.name))
            if moment == self.name.removesuffix('.log') + '-close':
                raise OSError(errno.EIO, 'synthetic post-return stdio close refusal')
            return result

    def stdio(path, *args, **kwargs):
        handle = open_path(path, *args, **kwargs)
        return Stdio(handle, path.name) if path.name in ('stdout.log', 'stderr.log') else handle

    monkeypatch.setattr(m, 'publish', capture)
    monkeypatch.setattr(m.subprocess, 'Popen', creation)
    monkeypatch.setattr(Path, 'open', stdio)
    code, report = run_execute(kernel, tmp_path)
    err = capsys.readouterr().err
    if moment == 'constructor-oserror':
        assert (code, report['status'], report['custody']['state']) == (1, 'failed', 'not-dispatched')
        assert kernel.leader is None and kernel.popen_calls == []
        assert 'No child was dispatched' in err and kernel.signalled() == []
    elif moment == 'creation-unknown':
        assert kernel.live_owned() == [LEADER] and ('returned-handle', LEADER) not in kernel.events
        assert (code, report['status'], report['custody']['state']) == (1, 'failed', 'uncertain')
        assert 'No child was dispatched' not in err and kernel.signalled() == []
        assert 'pid' not in report['custody']
    else:
        assert ('returned-handle', LEADER) in kernel.events
        assert kernel.live_owned() == [], 'CUS-1: returned child abandoned across stdio close'
        assert ('reaped', LEADER) in kernel.events and report['custody']['state'] == 'settled'
        assert 'No child was dispatched' not in err
        assert (code, report['status']) == ((0, 'passed') if moment == 'control' else (1, 'failed'))
        if moment != 'control':
            assert kernel.signalled() == [('killpg', LEADER, signal.SIGTERM)]
    assert snapshots[0]['status'] == 'running'
    assert snapshots[0]['custody']['state'] == 'dispatching', 'CUS-1: pre-creation report proves a negative'
    assert 'pid' not in snapshots[0]['custody']
    assert snapshots[0]['custody']['lease'] == 'not held by this runner'
    assert kernel.handlers == kernel.original


def test_cus1_pre_receipt_snapshot_is_indeterminate_even_with_a_created_child(tmp_path, monkeypatch):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    out = tmp_path / 'run'
    out.mkdir()
    seen = {}

    def snapshot():
        seen.update(json.loads((out / 'report.json').read_text()))
        assert kernel.live_owned() == [LEADER]

    kernel.hooks['inside-popen'] = snapshot
    args = m.parser().parse_args(['qualify'])
    assert m.execute(args, ['synthetic'], out, lease=SimpleNamespace(fileno=lambda: 13)) == 0
    # This is a cut-point snapshot, not execution of parent death or proof that
    # a real child retained the passed descriptor.
    assert seen['status'] == 'running'
    assert seen['custody']['state'] == 'dispatching'
    assert 'pid' not in seen['custody']
    assert seen['custody']['lease'] == (
        'held by parent; passing to the child is unconfirmed until the dispatch receipt')


@pytest.mark.parametrize('moment', ['before-creation', 'constructor-oserror', 'creation-unknown'])
def test_cusf1_lease_label_distinguishes_unknown_from_confirmed_no_child(
        tmp_path, monkeypatch, moment):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    out = tmp_path / 'lease-report'
    out.mkdir()
    popen, publish = kernel.popen, m.publish
    passed_descriptors = []
    publications = []

    def creation(cmd, **kwargs):
        passed_descriptors.append(kwargs['pass_fds'])
        if moment == 'constructor-oserror':
            raise OSError(errno.ENOENT, 'synthetic constructor refusal without a child')
        child = popen(cmd, **kwargs)
        if moment == 'creation-unknown':
            raise RuntimeError('synthetic creation effect without a returned handle')
        return child

    def record(target, report):
        publications.append(json.loads(json.dumps(report)))
        if moment == 'before-creation' and len(publications) == 1:
            raise OSError(errno.EIO, 'synthetic pre-creation publication refusal')
        return publish(target, report)

    monkeypatch.setattr(m.subprocess, 'Popen', creation)
    monkeypatch.setattr(m, 'publish', record)
    args = m.parser().parse_args(['qualify'])
    assert m.execute(args, ['synthetic'], out, lease=SimpleNamespace(fileno=lambda: 13)) == 1
    report = json.loads((out / 'report.json').read_text())
    assert report['status'] == 'failed' and 'pid' not in report['custody']
    assert kernel.signalled() == [] and kernel.handlers == kernel.original
    if moment == 'creation-unknown':
        assert passed_descriptors == [(13,)] and kernel.live_owned() == [LEADER]
        assert report['custody']['state'] == 'uncertain'
        assert report['custody']['lease'] == (
            'held by parent; passing to the child is unconfirmed until the dispatch receipt')
    else:
        assert passed_descriptors == ([] if moment == 'before-creation' else [(13,)])
        assert kernel.leader is None and report['custody']['state'] == 'not-dispatched'
        assert report['custody']['lease'] == 'held by parent; not yet passed to a child'


@pytest.mark.parametrize('fd', [0, 1, 2, 13])
def test_cus2_standard_lease_fds_refuse_before_dispatch(
        tmp_path, monkeypatch, runnable_benchmark, capsys, fd):
    args, attempts, root = runnable_benchmark
    healthy_storage(monkeypatch)
    kernel = Kernel(tmp_path, monkeypatch)
    lease = kernel.track_lease(monkeypatch, fd=fd)
    kernel.plan['leader'] = {'exit_at': 1.0}
    kernel.native_rows = NATIVE_ROWS
    code = m.main(args)
    err = capsys.readouterr().err
    assert lease['ops'] == [m.fcntl.LOCK_EX | m.fcntl.LOCK_NB]
    if fd < 3:
        assert code == 75, 'CUS-2: unsafe standard descriptor reached dispatch'
        assert 'lease descriptor must be at least 3' in err
        assert kernel.popen_calls == [] and not (root / 'logs').exists()
    else:
        assert code == 0 and len(kernel.popen_calls) == 1
        assert tuple(kernel.popen_calls[0]['pass_fds']) == (13,)
        assert not kernel.lease_held()


@pytest.mark.parametrize('case', ['kept', 'inheritance-failed', 'child-closed',
                                  'descendant-kept', 'all-closed'])
def test_cus2_passed_fd_is_not_a_lifetime_lease_guarantee(
        tmp_path, monkeypatch, runnable_benchmark, case):
    args, attempts, root = runnable_benchmark
    healthy_storage(monkeypatch)
    kernel = Kernel(tmp_path, monkeypatch)
    lease = kernel.track_lease(monkeypatch)
    kernel.plan['leader'] = {'unkillable': True}
    kernel.lease_inheritance = case != 'inheritance-failed'
    if case in ('descendant-kept', 'all-closed'):
        kernel.plan['members'] = [moved_member(unkillable=True)]
    seen = {}

    def close_descriptors():
        seen['before'] = {pid: set(fds) for pid, fds in lease['references'].items()}
        if case in ('child-closed', 'descendant-kept', 'all-closed'):
            kernel.close_lease(LEADER)
        if case == 'all-closed':
            kernel.close_lease(4102)
        # Synthetic parent-death cut point: remove only its reference, retain
        # modeled live processes. No real death, timeout or OFD proof here.
        kernel.close_lease(PARENT)
        seen['after_parent_loss'] = kernel.lease_held()

    kernel.hooks['inside-popen'] = close_descriptors
    assert m.main(args + ['--timeout', '1']) == 1
    run = next((root / 'logs/model-runs').iterdir())
    report = json.loads((run / 'report.json').read_text())
    assert kernel.table[LEADER].status is None
    assert tuple(kernel.popen_calls[0]['pass_fds']) == (lease['fd'],)
    assert report['status'] == 'cleanup-failed' and report['custody']['state'] == 'unresolved'
    assert report['custody']['lease'] == 'passed to the child; held only while a holder keeps the descriptor'
    expected = case in ('kept', 'descendant-kept')
    assert seen['after_parent_loss'] is expected and kernel.lease_held() is expected
    if case == 'inheritance-failed':
        assert seen['before'] == {PARENT: {lease['fd']}}
    else:
        assert LEADER in seen['before']


@pytest.mark.parametrize('fd,held', [(1, False), (2, False), (13, True)])
def test_cus2_fake_distinguishes_stdio_collision_from_fd_passing(tmp_path, monkeypatch, fd, held):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.lease = {'fd': fd, 'references': {PARENT: {fd}}, 'ops': []}
    kernel.popen(['synthetic'], pass_fds=(fd,), stdout=object(), stderr=object())
    kernel.close_lease(PARENT)
    assert kernel.live_owned() == [LEADER]
    assert kernel.lease_held() is held


@pytest.mark.parametrize('fd', [0, 1, 2])
def test_cus2_direct_execute_also_refuses_standard_lease_fds(tmp_path, monkeypatch, fd):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    out = tmp_path / 'run'
    out.mkdir()
    args = m.parser().parse_args(['qualify'])
    code = m.execute(args, ['synthetic'], out, lease=SimpleNamespace(fileno=lambda: fd))
    report = json.loads((out / 'report.json').read_text())
    assert code == 1 and report['custody']['state'] == 'not-dispatched'
    assert 'lease descriptor must be at least 3' in report['error']
    assert kernel.popen_calls == []


@pytest.mark.parametrize('case', ['regular-control', 'zombie-no-workers', 'zombie-group-workers',
                                  'zombie-moved-workers', 'zombie-unkillable-workers'])
def test_cus3_zombie_leader_with_workers_is_still_a_live_session_member(tmp_path, monkeypatch, case):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    if case == 'regular-control':
        member = moved_member()
    elif case == 'zombie-group-workers':
        member = group_member(leader_zombie=True, num_threads=2)
    else:
        member = moved_member(leader_zombie=True, num_threads=2,
                              unkillable=case == 'zombie-unkillable-workers')
    kernel.plan['members'] = [member]
    if case == 'zombie-no-workers':
        def exited_member():
            proc = kernel.table[4102]
            proc.retain_zombie = True
            kernel.exit(proc, m.os.CLD_EXITED, 0)
        kernel.hooks['inside-popen'] = exited_member
    code, report = run_execute(kernel, tmp_path)
    if case == 'zombie-unkillable-workers':
        assert (code, report['status'], report['custody']['state']) == (1, 'cleanup-failed', 'unresolved')
        assert kernel.live_owned() == [4102] and ('reaped', LEADER) not in kernel.events
        assert kernel.signalled() == [('killpg', LEADER, signal.SIGTERM),
                                     ('pidfd_send_signal', 4102, signal.SIGTERM),
                                     ('killpg', LEADER, signal.SIGKILL),
                                     ('pidfd_send_signal', 4102, signal.SIGKILL)]
    else:
        assert kernel.live_owned() == [], 'CUS-3: Z leader concealed live worker threads'
        assert (code, report['status'], report['custody']['state']) == (0, 'passed', 'settled')
        assert ('reaped', LEADER) in kernel.events
        expected = [] if case == 'zombie-no-workers' else [('killpg', LEADER, signal.SIGTERM)]
        if case in ('regular-control', 'zombie-moved-workers'):
            expected += [('pidfd_send_signal', 4102, signal.SIGTERM)]
        assert kernel.signalled() == expected
    assert kernel.open_pidfds() == []


@pytest.mark.parametrize('threads', ['missing', 'nonsense', '0', '-1', '1.5'])
def test_cus3_unusable_thread_metadata_never_establishes_session_closure(tmp_path, monkeypatch, threads):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    kernel.plan['members'] = [moved_member(leader_zombie=True, num_threads=2)]

    def corrupt():
        path = kernel.proc / '4102/stat'
        raw = path.read_text()
        prefix, tail = raw[:raw.rfind(')') + 2], raw[raw.rfind(')') + 2:].split()
        assert tail[17] == '2'   # actual Linux stat field 20, not another counter
        tail = tail[:17] if threads == 'missing' else [*tail[:17], threads, *tail[18:]]
        path.write_text(prefix + ' '.join(tail) + '\n')

    kernel.hooks['inside-popen'] = corrupt
    code, report = run_execute(kernel, tmp_path)
    assert (code, report['status'], report['custody']['state']) == (1, 'cleanup-failed', 'unresolved')
    assert 'inspection failed' in report['cleanup_error']
    assert ('reaped', LEADER) not in kernel.events
    assert kernel.live_owned() == [4102]


@pytest.mark.parametrize('transient_member', [False, True])
def test_cus3_requires_consecutive_empty_scans_before_consuming_leader(tmp_path, monkeypatch, transient_member):
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    if transient_member:
        kernel.plan['members'] = [moved_member()]
    iterdir = Path.iterdir
    scans = []

    def scan(path):
        entries = list(iterdir(path))
        if path == kernel.proc:
            # One observation misses a member, the next sees it. This does not
            # make proc observations atomic or prove arbitrary fork/setsid closure.
            if not scans:
                entries = [entry for entry in entries if entry.name != '4102']
            members = [int(entry.name) for entry in entries
                       if entry.name != str(LEADER) and kernel.table[int(entry.name)].sid == LEADER
                       and kernel.table[int(entry.name)].status is None]
            scans.append(members)
            kernel.events.append(('session-scan', tuple(members)))
        return iter(entries)

    monkeypatch.setattr(Path, 'iterdir', scan)
    code, report = run_execute(kernel, tmp_path)
    assert kernel.live_owned() == [], 'CUS-3: one empty observation consumed the pinned leader'
    assert (code, report['status']) == (0, 'passed')
    assert scans[-2:] == [[], []] and len(scans) >= (4 if transient_member else 2)
    if transient_member:
        assert scans[:2] == [[], [4102]]
        assert kernel.signalled() == [('killpg', LEADER, signal.SIGTERM),
                                     ('pidfd_send_signal', 4102, signal.SIGTERM)]
    else:
        assert kernel.signalled() == []


@pytest.mark.parametrize('child_code', [75, 124, 130])
def test_cus5_child_failure_numbers_are_distinguished_by_report_status(
        tmp_path, monkeypatch, runnable_benchmark, child_code):
    args, attempts, root = runnable_benchmark
    (root / 'models').mkdir()
    healthy_storage(monkeypatch)
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.track_lease(monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0, 'code': child_code}
    args = ['qualify', '--config', str(root / 'settings.json'), '--execute']
    assert m.main(args) == child_code
    run = next((root / 'logs/model-runs').iterdir())
    report = json.loads((run / 'report.json').read_text())
    assert (report['exit_code'], report['status'], report['custody']['state']) == (child_code, 'failed', 'settled')
    assert len(kernel.popen_calls) == 1


def test_cus5_report_directory_print_can_fail_before_any_report(
        tmp_path, monkeypatch, runnable_benchmark):
    args, attempts, root = runnable_benchmark
    healthy_storage(monkeypatch)
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.track_lease(monkeypatch)
    real_print = builtins.print

    def failed_print(*args, **kwargs):
        if args and str(args[0]).startswith('Report directory:'):
            raise BrokenPipeError('synthetic report-directory print failure')
        return real_print(*args, **kwargs)

    monkeypatch.setattr(builtins, 'print', failed_print)
    with pytest.raises(BrokenPipeError, match='synthetic report-directory'):
        m.main(args)
    runs = list((root / 'logs/model-runs').iterdir())
    assert len(runs) == 1 and not (runs[0] / 'report.json').exists()
    assert kernel.popen_calls == [] and not kernel.lease_held()


def test_consumer_bench_report_accepts_additive_custody_and_refuses_failed_runs(tmp_path, monkeypatch):
    # Execute only the actual pure JSON consumer, not its module imports,
    # GPU sampling, model catalog or CLI. Frozen full source is hash-bound by
    # the guarded proof producer; integration uses this same repository path.
    source = Path(m.__file__).resolve().parents[1] / 'scripts/bench_report.py'
    tree = ast.parse(source.read_text())
    names = {'ReportRefused', 'MissingNativeResults', 'token_count',
             'measured_rate', 'native_rows'}
    definitions = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))
                   and node.name in names]
    constants = [node for node in tree.body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == 'REQUIRED_ROW_FIELDS'
                         for target in node.targets)]
    assert len(definitions) == 5 and len(constants) == 1
    namespace = {'json': json, 'math': math, 'Path': Path}
    exec(compile(ast.Module(body=constants + definitions, type_ignores=[]), str(source), 'exec'), namespace)
    kernel = Kernel(tmp_path, monkeypatch)
    kernel.plan['leader'] = {'exit_at': 1.0}
    rows = [{'n_prompt': 16, 'n_gen': 0, 'avg_ts': 1.0},
            {'n_prompt': 0, 'n_gen': 8, 'avg_ts': 1.0}]
    kernel.native_rows = (json.dumps(rows) + '\n').encode()
    out = tmp_path / 'run'
    out.mkdir()
    args = m.parser().parse_args(['benchmark', '--model', str(tmp_path / 'not-opened.gguf')])
    assert m.execute(args, ['synthetic'], out) == 0
    report, native = namespace['native_rows'](out)
    assert native == rows and report['custody']['state'] == 'settled'
    # Healthy legacy report and unchanged refusal, same real consumer function.
    legacy = dict(report)
    del legacy['custody']
    (out / 'report.json').write_text(json.dumps(legacy))
    assert namespace['native_rows'](out) == (legacy, rows)
    for status, code in [('failed', 75), ('failed', 124), ('failed', 130),
                         ('interrupted', 124), ('cleanup-failed', 1)]:
        (out / 'report.json').write_text(json.dumps(dict(report, status=status, exit_code=code)))
        with pytest.raises(namespace['MissingNativeResults'], match='unsuccessful run'):
            namespace['native_rows'](out)


def _assert_qualification_step_source_contract(tree):
    """Check the adopted-handle source shape, not actual process containment."""
    step = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'run_step')
    parents = {child: node for node in ast.walk(step) for child in ast.iter_child_nodes(node)}
    popen = [node for node in ast.walk(step) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
             and node.func.value.id == 'subprocess' and node.func.attr == 'Popen']
    assert len(popen) == 1
    assert any(kw.arg == 'start_new_session' and isinstance(kw.value, ast.Constant)
               and kw.value.value is True for kw in popen[0].keywords), 'separate step session'
    creation = parents[popen[0]]
    assert isinstance(creation, ast.Assign) and len(creation.targets) == 1
    assert isinstance(creation.targets[0], ast.Name)
    owned_name = creation.targets[0].id
    adoptions = [node for node in ast.walk(step) if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == 'child' for target in node.targets)
                 and isinstance(node.value, ast.Name) and node.value.id == owned_name]
    assert len(adoptions) == 1, 'created child adoption'

    def in_handler(node):
        while node is not step:
            node = parents[node]
            if isinstance(node, ast.ExceptHandler):
                return True
        return False

    waits = [node for node in ast.walk(step) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
             and node.func.value.id == owned_name and node.func.attr == 'wait'
             and not in_handler(node)]
    assert len(waits) == 1, 'normal adopted child wait'
    clears = [node for node in ast.walk(step) if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == 'child' for target in node.targets)
              and isinstance(node.value, ast.Constant) and node.value.value is None]
    assert len(clears) == 1
    # The exceptional cleanup wait must not stand in for the normal wait, and
    # clearing the globally forwarded handle requires a known returned status.
    condition = ast.parse(f'{owned_name} is not None and {owned_name}.returncode is not None',
                          mode='eval').body
    clear_guard = parents[clears[0]]
    assert isinstance(clear_guard, ast.If) and clears[0] in clear_guard.body and (
        ast.dump(clear_guard.test) == ast.dump(condition)), 'confirmed child status before clear'
    assert popen[0].lineno < adoptions[0].lineno < waits[0].lineno < clears[0].lineno
    strings = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant)
               and isinstance(node.value, str)}
    assert 'report.json' not in strings and 'logs/model-runs' not in strings, 'wrapper report independence'
    locked = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == '_run_locked')
    assert any(isinstance(node, ast.Return) and isinstance(node.value, ast.Constant)
               and node.value.value == 75 for node in ast.walk(locked)), 'busy refusal remains75'


def test_consumer_qualification_steps_have_separate_sessions_without_wrapper_report_dependency():
    # AST-only: do not import or execute qualification, its providers or steps.
    module_file = m.__file__
    assert isinstance(module_file, str)
    source = (Path(module_file).resolve().parents[1] /
              'verification/qualification-supervisor/run_qualification.py')
    _assert_qualification_step_source_contract(ast.parse(source.read_text()))


@pytest.mark.parametrize(('mutation', 'diagnostic'), [
    ('session', 'separate step session'),
    ('adoption', 'created child adoption'),
    ('normal-wait', 'normal adopted child wait'),
    ('clear', 'confirmed child status before clear'),
    ('clear-else', 'confirmed child status before clear'),
    ('report', 'wrapper report independence'),
    ('busy', 'busy refusal remains75'),
])
def test_qualification_step_source_oracle_rejects_broken_contracts(mutation, diagnostic):
    module_file = m.__file__
    assert isinstance(module_file, str)
    source = (Path(module_file).resolve().parents[1] /
              'verification/qualification-supervisor/run_qualification.py')
    tree = ast.parse(source.read_text())
    _assert_qualification_step_source_contract(tree)  # Same-source healthy control.
    step = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'run_step')
    parents = {child: node for node in ast.walk(step) for child in ast.iter_child_nodes(node)}
    popen = next(node for node in ast.walk(step) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                 and node.func.value.id == 'subprocess' and node.func.attr == 'Popen')
    creation = parents[popen]
    assert isinstance(creation, ast.Assign) and isinstance(creation.targets[0], ast.Name)
    owned_name = creation.targets[0].id
    if mutation == 'session':
        next(kw for kw in popen.keywords if kw.arg == 'start_new_session').value = ast.Constant(False)
    elif mutation == 'adoption':
        next(node for node in ast.walk(step) if isinstance(node, ast.Assign)
             and isinstance(node.value, ast.Name) and node.value.id == owned_name
             and any(isinstance(target, ast.Name) and target.id == 'child' for target in node.targets)
             ).value = ast.Constant(False)
    elif mutation == 'normal-wait':
        # Leave the exceptional cleanup wait intact: it cannot satisfy normal custody.
        next(node for node in ast.walk(step) if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'rc' for target in node.targets)
             and isinstance(node.value, ast.Call)).value = ast.Constant(0)
    elif mutation in ('clear', 'clear-else'):
        clear = next(node for node in ast.walk(step) if isinstance(node, ast.Assign)
                     and isinstance(node.value, ast.Constant) and node.value.value is None
                     and any(isinstance(target, ast.Name) and target.id == 'child' for target in node.targets))
        clear_guard = parents[clear]
        assert isinstance(clear_guard, ast.If)
        if mutation == 'clear':
            clear_guard.test = ast.Constant(True)
        else:
            # Preserve the correct condition, but invert the clearing boundary.
            assert clear_guard.body == [clear] and not clear_guard.orelse
            clear_guard.body = [ast.Pass()]
            clear_guard.orelse = [clear]
            # Reparse valid Python with truthful positions; never execute it.
            tree = ast.parse(ast.unparse(tree))
    elif mutation == 'report':
        tree.body.append(ast.Expr(value=ast.Constant('report.json')))
    else:
        locked = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == '_run_locked')
        for node in ast.walk(locked):
            if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) and node.value.value == 75:
                node.value = ast.Constant(0)
    with pytest.raises(AssertionError, match=diagnostic):
        _assert_qualification_step_source_contract(tree)
