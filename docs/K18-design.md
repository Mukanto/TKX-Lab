# K18 · What is the cost of withholding advice?

23 December 2026. Exploratory analysis after seeing K16–K17. The original rules and outcomes stand. This follow-up uses the same three panels. It cannot independently confirm the new approach.

## Two decisions

Evaluate two different failures. For **rank**, a selected channel falls outside the weekly top k. For **benefit**, timely access fails to improve the channel’s own forecast (R ≤ 0). A wrong suggestion costs 1 and a correct suggestion costs 0. Withholding a suggestion costs c between 0 and 1, with 0.25 as a worked example. Weight every eligible source-week equally and include the cost of every withheld slot. Do not infer a business valuation from these choices.

Compare four fixed policies on identical eligible decisions. Keep all, keep only recurring, keep only K17 passes, or withhold all. Report the whole cost range over which each policy minimizes aggregate loss. This view is hindsight only. In particular, withholding beats keeping a set of suggestions when c is below the fraction of mistakes among those suggestions.

## Historical policy replay

Before each test, choose the lowest-loss policy using only the **three immediately preceding** 90-day tests. Require each to include at least six usable weeks with eligible selections. Use all their eligible slots. On exact ties prefer fewer issued suggestions, then the stricter rule. If support is missing, return no decision and disclose how often. The first 84 days of a previous test end six days before the next one starts. This leaves a day for the simulated delay before the new selection cutoff. Do not use the current test for selection, do not replace rejected channels and do not order external action.

Compare the chosen policy with always issuing and always withholding on exactly the paired test periods. Display counts, coverage and mean losses, including cases where the adaptive policy loses. An absence of testable periods is an unknown result. Adjusting c after looking at results is scenario analysis. No post-hoc threshold search or claim of superiority.
