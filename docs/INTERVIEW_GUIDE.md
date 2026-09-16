# Interview guide — 60 questions

This project uses synthetic/simulated payment transaction data for educational and portfolio purposes. Gateway, bank and payment performance metrics do not represent actual company performance.

## Business Analytics

1. **What problem does PayGuard solve?** It converts payment failure exposure into prioritized, cost-aware recovery opportunities.

2. **Why separate GMV from revenue?** GMV is payment value; revenue reflects the business margin and recoverability assumptions.

3. **Who uses the dashboard?** Operations diagnoses failures, finance reconciles exposure and analysts evaluate intervention scenarios.

4. **What is a useful north-star metric?** Incremental net revenue versus a no-action holdout, constrained by customer experience and risk.

5. **Can the results support claims about real banks?** No. Every provider metric is generated from synthetic labels.

## SQL

6. **Why use a CTE?** It separates aggregation from window calculations, for example monthly rates then LAG changes.

7. **How do RANK and DENSE_RANK differ?** RANK leaves gaps after ties; DENSE_RANK does not.

8. **Why use LEFT JOIN for integrity checks?** Unmatched dimension keys remain visible so orphan records can be counted.

9. **How is a rolling metric calculated?** Aggregate to date first, then apply a seven-row window; missing calendar dates require a date spine in sparse datasets.

10. **Why use NUMERIC for amounts?** Decimal precision avoids binary-floating representation errors; SQLite additionally requires an integer-paise source of truth.

## Python

11. **Why modularize the pipeline?** Each stage has a clear input/output contract and can be tested independently.

12. **How is reproducibility controlled?** A seeded NumPy generator, fixed model seeds, dependency pins and deterministic transformations.

13. **Why use vectorized operations?** They reduce Python overhead; stateful prior-only customer histories still need ordered updates.

14. **Why use Decimal?** It provides explicit rounding rules when money is multiplied by probabilities or margin.

15. **How are errors handled?** The pipeline logs exceptions with tracebacks, aborts and preserves auditable stage outputs.

## Statistics

16. **Why not use a uniform amount distribution?** A log-normal mixture captures many small purchases and a material high-value tail.

17. **What does a Wilson interval show?** Sampling uncertainty around a Bernoulli success-rate estimate.

18. **Does a high failure rate imply gateway causation?** No. Method, bank, customer mix and other confounders can change observed rates.

19. **Why impose a volume threshold?** Small samples create unstable rates and misleading rankings.

20. **What does PSI measure?** The difference between reference and current binned feature distributions, not predictive accuracy.

## Machine Learning

21. **Why compare three classifiers?** Logistic Regression provides a baseline; tree models can capture nonlinear interactions.

22. **Why use a temporal split?** It approximates future deployment and prevents future observations from guiding feature fitting.

23. **Why not optimize accuracy alone?** With imbalanced labels, majority predictions can have high accuracy while missing failures.

24. **How was the decision threshold selected?** By validation F1 over a fixed grid, before evaluating test results.

25. **What does calibration mean?** Among transactions assigned a probability, the observed failure frequency should be similar.

## Feature Engineering

26. **Which features were excluded?** Failure reason/status, realized latency, recovery outcomes, recommendations and target-derived economics.

27. **How are customer histories safe?** Counts and lifetime value are captured before updating with the current outcome.

28. **Why use one-hot encoding?** Categorical labels have no natural numerical order; unknown categories are safely ignored.

29. **Can fraud risk be used?** Only if its score is actually available before payment authorization.

30. **Why distinguish SHAP and local sensitivity?** SHAP gives additive contributions under its attribution framework; one-feature replacement sensitivity does not.

## Revenue Analytics

31. **How is failed GMV calculated?** Sum the exact paise amount for observed failed authorizations.

32. **What is organic recovery?** The assumed probability of recovery without the recommended intervention.

33. **How is incremental revenue estimated?** Subtract baseline recovered GMV from action recovered GMV, multiply by margin, then subtract cost.

34. **What is the zero-cost ROI convention?** ROI is undefined and represented as null, avoiding misleading infinity.

35. **Can recoverable GMV equal realized revenue?** No. It is an expected payment value under assumptions, not a booked financial outcome.

## Payment Systems

36. **Why does UPI have a large share?** The synthetic distribution is designed to resemble an India-focused digital commerce portfolio without claiming market statistics.

37. **Why avoid retrying an unknown outcome?** A delayed confirmation can cause duplicate payments without idempotency and reconciliation.

38. **Why must expired cards require customer action?** A merchant cannot silently replace payment credentials.

39. **Why block automatic fraud-decline retries?** Repeating the payment would ignore a risk decision; manual review or no action is appropriate.

40. **What is the dataset grain?** One observed authorization; historical retry counters are simulated and do not form complete order-level attempt chains.

## Optimization

41. **What objective is optimized?** Highest eligible positive incremental margin-adjusted value after intervention cost.

42. **Why include NO_ACTION?** It prevents choosing interventions whose expected incremental value is negative.

43. **How is double-counting prevented?** Scenario candidates are deduplicated to one selected action per transaction.

44. **Are action probabilities causal estimates?** No. They are transparent parametric simulation assumptions that require experimental validation.

45. **How would a budget constraint change the problem?** It becomes a constrained allocation problem, such as integer programming or a budgeted ranking heuristic.

## Power BI

46. **Why use a star schema?** Separate reusable dimensions simplify relationships and filter propagation.

47. **Why use measures instead of precomputed rates?** Measures calculate ratios from the current filtered numerator and denominator.

48. **How should financial columns be typed?** Fixed decimal/currency with INR formatting; import paise as whole numbers when preserving exact aggregates.

49. **What relationship direction is preferred?** Single-direction dimension-to-fact filters reduce ambiguity.

50. **How do you prevent duplicate transaction totals?** Keep one fact row per transaction ID and avoid joining multiple attempts into the same fact grain.

## System Design

51. **Why support SQLite?** It enables a local portfolio run without a database server.

52. **What does PostgreSQL add?** Stronger decimal behavior, concurrency, indexing and a production-style relational backend.

53. **Is the application a payment processor?** No. It is an analytics and optimization simulator without payment execution capabilities.

54. **How would this scale?** Partition event storage, separate batch scoring from serving, use incremental loads and aggregate dashboard tables.

55. **How are secrets managed?** Environment variables or an uncommitted .env file; credentials are not embedded in code.

## Data Engineering

56. **Why preserve raw data?** It supports replay, lineage, corruption inspection and audit of cleaning decisions.

57. **What is quarantined?** Impossible amounts and out-of-window or invalid timestamps rather than fabricated replacements.

58. **How are duplicates handled?** Stable transaction IDs are deduplicated deterministically before downstream processing.

59. **How is SQLite published safely?** Build a temporary snapshot, validate integrity, then atomically replace the generated database.

60. **What is tested?** Generation, histories, cleaning, money reconciliation, feature exclusions, probability bounds, action constraints, scenarios, database integrity and UI interactions.
