"""Source/mock exceptional-child regression. No real process or signal."""
import ast
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import os
import signal
import sys
import unittest

E = Path(os.environ.get('HERMES_CUSTODY_FIXTURE_ROOT', Path(__file__).resolve().parent))
SOURCE = Path(sys.argv.pop(1))
RAW = SOURCE.read_bytes()
SOURCE_SHA = hashlib.sha256(RAW).hexdigest()
DENIALS = []

def audit(event, args):
    if event in {'subprocess.Popen', 'os.system', 'os.fork', 'os.forkpty', 'os.posix_spawn',
                 'os.kill', 'os.killpg', 'signal.pidfd_send_signal', 'fcntl.flock', 'fcntl.lockf', 'fcntl.fcntl'} or event.startswith('socket.'):
        DENIALS.append(event)
        raise RuntimeError('SOURCE_MOCK_EFFECT_REFUSED:' + event)
    if event == 'open' and args and isinstance(args[0], (str, bytes)):
        path = os.fsdecode(args[0])
        if path.startswith(('/mnt/', '/media/', '/proc/', '/sys/', '/dev/dri/', '/dev/kfd')) or '/.hermes/auth' in path or '/.claude/.credentials' in path:
            DENIALS.append(event + ':' + path)
            raise RuntimeError('SOURCE_MOCK_PATH_REFUSED')

sys.addaudithook(audit)

class LogFailure(OSError):
    pass

class LeaseFailure(OSError):
    pass

class WaitFailure(OSError):
    pass

class FakeProcess:
    def __init__(self, fixture):
        self.fixture = fixture
        self.pid = 4100
        self.returncode = None
        self.alive = True
        self.reaped = False
        self.waits = 0
    def poll(self):
        if self.reaped and self.returncode is None:
            self.returncode = 0  # Popen ECHILD compatibility; not a delivered original status.
        return self.returncode
    def wait(self, timeout=None):
        self.waits += 1
        if self.waits == 1:
            if self.fixture.mode in {'log-failure', 'lease-failure'}:
                self.fixture.module.on_signal(signal.SIGTERM, None)
            elif self.fixture.mode == 'wait-failure':
                raise WaitFailure('synthetic status delivery interrupted before consumption')
            elif self.fixture.mode == 'consumed-status':
                self.alive = False
                self.reaped = True
                self.returncode = None
                raise WaitFailure('synthetic consumed status was not delivered')
            elif self.fixture.mode == 'normal':
                self.alive = False
                self.returncode = 0
        if self.alive:
            raise AssertionError('synthetic wait would block: owned child was not signalled')
        self.reaped = True
        self.fixture.events.append(('reap', self.returncode, self.fixture.lease))
        return self.returncode
    def kill(self):
        if self.poll() is None:
            self.fixture.send(self.pid, signal.SIGKILL)
    def terminate(self):
        self.fixture.send(self.pid, signal.SIGTERM)
    def send_signal(self, signum):
        self.fixture.send(self.pid, signum)

class Fixture:
    def __init__(self, mode):
        self.mode = mode
        self.events = []
        self.lease = False
        self.proc = None
        self.states = []
        self.root = E / 'fixtures' / mode
        self.root.mkdir(exist_ok=True)
        tree = ast.parse(RAW, str(SOURCE))
        allowed = {'publication_lease', 'on_signal', 'run_step', 'exit_status', '_run_locked'}
        defs = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and (n.name in allowed or n.name.startswith('_step_'))) or (isinstance(n, ast.ClassDef) and n.name == 'StepCustodyUnresolved')]
        assert allowed <= {n.name for n in defs}
        code = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), *defs], type_ignores=[])
        ast.fix_missing_locations(code)
        ns = dict(contextmanager=contextmanager, child=None, stop_signal=None, _publication_check=None, _step_creating=False,
                  HERE=self.root, ROOT=self.root, signal=signal,
                  subprocess=SimpleNamespace(Popen=self.spawn, STDOUT=-2),
                  os=SimpleNamespace(environ={}, getpid=lambda: 31337, killpg=self.send),
                  time=SimpleNamespace(time_ns=lambda: 12345),
                  wait_for_quiet=lambda *a, **kw: None, now=lambda: 'SYNTHETIC_TIME',
                  log=self.log, load_state=lambda: self.state, atomic_json=lambda value: self.states.append(json.loads(json.dumps(value))))
        # Existing qualification_cache constants; dependency is not imported.
        ns.update(EXIT_ADMISSION_REFUSED=75, EXIT_INCONCLUSIVE=76)
        exec(compile(code, str(SOURCE), 'exec'), ns)
        self.ns = ns
        self.module = SimpleNamespace(**ns)
        # Functions retain their actual shared global namespace, not a copied mock module.
        self.module.on_signal = ns['on_signal']
    def log(self, message):
        self.events.append(('log', message))
        if self.mode == 'log-failure' and message.startswith('received signal'):
            raise LogFailure('synthetic log append failure during signal')
    def spawn(self, command, **kwargs):
        assert self.lease and self.proc is None
        assert kwargs['start_new_session'] is True
        self.proc = FakeProcess(self)
        self.events.append(('spawn', self.proc.pid))
        if self.mode == 'creation-signal':
            self.ns['on_signal'](signal.SIGTERM, None)
        return self.proc
    def send(self, pid, signum):
        assert self.lease, 'cleanup attempted after lease release'
        assert self.proc is not None and pid == self.proc.pid and not self.proc.reaped
        self.events.append(('signal', pid, signum))
        self.proc.alive = False
        self.proc.returncode = -signum
    def check(self):
        assert self.lease
        if self.mode == 'lease-failure' and self.proc is not None:
            raise LeaseFailure('synthetic publication lease check failure with an owned child')
    def run(self):
        state = {'input_fingerprint': 'synthetic', 'steps': {}}
        self.state = state
        self.lease = True
        try:
            with self.ns['publication_lease'](self.check):
                return self.ns['run_step']('candidate-policy', ['SYNTHETIC_NOT_EXECUTABLE'], state)
        finally:
            self.events.append(('lease-release', bool(self.proc and self.proc.alive), bool(self.proc and self.proc.reaped)))
            self.lease = False


# Actual caller bodies with a virtual descriptor/OFD model. No kernel FD is used.
import builtins
import re
import fcntl as fcntl_constants
ROLE_SOURCE = Path(sys.argv.pop(1))
ROLE_RAW = ROLE_SOURCE.read_bytes()
ROLE_SHA = hashlib.sha256(ROLE_RAW).hexdigest()

class KillFailure(OSError):
    pass

class CloseFailure(OSError):
    pass

class CreationFailure(OSError):
    pass

class NotificationFailure(OSError):
    pass

class DescriptorModel:
    def __init__(self, fixture):
        self.f = fixture
        self.parent = {i: SimpleNamespace(kind='stdio', inode=100+i, locked=False) for i in range(3)}
        self.events = []
    def references(self):
        return list(self.parent.values()) + (list(self.f.proc.fds.values()) if self.f.proc is not None else [])
    def held(self):
        return any(obj.kind == 'lock' and obj.locked for obj in self.references())
    def sync(self):
        self.f.lease = self.held()
    def add(self, obj, minimum=0):
        fd = minimum
        while fd in self.parent:
            fd += 1
        self.parent[fd] = obj
        self.sync()
        return fd
    def open(self, path, *args):
        return self.add(SimpleNamespace(kind='lock', inode=77, locked=False))
    def close(self, fd):
        if fd not in self.parent:
            raise OSError('synthetic close of missing descriptor')
        del self.parent[fd]
        self.events.append(('close-parent', fd))
        self.sync()
    def stat(self, fd):
        if fd not in self.parent:
            raise OSError('synthetic fstat of closed descriptor')
        return SimpleNamespace(st_dev=1, st_ino=self.parent[fd].inode)
    def flock(self, fd, operation):
        assert fd in self.parent and self.parent[fd].kind == 'lock'
        assert operation == fcntl_constants.LOCK_EX | fcntl_constants.LOCK_NB
        owner = self.parent[fd]
        if any(obj.kind == 'lock' and obj.locked and obj is not owner for obj in self.references()):
            raise BlockingIOError('synthetic competing open-file-description owns the lock')
        owner.locked = True
        self.events.append(('acquire', fd))
        self.sync()
    def duplicate(self, fd, operation, minimum):
        assert operation == fcntl_constants.F_DUPFD_CLOEXEC
        assert fd in self.parent
        return self.add(self.parent[fd], minimum)
    def path(self, value):
        return VirtualPath(self, str(value))
    def inherit(self, kwargs):
        # Copy retained FDs first, then model stdio remapping independently.
        fds = {fd:self.parent[fd] for fd in kwargs.get('pass_fds', ())}
        stdin = kwargs.get('stdin')
        if stdin == -3:  # subprocess.DEVNULL; no actual file/device is opened.
            fds[0] = SimpleNamespace(kind='null', inode=200, locked=False)
        elif stdin is None and 0 in self.parent:
            fds[0] = self.parent[0]
        stdout = kwargs['stdout']
        fds[1] = self.parent[stdout.fileno()]
        assert kwargs['stderr'] == -2
        fds[2] = fds[1]
        return fds

class VirtualHandle:
    def __init__(self, table, obj):
        self.table, self.fd = table, table.add(obj)
        self.closed = False
    def fileno(self):
        if self.closed:
            raise ValueError('synthetic handle is closed')
        return self.fd
    def __enter__(self):
        return self
    def __exit__(self, *args):
        self.closed = True
        kind = self.table.parent[self.fd].kind
        self.table.close(self.fd)
        if kind == 'output' and (self.table.f.mode == 'cleanup-refusal-close-failure'
                                 or getattr(self.table.f,'output_close_failure',False)):
            raise CloseFailure('synthetic output-context close masks unresolved cleanup')

class VirtualPath:
    def __init__(self, table, value):
        self.table, self.value = table, value
    def __str__(self):
        return self.value
    def __truediv__(self, name):
        return VirtualPath(self.table, self.value + '/' + str(name))
    def mkdir(self, *args, **kwargs):
        return None
    def open(self, mode):
        obj = (SimpleNamespace(kind='lock',inode=77,locked=False) if self.value.endswith('canonical.lock')
               else SimpleNamespace(kind='output',inode=300,locked=False))
        return VirtualHandle(self.table, obj)
    def stat(self):
        return SimpleNamespace(st_dev=1, st_ino=77)
    def read_text(self):
        assert self.value.startswith('/proc/self/fdinfo/')
        fd = int(self.value.rsplit('/',1)[1])
        if fd in self.table.parent and self.table.parent[fd].kind == 'lock' and self.table.parent[fd].locked:
            return 'lock:\t1: FLOCK ADVISORY WRITE 31337 00:00:77 0 EOF\n'
        return ''

class DescriptorProcess(FakeProcess):
    def __init__(self, fixture, kwargs):
        super().__init__(fixture)
        self.fds = fixture.descriptors.inherit(kwargs)
    def wait(self, timeout=None):
        if getattr(self.fixture,'repeat_notifications',False):
            self.waits += 1
            self.fixture.events.append(('wait-refused',self.waits))
            self.fixture.ns['on_signal'](signal.SIGTERM,None)
            raise WaitFailure('synthetic repeated notification returned without settlement')
        if self.fixture.mode == 'kill-refusal-natural-exit':
            self.waits += 1
            if self.waits == 1:
                raise WaitFailure('synthetic first wait failed before consumption')
            self.alive, self.reaped, self.returncode = False, True, 7
            self.fds.clear()
            self.fixture.descriptors.sync()
            self.fixture.events.append(('reap',7,self.fixture.lease))
            return 7
        if self.fixture.mode in {'cleanup-refusal','cleanup-refusal-close-failure','cleanup-wait-refusal'}:
            self.waits += 1
            self.fixture.events.append(('wait-refused',self.waits))
            raise WaitFailure('synthetic wait/status delivery refusal with live direct child')
        try:
            return super().wait(timeout)
        finally:
            # Process exit drops descriptors independently from successful
            # delivery of its status to this Python caller.
            if not self.alive:
                self.fds.clear()
                self.fixture.descriptors.sync()
    def kill(self):
        if self.fixture.mode == 'cleanup-wait-refusal':
            self.fixture.events.append(('kill-requested',self.pid))
            return  # Request acknowledgement is deliberately not process exit.
        if self.fixture.mode in {'cleanup-refusal','cleanup-refusal-close-failure','kill-refusal-natural-exit'}:
            self.fixture.events.append(('kill-refused',self.pid))
            raise KillFailure('synthetic direct-child termination refusal')
        super().kill()

class ModuleProxy:
    def __init__(self, values):
        self.values = values
    def __getattr__(self, name):
        try:
            return self.values[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

class CallerFixture(Fixture):
    def __init__(self, mode):
        super().__init__(mode)
        self.state = {'input_fingerprint':'SYNTHETIC', 'steps':{}}
        self.descriptors = DescriptorModel(self)
        self.module = ModuleProxy(self.ns)
        self.qualified_stub_calls = 0
        self.output = []
        self.ns.update(
            HERE=self.descriptors.path('/SYNTHETIC/evidence'),
            LOCK=self.descriptors.path('/SYNTHETIC/canonical.lock'),
            WAIVED_CONFLICTS=set(),
            STEPS=[('candidate-policy',['SYNTHETIC_NOT_EXECUTABLE'])],
            qualification_inputs_fingerprint=lambda:'SYNTHETIC_FINGERPRINT',
            wait_for_inputs=lambda state:None,
            fcntl=SimpleNamespace(LOCK_EX=fcntl_constants.LOCK_EX,LOCK_NB=fcntl_constants.LOCK_NB,
                                  F_DUPFD_CLOEXEC=fcntl_constants.F_DUPFD_CLOEXEC,
                                  flock=self.descriptors.flock,fcntl=self.descriptors.duplicate),
            _publication_descriptor=None)
        self.ns['os'] = SimpleNamespace(environ={},getpid=lambda:31337,killpg=self.send,
            fstat=self.descriptors.stat,close=self.descriptors.close)
        self.ns['subprocess'] = SimpleNamespace(Popen=self.spawn_actual_fixture,STDOUT=-2,DEVNULL=-3)
        self.ns['_run_legacy'] = lambda args,selected:self.ns['run_step']('candidate-policy',['SYNTHETIC_NOT_EXECUTABLE'],self.state)
        runtime = SimpleNamespace(serving_root=lambda root:'/SYNTHETIC',
            lock_path=lambda root:'/SYNTHETIC/canonical.lock',observe_serving=self.forbidden_runtime)
        def import_fake(name, globals=None, locals=None, fromlist=(), level=0):
            if name == 'hermes_role_runtime':
                return runtime
            return builtins.__import__(name,globals,locals,fromlist,level)
        gate_ns = dict(contextmanager=contextmanager,re=re,json=json,
            __builtins__=dict(vars(builtins),__import__=import_fake),
            Path=self.descriptors.path,os=SimpleNamespace(open=self.descriptors.open,
                close=self.descriptors.close,fstat=self.descriptors.stat,getpid=lambda:31337,
                O_RDWR=2,O_CREAT=64,O_NOFOLLOW=131072),fcntl=self.ns['fcntl'],
            admission_policy=lambda allowed:{'allowed_conflicts':[]},
            read_contract=lambda *args,**kwargs:{'hermes_source':'/SYNTHETIC/UNUSED'},
            host_blockers=lambda *args,**kwargs:[],
            refusal=lambda reason,**kwargs:{'pass':False,'outcome':'blocked','reason':reason},
            mark_inconclusive=lambda value,reason:dict(value,outcome='inconclusive',reason=reason),
            qualify=self.qualify_stub,Store=lambda path:object(),HERE=self.root,
            GATE='SYNTHETIC_ROLE',RECEIPT_GATE='SYNTHETIC_RECEIPT',
            outcome_of=lambda value:value['outcome'],KERNEL_COMPILE_CONFLICTS=frozenset())
        names={'OwnedLock','owned_lock','execute','exit_code'}
        defs=[node for node in ast.parse(ROLE_RAW,str(ROLE_SOURCE)).body
              if isinstance(node,(ast.FunctionDef,ast.ClassDef))and node.name in names]
        assert names=={node.name for node in defs}
        tree=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*defs],type_ignores=[])
        ast.fix_missing_locations(tree)
        exec(compile(tree,str(ROLE_SOURCE),'exec'),gate_ns)
        self.gate_ns=gate_ns
    def forbidden_runtime(self,*args,**kwargs):
        raise AssertionError('runtime/model boundary must stay mocked and uncalled')
    def run(self):
        try:
            with self.gate_ns['owned_lock']('/SYNTHETIC/canonical.lock') as lease:
                def check():
                    if self.mode == 'lease-failure' and self.proc is not None:
                        raise LeaseFailure('synthetic publication lease check failure with an owned child')
                    lease.check()
                original = self.ns['publication_lease'].__wrapped__.__code__
                params = original.co_varnames[:original.co_argcount + original.co_kwonlyargcount]
                options = {'descriptor':lease.fd} if 'descriptor' in params else {}
                with self.ns['publication_lease'](check, **options):
                    return self.ns['run_step']('candidate-policy',['SYNTHETIC_NOT_EXECUTABLE'],self.state)
        finally:
            self.events.append(('lease-release',bool(self.proc and self.proc.alive),bool(self.proc and self.proc.reaped)))
    def spawn_actual_fixture(self,command,**kwargs):
        assert self.descriptors.held() and self.proc is None
        assert kwargs['start_new_session'] is True
        if self.mode == 'creation-before-effect':
            raise CreationFailure('synthetic constructor failed without a child')
        self.proc=DescriptorProcess(self,kwargs)
        self.events.append(('spawn',self.proc.pid))
        self.descriptors.sync()
        if self.mode == 'creation-after-effect':
            raise CreationFailure('synthetic child exists but constructor returned no handle')
        if self.mode == 'creation-signal':
            self.ns['on_signal'](signal.SIGTERM,None)
        return self.proc
    def qualify_stub(self,*args,**kwargs):
        assert self.descriptors.held()
        self.qualified_stub_calls+=1
        result={'pass':True,'outcome':'passed','fixture_only':True}
        kwargs['finalize'](result)
        return result
    def run_role(self):
        self.gate_ns['print']=lambda *args,**kwargs:self.output.append(args)
        args=SimpleNamespace(allow_kernel_compile=False,confirm_idle_clients=True,
            role_contract='SYNTHETIC_CONTRACT',role_contract_sha256='a'*64,
            model=['SYNTHETIC_NOT_A_REAL_ALIAS'],requalify=False)
        return self.gate_ns['execute'](self.module,args)
    def run_legacy(self):
        return self.ns['_run_locked'](SimpleNamespace(),[])

class ActualCallerTests(unittest.TestCase):
    def test_role_healthy_control_reaches_post_policy_boundary(self):
        f=CallerFixture('normal')
        self.assertEqual(f.run_role(),0)
        self.assertEqual(f.qualified_stub_calls,1)
        self.assertTrue(f.proc.reaped)
        self.assertFalse(f.proc.alive)
        self.assertFalse(f.descriptors.held())
        self.assertEqual(DENIALS,[])
    def test_role_unsettled_child_retains_exclusion_after_actual_caller_unwinds(self):
        f=CallerFixture('cleanup-refusal')
        rc=f.run_role()
        self.assertIsNotNone(f.proc)
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertIs(f.ns['child'],f.proc)
        self.assertEqual(f.qualified_stub_calls,0)
        self.assertEqual(DENIALS,[])
        self.assertTrue(f.descriptors.held(),
            'actual role caller released canonical exclusion while exact direct child is unresolved; rc='+str(rc))
        self.assertEqual(rc,76,'unsettled custody must not become ordinary preflight refusal')
    def test_legacy_healthy_control_settles_child_before_actual_caller_closes(self):
        f=CallerFixture('normal')
        self.assertEqual(f.run_legacy(),0)
        self.assertTrue(f.proc.reaped)
        self.assertFalse(f.proc.alive)
        self.assertFalse(f.descriptors.held())
        self.assertEqual(DENIALS,[])
    def test_legacy_unsettled_child_retains_exclusion_after_actual_caller_unwinds(self):
        f=CallerFixture('cleanup-refusal')
        outcome=None
        try:
            outcome=f.run_legacy()
        except WaitFailure:
            # Pre-fix baseline propagates its cleanup error; that is not the
            # required future inconclusive result. Record it without blessing it.
            outcome=None
        self.assertIn(('kill-refused',f.proc.pid),f.events)
        self.assertEqual([event for event in f.events if event[0]=='wait-refused'],
                         [('wait-refused',1),('wait-refused',2)])
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertIs(f.ns['child'],f.proc)
        self.assertEqual(DENIALS,[])
        self.assertTrue(f.descriptors.held(),
            'actual legacy caller closed its canonical descriptor while exact direct child remains unresolved')
        self.assertEqual(outcome,76,'unsettled legacy custody must be explicitly inconclusive')

    def test_output_context_failure_cannot_mask_unsettled_custody_as_refusal(self):
        f=CallerFixture('cleanup-refusal-close-failure')
        rc=f.run_role()
        self.assertIsNotNone(f.proc)
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertTrue(f.descriptors.held())
        self.assertEqual(f.qualified_stub_calls,0)
        self.assertEqual(DENIALS,[])
        self.assertEqual(rc,76,'output-context failure must not hide unresolved custody behind ordinary75')

class RetainedFunctionTests(unittest.TestCase):
    # The original six assertions are retained; only the fixture now enters
    # the actual virtual OwnedLock and supplies the new internal descriptor.
    def test_normal_child_exit_is_settled_before_lease_release(self):
        f = CallerFixture('normal')
        self.assertEqual(f.run(), 0)
        self.assertFalse(f.proc.alive)
        self.assertTrue(f.proc.reaped)
        self.assertIsNone(f.ns['child'])
        self.assertEqual(f.events[-1], ('lease-release', False, True))
    def test_signal_log_failure_settles_child_before_lease_release(self):
        f = CallerFixture('log-failure')
        code = None
        error = None
        try:
            code = f.run()
        except LogFailure as exc:
            error = exc
        self.assertIsNotNone(f.proc, 'must reach the actual mocked creation boundary')
        self.assertFalse(f.proc.alive, 'preflight child remains live after cancellation log failure')
        self.assertTrue(f.proc.reaped, 'created child must be reaped before cooperative ownership release')
        self.assertIsNone(f.ns['child'], 'settled child reference must be cleared')
        self.assertTrue(error is not None or code != 0, 'cancellation/log failure must not become success')
        self.assertEqual(f.events[-1], ('lease-release', False, True))
    def assert_failure_settled(self, mode):
        f = CallerFixture(mode)
        outcome = None
        caught = None
        try:
            outcome = f.run()
        except (LogFailure, LeaseFailure, WaitFailure, SystemExit) as exc:
            caught = exc
        self.assertIsNotNone(f.proc)
        self.assertFalse(f.proc.alive, mode + ': child escaped its owned creation/wait boundary')
        self.assertTrue(f.proc.reaped)
        self.assertIsNone(f.ns['child'])
        self.assertTrue(caught is not None or outcome != 0)
        self.assertFalse(any(s.get('steps', {}).get('candidate-policy', {}).get('status') == 'passed' for s in f.states))
        self.assertEqual(f.events[-1], ('lease-release', False, True))
        return f
    def test_lease_check_failure_retains_direct_child_cleanup(self):
        self.assert_failure_settled('lease-failure')
    def test_wait_failure_retains_direct_child_cleanup(self):
        self.assert_failure_settled('wait-failure')
    def test_consumed_unknown_status_does_not_signal_reused_pid_or_publish_success(self):
        f = self.assert_failure_settled('consumed-status')
        self.assertFalse(any(event[0] == 'signal' for event in f.events))
    def test_signal_during_creation_is_deferred_until_child_adoption(self):
        self.assert_failure_settled('creation-signal')

class ExclusionBoundaryTests(unittest.TestCase):
    # Current-code characterization, not additional retrospective TDD claims.
    def check_low_stdio(self,fd,caller):
        f=CallerFixture('cleanup-refusal')
        del f.descriptors.parent[fd]
        rc=f.run_role() if caller=='role' else f.run_legacy()
        self.assertEqual(rc,76)
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertTrue(f.descriptors.held())
        holders=[n for n,obj in f.proc.fds.items() if obj.kind=='lock' and obj.locked]
        self.assertEqual(len(holders),1)
        self.assertGreaterEqual(holders[0],3)
        self.assertTrue(all(f.proc.fds[n].kind!='lock' for n in (0,1,2)))
        self.assertNotIn(fd,f.descriptors.parent)
    def test_role_closed_stdin_uses_non_stdio_reference(self):
        self.check_low_stdio(0,'role')
    def test_role_closed_stdout_uses_non_stdio_reference(self):
        self.check_low_stdio(1,'role')
    def test_role_closed_stderr_uses_non_stdio_reference(self):
        self.check_low_stdio(2,'role')
    def test_legacy_closed_stdin_uses_non_stdio_reference(self):
        self.check_low_stdio(0,'legacy')
    def test_legacy_closed_stdout_uses_non_stdio_reference(self):
        self.check_low_stdio(1,'legacy')
    def test_legacy_closed_stderr_uses_non_stdio_reference(self):
        self.check_low_stdio(2,'legacy')
    def check_second_caller(self,caller):
        f=CallerFixture('cleanup-refusal')
        run=f.run_role if caller=='role' else f.run_legacy
        self.assertEqual(run(),76)
        child=f.proc
        previous_acquires=[event for event in f.descriptors.events if event[0]=='acquire']
        previous_events=list(f.events)
        self.assertEqual(run(),75)
        self.assertEqual([event for event in f.descriptors.events if event[0]=='acquire'],previous_acquires)
        expected_events = previous_events + ([('log','another qualification supervisor owns the lock')]
                                             if caller == 'legacy' else [])
        self.assertEqual(f.events,expected_events)
        self.assertIs(f.proc,child)
        self.assertTrue(f.descriptors.held())
    def test_role_reentry_cannot_acquire_a_new_description_while_child_holds(self):
        self.check_second_caller('role')
    def test_legacy_reentry_cannot_acquire_a_new_description_while_child_holds(self):
        self.check_second_caller('legacy')
    def test_parent_descriptor_death_leaves_child_reference_not_a_cleanup_claim(self):
        f=CallerFixture('cleanup-refusal')
        self.assertEqual(f.run_role(),76)
        f.descriptors.parent.clear()
        f.descriptors.sync()
        self.assertTrue(f.descriptors.held())
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
    def test_child_voluntary_descriptor_close_is_explicitly_not_containment(self):
        f=CallerFixture('cleanup-refusal')
        self.assertEqual(f.run_role(),76)
        f.descriptors.parent.clear()
        f.proc.fds={fd:obj for fd,obj in f.proc.fds.items() if obj.kind!='lock'}
        f.descriptors.sync()
        self.assertFalse(f.descriptors.held())
        self.assertTrue(f.proc.alive)  # Deliberate cooperative-protocol limit.
    def test_post_effect_creation_failure_keeps_reference_without_guessed_signal(self):
        f=CallerFixture('creation-after-effect')
        self.assertEqual(f.run_role(),76)
        self.assertIsNotNone(f.proc)
        self.assertIsNone(f.ns['child'])
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertTrue(f.descriptors.held())
        self.assertFalse(f.ns['_step_creating'])
        self.assertFalse(any(event[0]in{'signal','kill-refused'}for event in f.events))
    def test_pre_effect_creation_refusal_is_inconclusive_without_claiming_a_child(self):
        f=CallerFixture('creation-before-effect')
        self.assertEqual(f.run_role(),76)
        self.assertIsNone(f.proc)
        self.assertIsNone(f.ns['child'])
        self.assertFalse(f.descriptors.held())
        self.assertFalse(f.ns['_step_creating'])
    def test_kill_request_without_wait_settlement_keeps_exclusion(self):
        f=CallerFixture('cleanup-wait-refusal')
        self.assertEqual(f.run_role(),76)
        self.assertIn(('kill-requested',f.proc.pid),f.events)
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertTrue(f.descriptors.held())
    def test_kill_refusal_and_later_nonzero_exit_do_not_become_success(self):
        f=CallerFixture('kill-refusal-natural-exit')
        self.assertEqual(f.run_role(),75)
        self.assertIn(('kill-refused',f.proc.pid),f.events)
        self.assertEqual(f.proc.returncode,7)
        self.assertFalse(f.proc.alive)
        self.assertTrue(f.proc.reaped)
        self.assertFalse(f.descriptors.held())
        self.assertIsNone(f.ns['child'])
        self.assertEqual(f.qualified_stub_calls,0)
    def test_repeated_notification_and_direct_cleanup_refusal_stay_inconclusive(self):
        f=CallerFixture('cleanup-refusal')
        f.repeat_notifications=True
        def refuse(pid,signum):
            f.events.append(('notification-refused',pid,signum))
            raise NotificationFailure('synthetic process-group notification refused')
        f.ns['os'].killpg=refuse
        self.assertEqual(f.run_role(),76)
        self.assertEqual(len([event for event in f.events if event[0]=='notification-refused']),2)
        self.assertIn(('kill-refused',f.proc.pid),f.events)
        self.assertEqual(f.ns['stop_signal'],signal.SIGTERM)
        self.assertTrue(f.proc.alive)
        self.assertTrue(f.descriptors.held())
    def test_output_close_after_observed_exit_never_dispatches_role(self):
        f=CallerFixture('normal')
        f.output_close_failure=True
        self.assertEqual(f.run_role(),75)
        self.assertFalse(f.proc.alive)
        self.assertTrue(f.proc.reaped)
        self.assertIsNone(f.ns['child'])
        self.assertFalse(f.descriptors.held())
        self.assertEqual(f.qualified_stub_calls,0)
    def test_missing_publication_descriptor_refuses_before_any_dispatch(self):
        f=CallerFixture('normal')
        with self.assertRaisesRegex(ValueError,'owned publication lease descriptor'):
            f.ns['run_step']('candidate-policy',['SYNTHETIC_NOT_EXECUTABLE'],f.state)
        self.assertIsNone(f.proc)
        self.assertEqual(f.states,[])
        self.assertEqual(f.descriptors.events,[])
    def test_boolean_descriptor_is_not_an_integer_authority_token(self):
        f=CallerFixture('normal')
        with self.assertRaisesRegex(ValueError,'invalid publication lease descriptor'):
            with f.ns['publication_lease'](lambda:None,descriptor=True):
                self.fail('invalid descriptor must not enter publication context')
        self.assertIsNone(f.ns['_publication_check'])
        self.assertIsNone(f.ns['_publication_descriptor'])
        self.assertIsNone(f.proc)
    def test_duplication_refusal_cannot_create_a_child(self):
        f=CallerFixture('normal')
        def refuse(*args):
            f.events.append(('duplicate-refused',))
            raise OSError('synthetic descriptor duplication refused')
        f.ns['fcntl'].fcntl=refuse
        self.assertEqual(f.run_role(),75)
        self.assertIn(('duplicate-refused',),f.events)
        self.assertIsNone(f.proc)
        self.assertFalse(f.descriptors.held())
        self.assertEqual(f.qualified_stub_calls,0)
    def test_legacy_output_context_failure_preserves_inconclusive_classification(self):
        f=CallerFixture('cleanup-refusal-close-failure')
        self.assertEqual(f.run_legacy(),76)
        self.assertTrue(f.proc.alive)
        self.assertFalse(f.proc.reaped)
        self.assertTrue(f.descriptors.held())
        self.assertIs(f.ns['child'],f.proc)

if __name__=='__main__':
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls)
                             for cls in (ActualCallerTests,RetainedFunctionTests,ExclusionBoundaryTests))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    payload={'source_sha256':SOURCE_SHA,'role_sha256':ROLE_SHA,'methods_run':result.testsRun,
        'failures':[t.id()for t,text in result.failures],'errors':[t.id()for t,text in result.errors],
        'forbidden_effect_attempts':DENIALS,
        'scope':'SOURCE_MOCK actual caller/callee bodies; virtual direct-child OFD exclusion only; not real leases, OS inheritance, deadline/resource or arbitrary-descendant closure'}
    print('ACTUAL_CALLER_RESULT='+json.dumps(payload,sort_keys=True))
    raise SystemExit(0 if result.wasSuccessful()and not DENIALS else 1)
