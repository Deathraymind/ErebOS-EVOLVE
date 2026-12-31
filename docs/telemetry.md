# Agent telemetry

Each experiment gets one directory under `runs/`. Each agent writes its own
`output.txt`, `stderr.txt`, and `metrics.json` into a subdirectory.

## Metrics fields

- `started_at` / `finished_at`: local timestamps with timezone offsets.
- `duration_seconds`: elapsed wall-clock time measured with
  `time.perf_counter()`.
- `timeout_seconds`: configured execution limit.
- `status`: `completed`, `failed`, or `timed_out`.
- `exit_code`: process exit code, or null if the process timed out before
  returning normally.
- `stdout_bytes` / `stderr_bytes`: amount of output captured and saved.
- `tokens`: reserved fields for input, output, reasoning, and cache usage.
- `opencode_session_id`: reserved until the runner captures the session ID
  from OpenCode's structured event output.

## Timeout behavior

If an agent exceeds its timeout, Python saves the partial stdout and stderr
available from `subprocess.TimeoutExpired`, writes its metrics, and then
stops the experiment. The verifier is not launched if the researcher fails.

## Token accounting

Token fields are currently null intentionally. The runner does not yet parse
OpenCode's structured JSON events or session data, so filling these values
would be guessing. Add token collection only after validating the exact event
schema emitted by the installed OpenCode version.
