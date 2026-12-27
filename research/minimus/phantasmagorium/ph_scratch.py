"""PH-P02: test-only scratch flush optimization. Single-threaded process."""
from contextlib import contextmanager, ExitStack
import hashlib
import inspect
import os
from pathlib import Path
import sys
import textwrap
import types
from unittest.mock import patch
from ph_persistence import DeltaStore
from phantasmagorium import organ
from undertow import core, dreams, autobiography, ecology, private_workbench, v2

PINS = [(organ,'1220198aefdd1e6f6146c03036e55ba98378baf68da889aac1f16390d325344a'),
        (core,'405c6ac083e36e167675561c6e166cd247c7ad65aee02f59142c75fedf245611'),
        (dreams,'6a194ed5b1e6db5429295a36641106b25da0903ae758b85184bcbd8f3fb871db')]
for module, digest in PINS:
    if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() != digest:
        raise PermissionError('unqualified scratch writer')


class ScratchOS:
    def __init__(self, root):
        self.root = Path(root).resolve()
    def __getattr__(self, key):
        return getattr(os, key)
    def fsync(self, fd):
        # Only original temporary scratch files. Outside the tree, retain fsync.
        path = Path(os.readlink('/proc/self/fd/'+str(fd))).resolve()
        if self.root not in path.parents:
            return os.fsync(fd)
        if not path.is_file():
            raise PermissionError('invalid scratch file')


def scoped_function(fn, proxy):
    if inspect.getsource(fn).count('os.fsync(') != 1:
        raise RuntimeError('unexpected writer')
    env = dict(fn.__globals__, os=proxy)
    return types.FunctionType(fn.__code__, env, fn.__name__, fn.__defaults__, fn.__closure__)


class ScratchStore(DeltaStore):
    @contextmanager
    def _scratch_context(self):
        with super()._scratch_context() as tmp:
            proxy=ScratchOS(tmp)
            with ExitStack() as stack:
                stack.enter_context(patch.object(organ,'_atomic_write',scoped_function(organ._atomic_write,proxy)))
                stack.enter_context(patch.object(core.Undertow,'save',scoped_function(core.Undertow.save,proxy)))
                fn=scoped_function(dreams._atomic_json,proxy)
                for module in (dreams,autobiography,ecology,private_workbench,v2):
                    stack.enter_context(patch.object(module,'_atomic_json',fn))
                yield tmp

    # Preserve all validation, remove the second directory traversal.
    _source=textwrap.dedent(inspect.getsource(DeltaStore._restore))
    _source=_source.replace('existing = {}\n','existing = {}\n    directories = []\n')
    _source=_source.replace("elif not p.is_dir():\n            raise donor.IntegrityError('unexpected scratch entry')", "elif p.is_dir():\n            directories.append(p)\n        else:\n            raise donor.IntegrityError('unexpected scratch entry')")
    _source=_source.replace("sorted(root.rglob('*'), key=lambda q: len(q.parts), reverse=True)","sorted(directories, key=lambda q: len(q.parts), reverse=True)")
    _env=dict(DeltaStore._restore.__globals__)
    exec(compile(_source,'<single pass restore>','exec'),_env)
    _restore=_env['_restore']
