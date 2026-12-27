"""EX-N05: substitute native journal operations in the pinned research host.
The original local_turn owns source admission, language and cognitive state.
This adapter is a test/integration bridge, not a deployed Python dependency.
"""
from contextlib import contextmanager, ExitStack
import ctypes as C
import os
from pathlib import Path
from unittest.mock import patch

from self_hearing_adapter import Span, span, verify_host, installed as hearing_installed

class Receipt(C.Structure):
    _fields_ = [('text', C.c_char * 16001), ('digest', C.c_char * 65),
                ('sink', C.c_char * 321), ('utc', C.c_char * 321),
                ('bmt', C.c_char * 321), ('beat', C.c_char * 321),
                ('text_n', C.c_int), ('sink_n', C.c_int), ('utc_n', C.c_int),
                ('bmt_n', C.c_int), ('beat_n', C.c_int),
                ('tick', C.c_int64), ('neural_tick', C.c_int64)]

class Ack(C.Structure):
    _fields_ = [(name, Span) for name in ('key', 'digest', 'sink', 'utc', 'bmt', 'beat')]

Sink = C.CFUNCTYPE(C.c_int, C.c_void_p, Span, Span, Span, C.POINTER(Ack))

def unpack(value, field):
    n = getattr(value, field + '_n')
    if n == -1:
        return None
    cap = 16000 if field == 'text' else 320
    if not 0 <= n <= cap:
        raise ValueError('Invalid native receipt length')
    return C.string_at(C.addressof(value) + getattr(Receipt, field).offset, n).decode('utf-8')

def decode_span(value):
    # c_char_p fields return NUL-terminated bytes on access. Read the pointer
    # itself from the struct so embedded NULs survive the explicit length.
    if value.n < 0:
        raise ValueError('Invalid native span')
    address = C.c_void_p.from_address(C.addressof(value) + Span.p.offset).value
    if address is None:
        raise ValueError('Missing native span')
    return C.string_at(address, value.n).decode('utf-8')

def bind(libpath):
    lib = C.CDLL(str(Path(libpath).resolve()))
    lib.min_speech_prepare.argtypes = [C.c_char_p, Span, Span, C.c_int64, C.c_int64]
    lib.min_speech_inspect.argtypes = [C.c_char_p, Span, C.POINTER(Receipt)]
    lib.min_speech_deliver.argtypes = [C.c_char_p, Span, Sink, C.c_void_p, C.POINTER(Receipt)]
    for name in ('min_speech_prepare', 'min_speech_inspect', 'min_speech_deliver'):
        getattr(lib, name).restype = C.c_int
    return lib

@contextmanager
def journal_installed(sp, lib, counts):
    cls = sp.SpeechEmissionJournal
    def path(j):
        return os.fsencode(next(row[2] for row in j._db.execute('PRAGMA database_list') if row[1] == 'main'))
    def inspect(j, key):
        out = Receipt()
        rc = lib.min_speech_inspect(path(j), span(key), C.byref(out))
        counts['inspect'] += 1
        if rc < 0:
            raise sp.SpeechEmissionUncertain('Native journal inspection rejected')
        return rc, out
    def row(j, key):
        rc, out = inspect(j, key)
        if rc == 0:
            return None
        return (unpack(out, 'text'), out.digest.decode('ascii'),
                ('prepared', 'emitting', 'acknowledged')[rc-1], unpack(out, 'sink'),
                out.tick, out.neural_tick, unpack(out, 'utc'), unpack(out, 'bmt'), unpack(out, 'beat'))
    def prepare(j, key, text, *, before_tick, before_neural_tick):
        if type(key) is not str or not key or type(text) is not str:
            raise TypeError('Only keyed textual speech can be prepared')
        if not text.strip() or len(text) > 4000:
            raise ValueError('Speech must be nonblank and at most 4000 characters')
        if any(type(t) is not int or not 0 <= t < 2**63 for t in (before_tick, before_neural_tick)):
            raise ValueError('Unsupported native tick domain')
        rc = lib.min_speech_prepare(path(j), span(key), span(text), before_tick, before_neural_tick)
        if rc != 0:
            raise sp.SpeechEmissionUncertain('Native speech preparation rejected')
        counts['prepare'] += 1
        return text
    def emit(j, key, sink):
        # Keep all callback buffers alive until min_speech_deliver returns.
        keepalive, errors = [], []
        @Sink
        def callback(_, rawkey, rawtext, rawhash, ack):
            try:
                k, text, digest = map(decode_span, (rawkey, rawtext, rawhash))
                counts['sink'] += 1
                result = sink(text, k)
                if (type(result) is not sp.SpeechSinkAck or result.delivery_key != k
                    or result.content_sha256 != digest or type(result.sink_id) is not str
                    or not result.sink_id.strip() or len(result.sink_id) > 80):
                    raise sp.SpeechEmissionUncertain('Output sink failed to attest exactly the emitted text')
                stamp = sp.engineer_time()
                fields = tuple(span(x) for x in (k, digest, result.sink_id, stamp.utc_iso, stamp.bmt_date, stamp.beat))
                keepalive.extend(fields)
                ack[0] = Ack(*fields)
                return 0
            except BaseException as exc:
                errors.append(exc)
                return -1
        out = Receipt()
        rc = lib.min_speech_deliver(path(j), span(key), callback, None, C.byref(out))
        if errors:
            raise errors[0]
        if rc not in (1, 3):
            raise sp.SpeechEmissionUncertain('Native speech delivery uncertain; never repeat')
        counts['ack'] += int(rc == 1)
        counts['replay'] += int(rc == 3)
        return sp.SpeechEmissionReceipt(key, unpack(out,'sink'), out.digest.decode('ascii'),
                                        unpack(out,'text'), out.tick, out.neural_tick,
                                        unpack(out,'utc'), unpack(out,'bmt'), unpack(out,'beat'))
    # Leave original initialization and migration in the reference host. Its
    # prepared_text method uses the substituted read-only _row implementation.
    with patch.object(cls, '_row', row), patch.object(cls, 'prepare', prepare), patch.object(cls, 'emit_once', emit):
        yield counts

@contextmanager
def installed(libpath):
    from doctor_lives import speech_emission as sp, tower_ipseity as host
    verify_host(host)
    lib = bind(libpath)
    counts = dict(inspect=0, prepare=0, sink=0, ack=0, replay=0)
    with ExitStack() as stack:
        hearing = stack.enter_context(hearing_installed(libpath))
        stack.enter_context(journal_installed(sp, lib, counts))
        yield {'journal': counts, 'hearing': hearing}
