# Paired significance tests (test period, mean of 5 LightGBM seeds)

Newey-West t-statistics (10 lags) of the mean daily difference; Holm-adjusted p-values over all rows.

| universe | horizon | comparison | metric | difference | t | p | p (Holm) |
|---|---|---|---|---:|---:|---:|---:|
| csi300 | 1d | Alpha158 + LLM (marginal) − Alpha158 | excess / yr | +2.8% | 1.31 | 0.190 | 1.000 |
| csi300 | 1d | Alpha158 + LLM (marginal) − Alpha158 | Rank IC | +0.0077 | 3.44 | 0.001 | 0.016 |
| csi300 | 1d | Alpha158 + LLM (marginal) − Alpha158 + Random (marginal) | excess / yr | +1.8% | 0.83 | 0.405 | 1.000 |
| csi300 | 1d | Alpha158 + LLM (marginal) − Alpha158 + Random (marginal) | Rank IC | +0.0071 | 3.18 | 0.001 | 0.036 |
| csi300 | 1d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | excess / yr | +2.5% | 1.23 | 0.218 | 1.000 |
| csi300 | 1d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | Rank IC | +0.0067 | 3.20 | 0.001 | 0.034 |
| csi300 | 1d | Alpha158 + LLM (marginal, strict) − Alpha158 | excess / yr | +3.0% | 2.10 | 0.036 | 0.535 |
| csi300 | 1d | Alpha158 + LLM (marginal, strict) − Alpha158 | Rank IC | +0.0051 | 4.32 | 0.000 | 0.000 |
| csi300 | 5d | Alpha158 + LLM (marginal) − Alpha158 | excess / yr | +2.5% | 1.24 | 0.215 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (marginal) − Alpha158 | Rank IC | +0.0164 | 2.95 | 0.003 | 0.069 |
| csi300 | 5d | Alpha158 + LLM (marginal) − Alpha158 + Random (marginal) | excess / yr | +1.8% | 0.89 | 0.372 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (marginal) − Alpha158 + Random (marginal) | Rank IC | +0.0147 | 2.61 | 0.009 | 0.180 |
| csi300 | 5d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | excess / yr | +3.6% | 1.53 | 0.127 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | Rank IC | +0.0206 | 3.28 | 0.001 | 0.027 |
| csi300 | 5d | Alpha158 + LLM (marginal, strict) − Alpha158 | excess / yr | -0.0% | -0.03 | 0.976 | 1.000 |
| csi300 | 5d | Alpha158 + LLM (marginal, strict) − Alpha158 | Rank IC | +0.0104 | 4.32 | 0.000 | 0.000 |
| csi1000 | 1d | Alpha158 + LLM (marginal) − Alpha158 | excess / yr | +1.2% | 0.86 | 0.391 | 1.000 |
| csi1000 | 1d | Alpha158 + LLM (marginal) − Alpha158 | Rank IC | +0.0030 | 3.01 | 0.003 | 0.060 |
| csi1000 | 1d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | excess / yr | +2.0% | 1.28 | 0.201 | 1.000 |
| csi1000 | 1d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | Rank IC | +0.0006 | 0.51 | 0.611 | 1.000 |
| csi1000 | 1d | Alpha158 + LLM (marginal, strict) − Alpha158 | excess / yr | +3.2% | 2.67 | 0.008 | 0.161 |
| csi1000 | 1d | Alpha158 + LLM (marginal, strict) − Alpha158 | Rank IC | +0.0032 | 4.76 | 0.000 | 0.000 |
| csi1000 | 1d | Alpha158 + LLM (marginal, strict) − Alpha158 + GP (marginal, strict) | excess / yr | +3.3% | 2.40 | 0.016 | 0.277 |
| csi1000 | 1d | Alpha158 + LLM (marginal, strict) − Alpha158 + GP (marginal, strict) | Rank IC | +0.0015 | 1.87 | 0.061 | 0.798 |
| csi1000 | 5d | Alpha158 + LLM (marginal) − Alpha158 | excess / yr | +1.5% | 0.74 | 0.457 | 1.000 |
| csi1000 | 5d | Alpha158 + LLM (marginal) − Alpha158 | Rank IC | +0.0064 | 2.31 | 0.021 | 0.338 |
| csi1000 | 5d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | excess / yr | +0.3% | 0.16 | 0.873 | 1.000 |
| csi1000 | 5d | Alpha158 + LLM (marginal) − Alpha158 + GP (marginal) | Rank IC | +0.0047 | 2.44 | 0.015 | 0.266 |
| csi1000 | 5d | Alpha158 + LLM (marginal, strict) − Alpha158 | excess / yr | +4.2% | 2.56 | 0.010 | 0.198 |
| csi1000 | 5d | Alpha158 + LLM (marginal, strict) − Alpha158 | Rank IC | +0.0078 | 3.81 | 0.000 | 0.004 |
| csi1000 | 5d | Alpha158 + LLM (marginal, strict) − Alpha158 + GP (marginal, strict) | excess / yr | +3.5% | 2.01 | 0.044 | 0.616 |
| csi1000 | 5d | Alpha158 + LLM (marginal, strict) − Alpha158 + GP (marginal, strict) | Rank IC | +0.0057 | 3.48 | 0.000 | 0.014 |
