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
    forwarded=["--state",str(args.state),"--model",args.model,"--behavioral-realism"]
    forwarded += ["--resume"] if args.resume else ["--say",args.say]
    with research_profile():
        return local_main(forwarded)


if __name__ == "__main__":
    raise SystemExit(main())
