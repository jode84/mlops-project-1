# Golden set

`golden_set.json` is the initial, reviewable set of agent scenarios. It defines expected behavior, including one Part 1 tool-call case and one prompt-injection rejection.

The GitHub Actions workflow currently validates the golden-set structure and runs deterministic unit tests for guardrails and agent orchestration. It does **not** yet run the live LLM quality gate or prove model-quality non-regression. That requires selecting at least two LLM candidates as part of Part 2, running them in a controlled environment, recording a baseline, and scoring the cases against explicit expected outcomes. No model-quality measurements are claimed by this file.
