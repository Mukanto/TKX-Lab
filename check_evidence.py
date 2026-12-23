"""Build a single-file Truth_Gate study. This script never reads study data."""
from pathlib import Path

SUITE = '''
from truth_gate import Budget, Control, Criterion, Premise, Study, World


def direct(d):
    return evidence(d["direct"], "direct", d["selected"])["passed"]


def peer(d):
    return evidence(d["peer"], "peer")["passed"]


def plus(rng):
    return {key: rng.uniform(0.015, 0.06, 10) for key in ("direct", "peer", "selected")}


def equal(d, rng):
    return dict(d, direct=np.zeros(10), peer=np.zeros(10))


def inconsistent(d, rng):
    # Keep the average above both floors, but only 8 out of 10 wins.
    x = np.array([0.05]*8 + [-0.001]*2)
    return dict(d, direct=x.copy(), peer=x.copy())


def too_small(d, rng):
    return dict(d, direct=d["direct"]/20, peer=d["peer"]/20)


def negative(d, rng):
    return dict(d, selected=-d["selected"])


def null(rng):
    return {k: rng.normal(0, 0.01, 10) for k in ("direct", "peer", "selected")}


IDS = ["direct", "peer"]
STUDY = Study(
    name="TKX K04 and K05 decision rules on synthetic fold-level summaries",
    criteria=[Criterion("direct", direct), Criterion("peer", peer)],
    worlds={"plus": World(plus), "null": World(null),
            "minus": World(lambda rng: equal(plus(rng), rng), derived_from="plus",
                           change="mean contrasts set to zero")},
    premises=[Premise("material_margin", too_small, "tested", IDS, magnitude=(0.95, 1.0))],
    controls=[Control("eight_wins", IDS, transform=inconsistent),
              Control("nonpositive_selection", ["direct"], transform=negative)],
    budget=Budget(samples=500),
)
'''


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    out = root / "reports"
    out.mkdir(exist_ok=True)
    (out / "evidence_study.py").write_text(
        (root / "evidence.py").read_text(encoding="utf-8") + "\n" + SUITE,
        encoding="utf-8", newline="\n")
