# Architecture review — pending

Compare existing event graph and lookup contracts against relational events, indexed time series and graph alternatives. Evaluate JSON, Parquet, DuckDB, Xarray and other candidates against coaching queries, readability, reproducibility and performance.

Proposed logical flow (not selected architecture): source inventory → normalized observations → event and environmental inference → empirical polar and benchmark analysis → coaching evidence → report. Each stage must expose inspectable artifacts, provenance, uncertainty and tests.

Review gates: data inventory; analytical methods; architecture alternatives and diagram; one-race validation; developer build dashboard and tutorial; owner approval before implementation.

Open questions: benchmark cohort sizes, rabbit assignment rule, wind identifiability, storage and execution platform. No tests or implementation yet.
