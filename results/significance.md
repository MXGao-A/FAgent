# Paired significance tests (test period, mean of 5 LightGBM seeds)

Newey-West t-statistics (10 lags) of the mean daily difference; Holm-adjusted p-values over all rows.

| universe | horizon | comparison | metric | difference | t | p | p (Holm) |
|---|---|---|---|---:|---:|---:|---:|
| csi300 | 1d | Alpha158 + LLM − Alpha158 | excess / yr | +0.5% | 0.24 | 0.809 | 1.000 |
| csi300 | 1d | Alpha158 + LLM − Alpha158 | Rank IC | +0.0076 | 3.50 | 0.000 | 0.013 |
| csi300 | 1d | Alpha158 + LLM − Alpha158 + GP | excess / yr | +0.8% | 0.40 | 0.689 | 1.000 |
| csi300 | 1d | Alpha158 + LLM − Alpha158 + GP | Rank IC | +0.0075 | 3.47 | 0.001 | 0.013 |
| csi300 | 1d | Alpha158 + GP − Alpha158 | excess / yr | -0.3% | -0.37 | 0.708 | 1.000 |
| csi300 | 1d | Alpha158 + GP − Alpha158 | Rank IC | +0.0001 | 0.24 | 0.812 | 1.000 |
| csi300 | 5d | Alpha158 + LLM − Alpha158 | excess / yr | +1.1% | 0.62 | 0.536 | 1.000 |
| csi300 | 5d | Alpha158 + LLM − Alpha158 | Rank IC | +0.0208 | 3.21 | 0.001 | 0.033 |
| csi300 | 5d | Alpha158 + LLM − Alpha158 + GP | excess / yr | +1.2% | 0.44 | 0.662 | 1.000 |
| csi300 | 5d | Alpha158 + LLM − Alpha158 + GP | Rank IC | +0.0194 | 2.86 | 0.004 | 0.098 |
| csi300 | 5d | Alpha158 + GP − Alpha158 | excess / yr | -0.1% | -0.04 | 0.964 | 1.000 |
| csi300 | 5d | Alpha158 + GP − Alpha158 | Rank IC | +0.0014 | 0.61 | 0.544 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (mined on 1d) − Alpha158 | excess / yr | +2.5% | 1.10 | 0.271 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (mined on 1d) − Alpha158 | Rank IC | +0.0102 | 2.24 | 0.025 | 0.507 |
| csi300 | 5d | Alpha158 + LLM (mined on 1d) − Alpha158 + LLM | excess / yr | +1.4% | 0.70 | 0.481 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (mined on 1d) − Alpha158 + LLM | Rank IC | -0.0105 | -2.53 | 0.011 | 0.236 |
| csi1000 | 1d | Alpha158 + LLM − Alpha158 | excess / yr | +0.7% | 0.35 | 0.724 | 1.000 |
| csi1000 | 1d | Alpha158 + LLM − Alpha158 | Rank IC | +0.0034 | 3.17 | 0.002 | 0.036 |
| csi1000 | 1d | Alpha158 + LLM − Alpha158 + GP | excess / yr | -0.0% | -0.00 | 0.999 | 1.000 |
| csi1000 | 1d | Alpha158 + LLM − Alpha158 + GP | Rank IC | +0.0016 | 1.43 | 0.153 | 1.000 |
| csi1000 | 1d | Alpha158 + GP − Alpha158 | excess / yr | +0.7% | 0.30 | 0.764 | 1.000 |
| csi1000 | 1d | Alpha158 + GP − Alpha158 | Rank IC | +0.0017 | 1.53 | 0.126 | 1.000 |
| csi1000 | 5d | Alpha158 + LLM − Alpha158 | excess / yr | +2.8% | 1.48 | 0.139 | 1.000 |
| csi1000 | 5d | Alpha158 + LLM − Alpha158 | Rank IC | +0.0070 | 2.81 | 0.005 | 0.110 |
| csi1000 | 5d | Alpha158 + LLM − Alpha158 + GP | excess / yr | +4.0% | 2.17 | 0.030 | 0.574 |
| csi1000 | 5d | Alpha158 + LLM − Alpha158 + GP | Rank IC | +0.0073 | 3.59 | 0.000 | 0.009 |
| csi1000 | 5d | Alpha158 + GP − Alpha158 | excess / yr | -1.1% | -0.72 | 0.473 | 1.000 |
| csi1000 | 5d | Alpha158 + GP − Alpha158 | Rank IC | -0.0003 | -0.17 | 0.863 | 1.000 |
