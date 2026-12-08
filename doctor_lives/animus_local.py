"""One explicit ANIMUS research launch, using the existing local delivery path.

The certified default is unchanged. Use a separate disposable research state.
This is a launcher, not a second brain, scheduler, renderer or state store.
Always use this launcher for subsequent turns and resumes of that research state.
"""
import argparse
import os
from pathlib import Path
from contextlib import contextmanager

# Existing functions only. Keep the research flags explicit for reproducibility.
FLAGS = (
    "PRETORIUS_EXPERIMENTAL_CHARGE",
    "PRETORIUS_EXPERIMENTAL_SIGNIFICANCE",
    "PRETORIUS_EXPERIMENTAL_SOCIAL_APPRAISAL",
    "PRETORIUS_EXPERIMENTAL_SPONTANEOUS",
    "PRETORIUS_EXPERIMENTAL_HABITUATION",
    "PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE",
    "PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE",
    "PRETORIUS_RECOVERED_AFFECT_CURVE",
    "PRETORIUS_RECOVERED_SUBJECT_APPRAISAL",
    "PRETORIUS_RECOVERED_PRESSURES",
    "PRETORIUS_ANIMUS_VOICEBOX",
)


@contextmanager
def research_profile():
    prior = {name: os.environ.get(name) for name in FLAGS}
    try:
        os.environ.update({name:"1" for name in FLAGS})
        yield
    finally:
        for name, value in prior.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


PROFILE_MARKER = "animus:integrated-profile-v1"


def prepare_profile(brain, *, requested, resume=False):
    """Bind fresh local research state under the existing ownership restriction.

    Called while the existing local turn journal lease is held. The
    laboratory marker restricts state ownership; it does not register a
    physical source or confer a laboratory admission capability.
    """
    from .tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP
    current = brain.store.meta(PROFILE_MARKER)
    if not requested:
        if current is not None:
            raise PermissionError("Use the ANIMUS launcher for this research state")
        return
    if not all(os.environ.get(name) == "1" for name in FLAGS):
        raise PermissionError("Incomplete ANIMUS research profile")
    subject = TowerIpseity(brain)
    with brain.store.transaction() as db:
        if brain.store.meta("small-tower:world-binding-v1") is not None:
            raise PermissionError("Local ANIMUS profile cannot adopt Tower state")
        if current is None:
            if resume or brain.store.tick != 0 or brain.store.meta(LABORATORY_OWNERSHIP) is not None:
                raise PermissionError("Use a new ANIMUS research state; no history migration")
            brain.store.set_meta(LABORATORY_OWNERSHIP, "required", db)
            subject.initialize_owned_state(db)
            subject.admit_pinned_preawakening(db)
            brain.store.set_meta(PROFILE_MARKER, "1", db)
            brain.store.bump_state_version(db)
        elif current != "1" or brain.store.meta(LABORATORY_OWNERSHIP) != "required":
            raise PermissionError("Invalid ANIMUS profile binding")
        subject.verify_tail(db)
        for family in ("needs", "relationships", "concerns"):
            subject.require_prior_state(db, family)


def main(argv=None):
    parser = argparse.ArgumentParser(description="ANIMUS integrated research profile")
    parser.add_argument("--state", type=Path, required=True,
                        help="Separate ANIMUS research state; never certified production state")
    parser.add_argument("--model", default="qwen3:1.5b")
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--say")
    mode.add_argument("--resume", action="store_true")
    args=parser.parse_args(argv)
    from .ipseity_local import main as local_main
    forwarded=["--state",str(args.state),"--model",args.model,"--behavioral-realism","--animus-profile"]
    forwarded += ["--resume"] if args.resume else ["--say",args.say]
    with research_profile():
        return local_main(forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
