"""Evidence-gated HBRI scoring. No automatic behavioral or human verdicts."""
from __future__ import annotations

WEIGHTS = {
    "individuality": 12, "agency": 12, "emotion": 10,
    "conversation": 12, "relationships": 10, "autobiography": 10,
    "situational_adaptation": 8, "embodiment": 8, "fallibility": 6,
    "independent_life": 6, "development": 6,
}
ANCHORS = (
    "demonstrated failure", "fragmentary", "inconsistent",
    "credible but incompletely qualified", "sustained independent demonstration",
)


def assess(ratings: dict) -> dict:
    """Accept explicitly evidenced ratings only, never infer them from tests."""
    unknown = set(ratings) - set(WEIGHTS)
    if unknown:
        raise ValueError(f"Unknown categories: {sorted(unknown)}")
    categories = {}
    covered = 0
    total = 0.0
    for category, weight in WEIGHTS.items():
        entry = ratings.get(category)
        if entry is None:
            categories[category] = {"weight": weight, "rating": None,
                                    "points": None, "status": "unassessed"}
            continue
        rating = entry["rating"]
        refs = entry["evidence"]
        if type(rating) is not int or not 0 <= rating <= 4:
            raise ValueError("Rating must be an integer from 0 to 4")
        if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r.strip() for r in refs):
            raise ValueError("A rating requires explicit evidence references")
        if not isinstance(entry.get("evaluator"), str) or not entry["evaluator"].strip():
            raise ValueError("Identify the evaluator")
        if rating == 4 and entry.get("independent_human") is not True:
            raise ValueError("Highest anchor requires independent human assessment")
        points = weight * rating / 4
        categories[category] = dict(entry, weight=weight, points=points,
                                    status=ANCHORS[rating])
        total += points
        covered += weight
    return {"categories": categories, "assessed_weight": covered,
            "aggregate": total if covered == 100 else None,
            "partial_points": total if covered else None,
            "maximum": 100}
