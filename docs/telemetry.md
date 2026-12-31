# Agent telemetry

Each experiment gets one directory under `runs/`. Each agent writes its own
`output.txt`, `stderr.txt`, `events.jsonl` (raw OpenCode events), and
`metrics.json` into a subdirectory.

## Metrics fields

- `started_at` / `finished_at`: local timestamps with timezone offsets.
- `duration_seconds`: elapsed wall-clock time measured with
  `time.perf_counter()`.
- `timeout_seconds`: configured execution limit.
- `status`: `completed`, `failed`, `timed_out`, or `interrupted`.
- `exit_code`: process exit code, or null if the process timed out before
  returning normally.
- `model_seconds` / `tool_seconds`: time spent in the model versus in tools.
  The first step of each agent also includes OpenCode startup.
- `effective_tokens_per_second`: generated tokens (including reasoning) divided
  by model time. Model time includes reading the prompt, so this is lower than
  the raw generation speed the inference server reports.
- `tokens`: input, output, reasoning, and cache totals reported by OpenCode.
- `steps`: the same numbers for each model call.
- `opencode_session_id`: session that produced the output.

## Timeout behavior

If an agent exceeds its timeout, the runner stops OpenCode and its child
processes, saves whatever output arrived, writes metrics, and then stops the
experiment. The verifier is not launched if the researcher fails.

## Token accounting

Token counts come from the `step_finish` events of `opencode run --format json`.
They are only as accurate as the usage numbers the model provider returns.
