"""PH-P01 experimental scratch-cache/delta adapter; exact pinned donor only."""
import hashlib
import inspect
import os
from pathlib import Path
import tempfile
import textwrap
import threading
from contextlib import contextmanager
from phantasmagorium import store as donor

PIN = '80d2fdb3c5f157d0db2fec5e707670b03ffb76371787d568b9a66d3954f79008'


def _build_transaction():
    if hashlib.sha256(Path(donor.__file__).read_bytes()).hexdigest() != PIN:
        raise PermissionError('unqualified donor store source')
    src = textwrap.dedent(inspect.getsource(donor.OrganStore.transact))
    replacements = [
        ('with tempfile.TemporaryDirectory(prefix="phantasmagorium-tx-") as tmp:',
         'with self._scratch_context() as tmp:'),
        ('con.execute("DELETE FROM files")\n                con.executemany("INSERT INTO files(path, content, sha256) VALUES (?, ?, ?)", captured)',
         'self._persist_delta(con, captured)')]
    for old, new in replacements:
        if src.count(old) != 1:
            raise RuntimeError('unexpected original transaction body')
        src = src.replace(old, new)
    env = dict(vars(donor))
    exec(compile(src, '<pinned donor transaction with scratch/delta substitutions>', 'exec'), env)
    return env['transact']


class DeltaStore(donor.OrganStore):
    """SQLite remains sole authority. A private cache is checked, never trusted."""
    _transaction = _build_transaction()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cache = None
        self._lock = threading.RLock()
        self.metrics = dict(restored_bytes=0, restored_files=0, written_bytes=0,
                            written_rows=0, deleted_rows=0)

    def close(self):
        with self._lock:
            if self._cache is not None:
                self._cache.cleanup()
                self._cache = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def _scratch_context(self):
        if self._cache is None:
            self._cache = tempfile.TemporaryDirectory(prefix='minimus-phanta-cache-')
        yield self._cache.name

    def transact(self, handler, *, request_id=None, digest=None):
        with self._lock:
            try:
                return self._transaction(handler, request_id=request_id, digest=digest)
            except BaseException:
                self.close()
                raise

    def _restore(self, con, root):
        root = Path(root)
        # Audit the cache before traversing or writing paths. It is private to
        # this instance, not a defense against a malicious same-user process.
        if root.is_symlink() or not root.is_dir():
            raise donor.IntegrityError('invalid scratch root')
        existing = {}
        for p in root.rglob('*'):
            if p.is_symlink():
                raise donor.IntegrityError('unexpected scratch symlink')
            if p.is_file():
                existing[p.relative_to(root).as_posix()] = p
            elif not p.is_dir():
                raise donor.IntegrityError('unexpected scratch entry')
        total = 0
        count = 0
        for name, blob, digest in con.execute('SELECT path, content, sha256 FROM files ORDER BY path'):
            rel = self._safe_path(name)
            total += len(blob)
            count += 1
            if (donor.checksum(blob) != digest or len(blob) > self.MAX_FILE
                    or total > self.MAX_TOTAL or count > self.MAX_FILES):
                raise donor.IntegrityError('invalid authoritative snapshot')
            dest = root / rel
            cached = existing.pop(name, None)
            if cached is not None and cached.stat().st_size == len(blob) and cached.read_bytes() == blob:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob)
            try:
                dest.chmod(0o600)
            except OSError:
                pass
            self.metrics['restored_bytes'] += len(blob)
            self.metrics['restored_files'] += 1
        for p in existing.values():
            p.unlink()
        # Empty directories are not part of the authoritative snapshot.
        for p in sorted(root.rglob('*'), key=lambda q: len(q.parts), reverse=True):
            if p.is_dir() and not any(p.iterdir()):
                p.rmdir()

    def _persist_delta(self, con, captured):
        old = dict(con.execute('SELECT path, sha256 FROM files'))
        for path, content, sha in captured:
            previous = old.pop(path, None)
            # Equality of verified content hashes is the same SHA256 identity
            # assumption used by the original store's restoration contract.
            if previous == sha:
                continue
            con.execute('INSERT INTO files(path,content,sha256) VALUES (?,?,?) '
                        'ON CONFLICT(path) DO UPDATE SET content=excluded.content,sha256=excluded.sha256',
                        (path, content, sha))
            self.metrics['written_bytes'] += len(content)
            self.metrics['written_rows'] += 1
        for path in old:
            con.execute('DELETE FROM files WHERE path=?', (path,))
            self.metrics['deleted_rows'] += 1
