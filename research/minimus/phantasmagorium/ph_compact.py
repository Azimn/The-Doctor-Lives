"""PH-P03: explicitly requested idle compaction; never part of rollback."""
from ph_scratch import ScratchStore


class CompactStore(ScratchStore):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.compactions=[]

    def finish(self):
        # Caller owns the idle maintenance boundary. No other concurrent users.
        with self._lock:
            if self._cache is None:
                self.close()
                return
            before=self.db_path.stat().st_size
            with self.connection() as con:
                con.execute('VACUUM')
                if con.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0]!=0:
                    raise RuntimeError('compaction checkpoint busy')
            after=self.db_path.stat().st_size
            self.compactions.append([before,after])
            self.close()
