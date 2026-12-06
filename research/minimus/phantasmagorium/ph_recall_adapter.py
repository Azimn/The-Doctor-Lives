"""Opt-in donor recall adapter. The donor owns composition and its journal.
No independent state, factual promotion or delivery authority is introduced.
Install only inside the isolated, source-verified donor worker.
"""
import ctypes as C
import math
import random


def install(organ_type, library):
    """Bind native selection/realization to the real donor facade.

    The reference RNG supplies its original uniform draw; the native RNG
    migration is independent. Return the original method for diagnostics.
    No fallback after an invalid journal or native error.
    """
    lib = C.CDLL(str(library))
    L, D, I = C.c_int64, C.c_double, C.c_int
    lib.ph_recall_index.argtypes = [C.POINTER(L), C.POINTER(D), C.POINTER(I), C.c_size_t, C.c_uint, D, D]
    lib.ph_recall_index.restype = I
    lib.ph_recall_text.argtypes = [C.c_char_p, C.c_char_p, C.c_size_t]
    lib.ph_recall_text.restype = I
    original = organ_type.recollect

    def recollect(self, *, seed=0, recent_nights=7, threshold=.25):
        if type(seed) is not int or seed < 0 or type(recent_nights) is not int or not 1 <= recent_nights <= 90:
            raise ValueError('invalid recollection arguments')
        if type(threshold) not in (int, float) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError('invalid recall threshold')
        # The original donor exposes only character-safe eligible packets.
        # Preserve its filtering and original journal order before native rank.
        rows = self.dreamer.recalled_v2(threshold=threshold)
        if len(rows) > 10000:
            raise ValueError('native recollection journal exceeds bound')
        for row in rows:
            if (row.get('epistemic_status') != 'dreamed_not_lived' or
                any(row.get(k) is not False for k in ('factual_memory_eligible', 'world_fact_authority', 'tool_authority')) or
                type(row.get('day')) is not int or not 0 <= row['day'] < 2**63 or
                type(row.get('recall_strength')) not in (int, float) or
                not 0 <= row['recall_strength'] <= 1 or
                type(row.get('report')) is not str or '\0' in row['report']):
                raise ValueError('invalid donor recollection packet')
        n = len(rows)
        days = (L*n)(*(r['day'] for r in rows))
        strengths = (D*n)(*(r['recall_strength'] for r in rows))
        mask = (I*n)(*([1]*n))
        draw = random.Random(seed).random() if n else 0.
        index = lib.ph_recall_index(days, strengths, mask, n, recent_nights, threshold, draw)
        if index < -1 or index >= n:
            raise RuntimeError('native recall selection refused')
        output = C.create_string_buffer(2820)
        report = rows[index]['report'].encode('utf-8') if index >= 0 else None
        if lib.ph_recall_text(report, output, len(output)) != int(index >= 0):
            raise RuntimeError('native recollection realization refused')
        return {'kind': 'fictional_recollection', 'epistemic_status': 'dreamed_not_lived',
                'marked': True, 'factual_memory_eligible': False,
                'world_fact_authority': False, 'tool_authority': False,
                'text': output.value.decode('utf-8'), 'has_recollection': index >= 0}

    organ_type.recollect = recollect
    return original
