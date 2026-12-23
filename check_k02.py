"""Create a self-contained Truth_Gate study from the actual production rule."""
from pathlib import Path

STUDY_SOURCE = '''
import numpy as np
from truth_gate import Control, Criterion, Premise, Study, World


def passes(data):
    return decide(data["gain"], data["random"], data["volume"])["supported"]


def plus(rng):
    baseline = np.linspace(0.5, 1.4, 10)
    return {"gain": baseline + 2., "volume": baseline, "random": baseline / 2}


def volume_tie(d, rng):
    return {**d, "gain": d["volume"].copy()}


def random_tie(d, rng):
    return {**d, "random": d["gain"].copy()}


def too_few_positive(d, rng):
    # Subtract a common offset in four periods. Pairwise margins stay unchanged.
    shift = np.array([5.] * 4 + [0.] * 6)
    return {k: v - shift for k, v in d.items()}


STUDY = Study(
    name="K02 transfer beats both baselines with positive gains in at least 70 percent of periods",
    criteria=[Criterion("transfer", passes)],
    worlds={"plus": World(plus), "minus": World(lambda rng: volume_tie(plus(rng), rng),
            derived_from="plus", change="selection and volume now give equal gain")},
    controls=[Control("match_random", ["transfer"], transform=random_tie),
              Control("positive_only_six", ["transfer"], transform=too_few_positive)],
    premises=[Premise("beats_volume", volume_tie, "tested", ["transfer"], magnitude=(2., 2.))],
    deterministic=True,
)
'''


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    output = root / "reports"
    output.mkdir(exist_ok=True)
    source = (root / "decision.py").read_text(encoding="utf-8")
    (output / "k02_study.py").write_text(source + "\n" + STUDY_SOURCE, encoding="utf-8", newline="\n")
    # Supplement, never replace the deterministic three-noise-probe result.
    supplement = '''
from truth_gate import Budget
from dataclasses import replace

def variable(rng):
    baseline = rng.uniform(0.5, 1.4, size=10)
    return {"gain": baseline + rng.uniform(1., 2., size=10),
            "volume": baseline, "random": baseline / 2}

def null(rng):
    return {key: rng.normal(size=10) for key in ("gain", "volume", "random")}

STUDY = replace(STUDY, deterministic=False, budget=Budget(samples=500), worlds={
    "plus": World(variable),
    "minus": World(lambda rng: volume_tie(variable(rng), rng),
                   derived_from="plus", change="selection now tied with volume"),
    "null": World(null),
})
'''
    (output / "k02_variable.py").write_text(source + "\n" + STUDY_SOURCE + supplement,
                                              encoding="utf-8", newline="\n")
