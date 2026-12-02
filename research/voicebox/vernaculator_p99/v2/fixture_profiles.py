"""Development fixtures, not independent style/generalization evidence."""
from pathlib import Path
import subprocess
import sys
from doctor_lives.voice_style import learn_profile
from profile_compile import compile_profile

SAMPLES = {
    "formal": ["I cannot say whether the result is reliable, and I do not know why it is not proven."] * 3,
    "casual": ["I can't say. I don't know. It isn't proven."] * 3,
}
REFERENCE = ["The experiment is not finished. We can examine the result later.",
             "The result requires further observation. We have no conclusion."]


def approved(voice, lines):
    return [{"speaker_id": voice, "origin": "authored_dialogue",
             "approved_for_style": True, "text": line} for line in lines]


def main():
    native_cli, directory = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    directory.mkdir(parents=True, exist_ok=True)
    for voice, samples in SAMPLES.items():
        legacy = directory / (voice + ".vnp1")
        subprocess.run([str(native_cli), "learn", str(legacy)],
                       input="\n".join(samples)+"\n", text=True, check=True)
        profile = learn_profile(voice, approved(voice, samples), "reference",
                                approved("reference", REFERENCE))
        (directory / (voice + ".vnp2")).write_bytes(
            compile_profile(profile, voice, 1, legacy.read_bytes()))


if __name__ == "__main__":
    main()
