---
name: add-benchmark-task
description: Step-by-step workflow to add a new polyglot benchmark task and target repository to AgentBench.
---

# Add a New Benchmark Task

Follow this workflow when adding a new benchmark task to `benchmarks/`.

## 1. Create the Target Repository
1. Add a self-contained project under `benchmarks/repos/<task-slug>/` (e.g., Python with `pytest` or Node.js/TypeScript with `node --test`).
2. Include a realistic bug, missing feature, or failing test case that an autonomous coding agent must diagnose and fix.
3. Verify the baseline test suite fails in the expected way before any agent patch.

## 2. Create the Task Definition
1. Add the task YAML/definition under `benchmarks/tasks/` following the schema in `backend/app/benchmarks/schema.py`.
2. Specify:
   - `id`, `name`, `description`, and `language`
   - `repo_path` pointing to `benchmarks/repos/<task-slug>`
   - `test_command` (e.g., `pytest` or `node --test`)
   - `prompt` and `constraints`

## 3. Verify End-to-End
1. Run `pytest backend/tests` to ensure task loading and schema validation pass.
2. Run a quick smoke test with `python agentbench.py` (or `MockProvider`) to confirm the task loads, executes in the sandbox, and scores cleanly.
