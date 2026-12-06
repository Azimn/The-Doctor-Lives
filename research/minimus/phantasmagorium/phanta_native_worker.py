"""Opt-in transition worker: exact original V1.0 donor protocol with native recall.
Caller must authenticate source memory, verify the owning subject, and perform
canonical admission/commit. This worker has no durable state or authority.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

PIN = '31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
WORKER_SHA256 = '54adae98c2adff8860158420067f176a89c3882d0ffed117c3329b762e25a4c6'
LIMIT = 8_000_000
HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[2]/'doctor_lives/lab_phantasmagorium.py'
MARKER = '    from phantasmagorium import Phantasmagorium\n'
HOOK = '''    sys.path.insert(0, sys.argv[2])
    from ph_recall_adapter import install
    class NativeRecallPhantasmagorium(Phantasmagorium):
        pass
    install(NativeRecallPhantasmagorium, sys.argv[3])
    Phantasmagorium = NativeRecallPhantasmagorium
'''


def load_worker(source=REFERENCE):
    tree = ast.parse(Path(source).read_text(encoding='utf-8'))
    nodes = [n for n in tree.body if isinstance(n, ast.Assign) and
             any(isinstance(t, ast.Name) and t.id == 'WORKER' for t in n.targets)]
    if len(nodes) != 1:
        raise PermissionError('Missing pinned original worker')
    worker = ast.literal_eval(nodes[0].value)
    if (type(worker) is not str or hashlib.sha256(worker.encode()).hexdigest() != WORKER_SHA256 or
            worker.count(MARKER) != 1):
        raise PermissionError('Unreviewed original worker')
    return worker


def run_worker(archive, request, *, library=None, source=REFERENCE):
    """Return original protocol output, without persisting it. None = reference control.

    Only a trusted, locally built library may be provided. This is an internal
    worker boundary, not a sandbox for untrusted requests or native code.
    """
    archive = Path(archive)
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size > 2_000_000:
        raise PermissionError('Exact donor archive required')
    archive = archive.resolve(strict=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != PIN:
        raise PermissionError('Unreviewed donor archive')
    if type(request) is not dict or request.get('pin') != PIN:
        raise PermissionError('Exact donor request pin required')
    payload = json.dumps(request, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    if len(payload.encode()) > LIMIT:
        raise ValueError('Request exceeds bound')
    worker = load_worker(source)
    argv = [sys.executable, '-I', '-c', worker, str(archive)]
    if library is not None:
        library = Path(library).resolve(strict=True)
        if not library.is_file():
            raise ValueError('Native library required')
        argv = [sys.executable, '-I', '-c', worker.replace(MARKER, MARKER+HOOK),
                str(archive), str(HERE), str(library)]
    proc = subprocess.run(argv, input=payload, capture_output=True, text=True,
                          encoding='utf-8', timeout=30, cwd=archive.parent)
    if proc.returncode or len(proc.stdout.encode()) > LIMIT:
        raise RuntimeError('Donor worker refused: '+proc.stderr[-500:])
    result = json.loads(proc.stdout)
    if type(result) is not dict or set(result) != {'files','result','recall','echo'} or type(result['files']) is not dict:
        raise PermissionError('Unexpected donor output')
    return result
