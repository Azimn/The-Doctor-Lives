"""EC-R07: shared affect repertoire, mixed reactions and signed effects."""
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "research/minimus/runtime/emotion_palette.h"
PYTHON = ROOT / "doctor_lives/emotion_palette.py"
SCALARS = ("valence","arousal","social","authority","autonomy","novelty",
           "achievement","isolation","threat","intimacy","control","creation")
EMOTIONS = ("joy","sorrow","fear","anger","pride","disappointment",
            "affection","loneliness","fascination","surprise","relief","boredom",
            "frustration","contentment")
CASES = (
    ("joy", {"valence":.6,"arousal":.5},.5),
    ("sorrow", {"valence":-.7,"arousal":-.5},.5),
    ("fear", {"threat":.7},.7),
    ("anger", {"valence":-.6,"authority":.8},.6),
    ("pride", {"valence":.6,"achievement":.7},.6),
    ("disappointment", {"valence":-.5,"achievement":-.7},.5),
    ("affection", {"valence":.8,"intimacy":.6,"social":.5},.5),
    ("loneliness", {"isolation":.6},.6),
    ("fascination", {"novelty":.7,"creation":.8},.7),
    ("surprise", {"novelty":.6,"arousal":.8},.6),
    ("relief", {"valence":.7,"control":.5,"arousal":.1},.5),
    ("boredom", {"novelty":-.7,"arousal":.2},.7),
    ("frustration", {"valence":-.8,"control":-.6},.6),
    ("contentment", {"valence":.8,"arousal":.1,"threat":.1},.8),
)
NEEDS = ("fatigue","affiliation","competence","autonomy","curiosity","continuity")


class SharedEmotionPalette(unittest.TestCase):
    @unittest.skipUnless(PYTHON.exists(), "ANIMUS palette")
    def test_python_profiles(self):
        from doctor_lives.emotion_palette import profile, need_deltas
        self.assertEqual(tuple(profile({})), EMOTIONS)
        self.assertTrue(all(v==0 for v in profile({}).values()))
        for name, scalars, expected in CASES:
            self.assertAlmostEqual(profile(scalars)[name], expected)
            self.assertTrue(all(-.06<=v<=.06 for v in need_deltas(scalars).values()))
        mixed=profile({"valence":.6,"achievement":.7,"threat":.5})
        self.assertAlmostEqual(mixed["pride"],.6)
        self.assertAlmostEqual(mixed["fear"],.5)
        self.assertLess(need_deltas({"valence":.4,"achievement":.6})["competence"],0)
        self.assertGreater(need_deltas({"valence":-.2,"threat":.5})["continuity"],0)
        with self.assertRaises(ValueError):
            profile({"threat":float("nan")})

    @unittest.skipUnless(NATIVE.exists() and shutil.which("cc"), "MINIMUS C99")
    def test_native_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src, lib=root/"probe.c",root/"probe.so"
            src.write_text('#include "emotion_palette.h"\n'
                'int probe(const double *a,double *out,double *d){'
                'const char *keys[]={"fatigue","affiliation","competence","autonomy","curiosity","continuity"};'
                'int i;if(!emotion_profile(a,out))return 0;'
                'for(i=0;i<6;i++)d[i]=emotion_need_delta(keys[i],out);return 1;}\n'
                'int enabled_probe(void){return emotion_palette_enabled();}\n')
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-pedantic",
                            "-shared","-fPIC","-I",str(NATIVE.parent),str(src),
                            "-lm","-o",str(lib)],check=True,capture_output=True)
            probe=ctypes.CDLL(str(lib)).probe
            probe.argtypes=[ctypes.POINTER(ctypes.c_double)]*3
            probe.restype=ctypes.c_int
            def run(scalars):
                a=(ctypes.c_double*12)(*[scalars.get(k,0) for k in SCALARS])
                out=(ctypes.c_double*14)();d=(ctypes.c_double*6)()
                self.assertEqual(probe(a,out,d),1)
                return dict(zip(EMOTIONS,out)),dict(zip(NEEDS,d))
            self.assertTrue(all(v==0 for v in run({})[0].values()))
            for name,scalars,expected in CASES:
                p,d=run(scalars)
                self.assertAlmostEqual(p[name],expected)
                self.assertTrue(all(-.06<=v<=.06 for v in d.values()))
            mixed,_=run({"valence":.6,"achievement":.7,"threat":.5})
            self.assertAlmostEqual(mixed["pride"],.6)
            self.assertAlmostEqual(mixed["fear"],.5)
            self.assertLess(run({"valence":.4,"achievement":.6})[1]["competence"],0)
            self.assertGreater(run({"valence":-.2,"threat":.5})[1]["continuity"],0)

    @unittest.skipUnless(PYTHON.exists(), "ANIMUS actual ingestion")
    def test_owned_need_effects(self):
        from doctor_lives.cognition import PretoriusBrain
        from doctor_lives.ingress import project_raw_ingress
        from doctor_lives.projection import ProjectionContext
        from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            founder=PretoriusBrain(root/"founder",neural_config=dict(
                neurons=128,sensory_dim=64,avg_recurrent_degree=8,
                input_degree=4,action_population_size=8))
            subject=TowerIpseity(founder)
            with founder.store.transaction() as db:
                founder.store.set_meta(LABORATORY_OWNERSHIP,"required",db)
                subject.initialize_owned_state(db)
                subject.admit_pinned_preawakening(db)
            for label,app,need,direction in (
                    ("pride",{"valence":.4,"achievement":.6},"competence",-1),
                    ("fear",{"valence":-.2,"threat":.5},"continuity",1),
                    ("fascination",{"valence":.2,"novelty":.6,"creation":.6},"curiosity",1),
                    ("loneliness",{"isolation":.6},"affiliation",1)):
                values=[];payloads=[]
                for mode in ("0","1","1"):
                    path=root/(label+str(len(values)))
                    shutil.copytree(founder.state_dir,path)
                    brain=PretoriusBrain(path)
                    event=project_raw_ingress(dict(channel="world",percept="I see a change in the room.",
                        source="laboratory-home:sensory:visual:eye:palette-"+label,
                        kind="observation",**app),context=ProjectionContext(subject_id="pretorius",
                        tick=brain.store.tick,source_state_digest=brain.store.digest()),_laboratory_verified=True)
                    with patch.dict(os.environ,{"PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE":mode}):
                        result=brain.ingest(event.experience,projected_event=event.event)
                    with closing(brain.store.connect()) as db:
                        values.append(db.execute("SELECT actual FROM needs WHERE key=?",(need,)).fetchone()[0])
                        payloads.append(json.loads(db.execute("SELECT e.payload_json FROM events e JOIN memories m ON e.id=m.source_event_id WHERE m.id=?",(result["memory_id"],)).fetchone()[0]))
                    self.assertIn(result["memory_id"],TowerIpseity(brain).owned_memory_ids())
                self.assertGreater(direction*(values[1]-values[0]),0)
                self.assertEqual(values[1],values[2])
                self.assertEqual(payloads[0],payloads[1])
                self.assertEqual(payloads[1],payloads[2])
                print("EC-R07",label,need,values)
            # Recover the older V4 curve in actual sequential ingress.
            # Build one fearful history, then fork identical recovery input.
            def admit(brain,label,app):
                event=project_raw_ingress(dict(channel="world",percept="I see a change in the room.",
                    source="laboratory-home:sensory:visual:eye:curve-"+label,
                    kind="observation",**app),context=ProjectionContext(subject_id="pretorius",
                    tick=brain.store.tick,source_state_digest=brain.store.digest()),_laboratory_verified=True)
                result=brain.ingest(event.experience,projected_event=event.event)
                self.assertIn(result["memory_id"],TowerIpseity(brain).owned_memory_ids())
                with closing(brain.store.connect()) as db:
                    value=db.execute("SELECT actual FROM needs WHERE key='continuity'").fetchone()[0]
                    payload=json.loads(db.execute("SELECT e.payload_json FROM events e JOIN memories m ON e.id=m.source_event_id WHERE m.id=?",(result["memory_id"],)).fetchone()[0])
                return value,payload
            source=root/"curve-history"
            shutil.copytree(founder.state_dir,source)
            history=PretoriusBrain(source)
            with patch.dict(os.environ,{"PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE":"1",
                                         "PRETORIUS_RECOVERED_AFFECT_CURVE":"0"}):
                for i in range(4):
                    prior,_=admit(history,"fear"+str(i),{"valence":-.2,"threat":.5})
            self.assertGreater(prior,.55)
            values=[];payloads=[]
            for flag in ("0","1","1"):
                path=root/("curve-recovery-"+str(len(values)))
                shutil.copytree(source,path)
                brain=PretoriusBrain(path)
                with patch.dict(os.environ,{"PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE":"1",
                                             "PRETORIUS_RECOVERED_AFFECT_CURVE":flag}):
                    value,payload=admit(brain,"relief",{"valence":.6,"control":.6})
                values.append(value);payloads.append(payload)
            self.assertLess(values[0],values[1])
            self.assertLess(values[1],prior)
            self.assertEqual(values[1],values[2])
            self.assertEqual(payloads[0],payloads[1])
            self.assertEqual(payloads[1],payloads[2])
            print("Recovered V4 fear-to-relief",prior,values)
