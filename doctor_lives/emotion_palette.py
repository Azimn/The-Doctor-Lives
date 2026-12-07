"""Experimental differentiated affect. Multiple reactions may coexist.
Names describe appraisal patterns, not verified subjective reports.
No new storage: the existing needs integrate bounded changes and relax normally.
"""
import math
import os

EMOTIONS = ["joy","sorrow","fear","anger","pride","disappointment","affection","loneliness","fascination","surprise","relief","boredom","frustration","contentment"]
NEEDS = ["fatigue","affiliation","competence","autonomy","curiosity","continuity"]
WEIGHTS = (
    (0, -.012, -.012, 0, .012, -.008),  # joy
    (.012, .025, .012, 0, -.020, .016),  # sorrow
    (.020, 0, 0, .010, -.020, .030),  # fear
    (.020, 0, 0, .035, -.012, .010),  # anger
    (0, 0, -.035, -.010, .015, -.010),  # pride
    (0, 0, .030, 0, -.015, .010),  # disappointment
    (0, -.035, 0, 0, 0, -.015),  # affection
    (.008, .040, 0, 0, -.008, .008),  # loneliness
    (0, 0, -.010, 0, .040, 0),  # fascination
    (.012, 0, 0, 0, .030, .005),  # surprise
    (-.020, 0, 0, -.010, 0, -.025),  # relief
    (0, 0, 0, 0, .030, 0),  # boredom
    (.018, 0, .025, .018, -.010, .010),  # frustration
    (-.015, -.015, -.012, 0, 0, -.010),  # contentment
)


def enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE") == "1"


def profile(scalars):
    def p(key, sign=1):
        value = float(scalars.get(key, 0.0))
        if not math.isfinite(value) or not -1 <= value <= 1:
            raise ValueError("Invalid emotion appraisal scalar")
        return max(0.0, sign * value)
    vp = p("valence")
    vn = p("valence", -1)
    ap = p("arousal")
    an = p("arousal", -1)
    sp = p("social")
    np = p("novelty")
    nn = p("novelty", -1)
    achp = p("achievement")
    achn = p("achievement", -1)
    iso = p("isolation")
    th = p("threat")
    ip = p("intimacy")
    cn = p("control", -1)
    ctlp = p("control")
    cp = p("creation")
    coercion = min(1.0, max(0.0, p("authority") - float(scalars.get("autonomy", 0.0))))
    # Validate autonomy even if its value is negative.
    p("autonomy")
    return dict(zip(EMOTIONS, (
        min(vp,ap),  # joy
        min(vn, max(an, iso)),  # sorrow
        th,  # fear
        min(vn, max(coercion, cn)),  # anger
        min(vp, achp),  # pride
        min(vn, achn),  # disappointment
        min(vp, ip, sp),  # affection
        iso,  # loneliness
        min(np, max(cp, vp)),  # fascination
        min(np, ap),  # surprise
        min(vp, ctlp, max(0.0, 1.0-ap), max(0.0, 1.0-th)),  # relief
        min(nn, max(0.0, 1.0-ap)),  # boredom
        min(vn, max(achn, cn)),  # frustration
        min(vp, max(0.0, 1.0-ap), max(0.0, 1.0-th)),  # contentment
    )))


def need_deltas(scalars):
    values = profile(scalars)
    return {key: max(-.06, min(.06, sum(values[e] * WEIGHTS[i][j]
                  for i, e in enumerate(EMOTIONS))))
            for j, key in enumerate(NEEDS)}
