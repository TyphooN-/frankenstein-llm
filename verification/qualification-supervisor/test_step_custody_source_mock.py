"""Isolate the irreversible source/mock audit hook from the pytest process."""
import json
import os
from pathlib import Path
import subprocess
import sys


def test_step_custody_actual_callers_source_mock(tmp_path):
    root = Path(__file__).resolve().parent
    (tmp_path / 'fixtures').mkdir()
    command = [sys.executable, '-I', '-B', str(root / 'step_custody_source_mock_fixture.py'),
               str(root / 'run_qualification.py'), str(root / 'hermes_role_gate.py')]
    environment = dict(os.environ, HERMES_CUSTODY_FIXTURE_ROOT=str(tmp_path))
    # Only this trusted source/mock test interpreter is launched. Its candidate
    # process, descriptor, signal, lock and network effects are intercepted.
    completed = subprocess.run(command, cwd=tmp_path, env=environment,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=30, check=False)
    raw = completed.stdout
    (tmp_path / 'source-mock-output.log').write_bytes(raw)
    assert completed.returncode == 0, raw[-16000:].decode('utf-8', errors='backslashreplace')
    records = [json.loads(line.partition(b'=')[2]) for line in raw.splitlines()
               if line.startswith(b'ACTUAL_CALLER_RESULT=')]
    assert len(records) == 1
    result = records[0]
    assert type(result['methods_run']) is int and result['methods_run'] == 31
    assert result['failures'] == [] and result['errors'] == []
    assert result['forbidden_effect_attempts'] == []
    assert result['scope'].startswith('SOURCE_MOCK ')
