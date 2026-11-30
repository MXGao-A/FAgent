"""Study 3: six mining years, a looser acceptance rule with a cluster-level redundancy check, and a model-based stop.

What studies 1 and 2 taught (on the test period, so this design is not an out-of-sample test of itself): looser
acceptance (many factors) gave LightGBM more to work with than strict linear or model-residual gates, and an
acceptance count does not tell when the model stops improving. Study 3:

    1. split     mining 2016-2021 (the workspace's data end on 2021-12-31); test 2022-2025, evaluated once
    2. errors    LightGBM on Alpha158 + accepted factors, cross-fitted by year over the six years; the unexplained
                 return feeds the diagnostics (fagent.study2.diagnostics) and orders candidates
    3. accept    single-factor Rank IC with one sign in each of the six years, mean |IC| >= MIN_IC (it predicts);
                 |corr| < MAX_CLUSTER_CORR with the representative of every cluster of Alpha158 + accepted factors
                 (it is not a copy of a group of existing features; fagent.study3.clusters); at most FAMILY_CAP
                 accepted factors per family. Passing candidates join strongest residual IC first.
    4. tune      the study-2 genetic tuner, maximising residual IC while every acceptance condition still holds
    5. stop      the mean cross-fitted model Rank IC over the six years has not set a new best for STOP_AFTER rounds
                 (or STOP_AFTER rounds without an acceptance, or MAX_ROUNDS); the final library is the best round's
    6. final     LightGBM on 2016-2021 with the number of rounds found by early stopping on 2021 (trained on
                 2016-2020); the same procedure for Alpha158 alone; five seeds; the test period once

All thresholds are fixed here before the search starts.
"""
