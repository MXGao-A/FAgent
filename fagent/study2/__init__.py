"""Study 2: a factor search that asks where the final model is wrong.

The question of the project is which information a LightGBM model on Alpha158 is missing. Study 1 measured a
candidate's increment with a linear model (residual IC against Alpha158's principal components), while the
predictions come from LightGBM; the two disagree, and the linear rule rejected factors the tree model can use.
Study 2 measures the increment with the model itself, in seven steps:

    1. split     mining 2016-2019 | validation 2020-2021 | test 2022-2025 (fagent.study2.setup); the mining
                 workspace is built from data that ends on 2019-12-31, so nothing later can be read while searching
    2. errors    LightGBM on Alpha158 + the accepted factors, cross-fitted by year inside 2016-2019, gives an
                 out-of-sample prediction for every day; the part of the ranked return it does not explain is the
                 "unexplained return" (fagent.study2.residual)
    3. clues     where the unexplained return is large: by liquidity, volatility, recent return and market state
                 (fagent.study2.diagnostics); the LLM reads them and proposes mechanisms with formulas
                 (fagent.study2.prompt)
    4. accept    a candidate joins when its correlation with the unexplained return has one sign in each of the four
                 mining years and averages at least MIN_RESIDUAL_IC; strongest first, each acceptance removed from
                 the unexplained return before the next is tested; then the model is refitted (fagent.study2.search)
    5. tune      a short genetic search over each accepted factor's windows, fields and smoothing operators, scored
                 by the same criterion; the best variant replaces the factor (fagent.study2.refine)
    6. stop      when the model's mean out-of-sample Rank IC over the mining years has not risen above its best for
                 STOP_AFTER rounds, or after STOP_AFTER rounds without an acceptance (at most MAX_ROUNDS rounds); the
                 final library is the one of the best round (the plateau rule was added after round 18 of CSI 300
                 1-day, when acceptances continued but the model stopped improving; it uses mining data only)
    7. check     train on 2016-2019, early-stop on 2020-2021, compare with Alpha158 on validation; then evaluate the
                 test period once (fagent.study2.final)
"""
