# Lab written delivery linked to a pending visitor question

The certified lab journal accepts a host-supplied key of the form `lab-reply:<exact visitor event ID>`. This does not authorize or perform delivery. After the existing trusted journal import and certified self-hearing recognize the already acknowledged written line, the native transaction can mark that exact still-open `consider_reply` event as `linked_delivery`. Its historical record remains intact and records the exact delivered-content digest, self-heard event and memory, key, and resolution tick. A key for a superseded event is not redirected to the newer question. Prose alone, including addressing someone by name, does not close anything.

The native lab run forks one cartridge with independent, identical questions from Rosa and Henry. It compares a generic sentence, an addressed but unbound sentence, the same sentence bound to Rosa's exact current event, and the same sentence bound to a superseded Rosa event. The positive case also injects an interruption before the atomic commit and checks rollback, followed by cold acknowledgement and a byte-immutable retry.

This is a lab mechanism for tracking a trusted host's written response, not proof of recipient reading, semantic adequacy, autonomous realization or live Tower replies. It does not extend delivery authority. The Tower and legacy paths do not invoke this lab reconciler.

Reproduce with the [certified waking suite](../2026-12-17-native-visitor-question-resume/README.md).
