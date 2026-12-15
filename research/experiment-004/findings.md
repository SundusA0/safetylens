# Experiment 004 — observed calibration results

Implementation commit: `68d6dfdda1c7bf370724a02b180929f8fd9934bd`. [Successful run](https://github.com/SundusA0/safetylens/actions/runs/49621350651), 20 tests passed; 1,000 group bootstrap replicates, none skipped. [Exact aggregate output](calibration.json). One completed run verified, not a repeatability claim. The stage counts are 31,563 training, 7,222 calibration (2018), and 7,467 evaluation (2019). The latter period had been used in Experiment 003; this is exploratory development evaluation, not an independent test.

| Model | AUROC | Brier before | Brier after | 95% nominal cutoff recall | Queue fraction |
|---|---:|---:|---:|---:|---:|
| Ordinary logistic | 0.81508 | 0.05784 | 0.05539 | 0.95379 | 0.93424 |
| Balanced logistic | 0.81367 | 0.08931 | 0.05562 | 0.94891 | 0.92875 |

Balanced-minus-ordinary AUROC paired 95% percentile interval [-0.00599,0.00308]. After sigmoid calibration, the Brier difference interval [-0.000070,0.000546] also includes zero. Ordinary calibrated model recall interval at 95% nominal cutoff [0.94859,0.95856]; 99% nominal cutoff point recall 0.99053, interval [0.98821,0.99271], queue fraction 0.98219. Neither lower bound clears its nominal target. Calibration preserved rankings and queue selections. Brier improvements are descriptive. Fixed bins are sparsely populated at low scores; ECE is binning-dependent and cannot establish calibration alone.

Decision: ordinary sigmoid-calibrated logistic is a provisional simpler candidate for future study, not a deployment model. Intervals condition on fitted models and cutoffs, omit model refitting and temporal shift. No claim of external validity, clinical effectiveness, reduced labor, or safe exclusion of articles. All items require review. Runtime metadata is archived; Experiment 003 numeric variation remains unexplained. Original test results are not updated.
