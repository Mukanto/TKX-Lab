# Optional Truth_Gate checks

[Truth_Gate 0.5.1](https://github.com/Mukanto/truth_gate/tree/41967f5e6c325dd505c291104ba103d01c32300e) runs separately from TKX-Lab. These studies use synthetic fold summaries only. They exercise the production [K02 decision](../decision.py) and [K04/K05 rules](../evidence.py). The generators copy each rule into a single local study file to avoid importing local modules inside the runner. The upstream repository stays unchanged.

## Observations on 23 December 2026

K02 checks followed the first K02 measurements and preceded K03. K04/K05 checks preceded the new panel scores. K06 reused the peer rule after seeing K05.

| Study | Verdict | Positive passes | Noise passes | Null passes |
|---|---|---:|---:|---:|
| K02 fixed | NOT_FALSIFIABLE | 1/1 | 1/3 | — |
| K02 variable | FALSIFIABLE | 500/500 | 7/500 | 1/500 |
| K04 direct | FALSIFIABLE | 500/500 | 4/500 | 0/500 |
| K05 peer | FALSIFIABLE | 500/500 | 3/500 | 6/500 |

The fixed check raised K5_HOLDS_ON_NOISE. The variable study changes the input distribution and repetition schedule while retaining the decision function. Both results matter. All explicit negative controls recorded zero passes. The peer rule sometimes passed by chance under its null. These frequencies depend on the simulated worlds. They are not calibrated probabilities of false discovery on historical data.

All three certificate bodies reproduced locally with Python 3.14.2 and NumPy 2.4.1. Falsifiability only means the tested rule can fail in specified conditions. These checks cannot establish data quality, forecasting skill, scientific novelty or operational benefit.

## Run in a separate environment

Install the project requirements and Git first. Execute each command separately from the project root. The fixed check can exit with nonzero status as discussed above. The standalone certificates stay local.

```sh
python -m pip install --no-deps "git+https://github.com/Mukanto/truth_gate.git@41967f5e6c325dd505c291104ba103d01c32300e"
python -B check_k02.py
python -B -m truth_gate check reports/k02_study.py --out reports/fixed.json
python -B -m truth_gate verify reports/fixed.json reports/k02_study.py
python -B -m truth_gate check reports/k02_variable.py --out reports/variable.json
python -B -m truth_gate verify reports/variable.json reports/k02_variable.py
python -B check_evidence.py
python -B -m truth_gate check reports/evidence_study.py --out reports/k04-k05-gate.json
python -B -m truth_gate verify reports/k04-k05-gate.json reports/evidence_study.py
```
