# Cold follow-up across two local written replies

The single written-reply lab demo imported each isolated sink journal with the
snapshot initializer. That initializer creates an `emissions` table and is not
a cumulative import. The operator adapter now uses a separate certified-lab
path that inserts one validated, current-clock, acknowledged file-sink receipt
without replacing earlier receipts. It verifies the supplied journal digest,
exact key and sink label, and updates storage custody. It does not admit
speech into autobiographical memory. The existing self-hearing operation,
including its exact question link, remains responsible for that. Neither the
generic snapshot import nor the Tower route is changed.

Run `test_certified_waking.py` with the normal certified suite arguments and
the local baseline `doctor_lives` package on PYTHONPATH. The test starts each
terminal invocation as a separate process against the same saved disposable
lab cartridge. After an actual written reply to Henry, Rosa and Henry each
ask what the Doctor just said to them. Rosa must receive no proposal. Henry
must get one tied to his real earlier delivery, written to a second file
with fresh explicit operator approval. Both journal rows must remain, Rosa's
question must stay pending, and reimport of the already used journal must
make no change.

This exercises a narrow, exact-wording recall path, not unscripted
conversation quality, live visitor ingress or completion of Expression.
