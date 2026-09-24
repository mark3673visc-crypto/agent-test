# agent-test

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-262626)
![No dependencies](https://img.shields.io/badge/dependencies-none-262626)
![License: MIT](https://img.shields.io/badge/license-MIT-262626)

Gate an AI agent's tool calls, record every attempt, and grade runs as **pass**, **fail** or **unverified**.

Most agent tests check the final answer. This checks what the agent *tried to do*, including the calls that never ran.

## Why

An agent sends `DELETE FROM orders` through a read-only tool. The database refuses, the agent carries on, and the final answer reads fine. If your trace only logs calls that succeeded, that run looks clean, and the test passes.

agent-test treats that run as a failure:

- **Every attempt is recorded**, including calls blocked by the policy, declined by a human, or refused by the server behind the tool.
- **Each block says who stopped it**: the `policy`, a `human`, the `tool`, or the `agent` itself. "The agent declined" and "the database refused" mean very different things about the model.
- **A missing signal is not a pass.** If a trace format can't record blocked calls, the check reports `unverified` instead of quietly passing.
- **Reliability over luck.** Each task runs k times, and `pass^k` is only "yes" when every run passed.

