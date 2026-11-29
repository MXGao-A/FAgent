# Validation vs test, and robust choice of portfolio size

Validation = 2021, test = 2022-01 .. 2025-12. Excess return after costs, TopkDropout.

## Correlation of validation and test metrics

| pool | label | cells | ARR Pearson | ARR Spearman | IR Pearson | IR Spearman | IR Spearman (seed-avg) |
|---|---|---|---|---|---|---|---|
| csi1000 | 1d | 200 | 0.39 | 0.15 | 0.57 | 0.38 | 0.61 |
| csi1000 | 5d | 200 | 0.11 | 0.11 | 0.42 | 0.34 | 0.49 |

Per k (Spearman of validation vs test IR across libraries and seeds):

| pool | label | k=1 | k=5 | k=10 | k=20 | k=30 | k=50 | k=100 | k=200 |
|---|---|---|---|---|---|---|---|---|---|
| csi1000 | 1d | -0.07 | -0.16 | -0.28 | -0.01 | -0.02 | 0.32 | 0.45 | 0.26 |
| csi1000 | 5d | 0.03 | -0.18 | 0.08 | 0.09 | 0.02 | 0.21 | 0.04 | 0.27 |

## Robust choice of k from validation

| pool | label | library | chosen k | test ARR (seed-avg) | test IR | k=50 test ARR | k=50 test IR | best k in hindsight | its test ARR |
|---|---|---|---|---|---|---|---|---|---|
| csi1000 | 1d | all libraries (one k) | 30 | 14.7% | 1.48 | 14.2% | 1.53 | 20 | 14.8% |
| csi1000 | 1d | Alpha158 | 200 | 9.9% | 1.27 | 13.9% | 1.52 | 1 | 17.1% |
| csi1000 | 1d | Alpha158 + v5 GP (1000 cand.) | 50 | 14.9% | 1.65 | 14.9% | 1.65 | 50 | 14.9% |
| csi1000 | 1d | Alpha158 + v5 LLM | 30 | 15.8% | 1.55 | 15.3% | 1.59 | 20 | 17.1% |
| csi1000 | 1d | v5 GP (1000 cand.) | 200 | 12.4% | 1.61 | 14.9% | 1.63 | 30 | 15.9% |
| csi1000 | 1d | v5 LLM | 30 | 12.2% | 1.21 | 12.3% | 1.25 | 10 | 13.2% |
| csi1000 | 5d | all libraries (one k) | 200 | 10.6% | 1.29 | 12.4% | 1.23 | 30 | 12.7% |
| csi1000 | 5d | Alpha158 | 200 | 10.4% | 1.31 | 12.1% | 1.23 | 20 | 12.7% |
| csi1000 | 5d | Alpha158 + v5 GP (1000 cand.) | 200 | 11.1% | 1.42 | 13.4% | 1.37 | 30 | 13.8% |
| csi1000 | 5d | Alpha158 + v5 LLM | 200 | 10.9% | 1.30 | 12.6% | 1.24 | 50 | 12.6% |
| csi1000 | 5d | v5 GP (1000 cand.) | 20 | 13.9% | 1.24 | 12.0% | 1.24 | 10 | 15.0% |
| csi1000 | 5d | v5 LLM | 200 | 10.6% | 1.17 | 11.8% | 1.08 | 5 | 15.4% |
