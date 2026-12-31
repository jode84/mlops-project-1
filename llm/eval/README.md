# Golden set

`golden_set.json` is the initial, reviewable set of agent scenarios. It defines expected behavior, including one Part 1 tool-call case and one prompt-injection rejection. It is not yet a quality-scoring evaluation gate: the next stage must run the cases against the selected Ollama model, verify tool-call outcomes, and establish a baseline before CI can block regressions. No model-quality measurements are claimed by this file.
