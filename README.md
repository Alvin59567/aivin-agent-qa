# AIVIN Agent QA

Catch an extra tool call, a skipped test or a retry that quietly multiplies costs. Replay existing evidence without running the agent. MIT licensed. No package install, telemetry, account, API key, model call or network required for local checks.

[Try a double send](https://aivin-agent-check.curvedhydrangea8.chatgpt.site/#tools) · [Six MCP tools and examples](https://aivin-agent-check.curvedhydrangea8.chatgpt.site/mcp-tools) · [50 Python recipes](https://aivin-agent-check.curvedhydrangea8.chatgpt.site/notes/) · [Optional hosted runs](https://aivin-agent-check.curvedhydrangea8.chatgpt.site/cloud)

## Quick start

```sh
git clone https://github.com/Alvin59567/aivin-agent-qa.git
cd aivin-agent-qa
node server.mjs --demo
```

## Six MCP tools in one process

With Node.js 22 or newer, clone this repository or extract the source ZIP, then run these commands from the root.

```sh
node server.mjs --demo
node --test test.mjs
```

The first command deliberately shows six REVIEW findings. The second runs passing, failing and malformed cases. Set an absolute path to server.mjs in your MCP client, then restart it. Use forward slashes on Windows, for example C:/qa/server.mjs. The stdio entry point accepts newline-delimited JSON-RPC. It supports server/discover and the legacy initialize handshake. No shell commands or local files are exposed as tools.

```json
{"mcpServers":{"aivin-qa":{"command":"node","args":["/absolute/path/to/server.mjs"]}}}
```

Try: “Call check_retry_budget with attempts [3,3] and limit 3. Explain the result.” Each layer includes its initial attempt. Three outer attempts times three SDK attempts can mean nine calls. Share a single retry budget or set one layer to 1. Review the maximum independently of observed calls.

| Tool | Example arguments | What is checked |
| --- | --- | --- |
| check_tool_order | `{"expected":["read","send"],"actual":["read","send","send"]}` | Exact ordering by tool name. No side effect is performed or proven. |
| check_test_evidence | `{"required":["cart"],"records":[{"id":"cart","status":"skipped"}]}` | Exactly one passed record per required ID. Normalize XML first or use the Python kit. |
| check_token_budget | `{"input":1000,"cached":200,"output":100,"inputRate":2,"cachedRate":1,"outputRate":6,"budget":0.002}` | USD per million, input includes cache. Supply your own rates. |
| check_retry_budget | `{"attempts":[3,3],"limit":3}` | Worst-case nested attempts, not actual billing. |
| check_mcp_fields | `{"fields":{"ref":"string"},"args":{"ref":null}}` | Required top-level keys and types only, no extra keys. |
| check_citations | `{"retrieved":["a"],"cited":["b"]}` | ID membership only. Check that each source supports the claim separately. |

Use tools/list for exact schemas. Keep messages below 128 KiB. Positions start at 1 in the input sequence, required IDs, citations, or field order (declared fields then extras). At most 30 findings are returned. Fail CI on REVIEW, malformed output or tool errors. A model can still send your data to its own provider. Use synthetic or redacted evidence.

## Full offline Python kits

The three standalone .py files here are the CLI source. For complete folders, extract [aivin-agent-qa.zip](./aivin-agent-qa.zip) and enter the aivin-agent-qa directory before running the commands below. Verify the archive against [SHA256SUMS.txt](./SHA256SUMS.txt). Requires Python 3.10+ and the standard library. Each folder includes GUIDE.md, SKILL.md, CI snippets, fixtures and example reports.

```sh
python tool-call-gate/selftest.py
python acceptance-evidence/selftest.py
python run-cost-audit/selftest.py
python tool-call-gate/scripts/check.py tool-call-gate/examples/policy.json tool-call-gate/examples/bad.jsonl --out review-01
```

The last command deliberately returns 1 and writes HTML, JUnit and JSON to a fresh directory. Use a new directory on each run. Exit 0 = configured checks passed, 1 = review, 2 = invalid input or output error. Inspect the underlying test quality and trace provenance. Use trusted files only.

## Hosting

The complete local checks remain free. Optional AIVIN Cloud runs the six JSON checks via HTTP and keeps private summary history. It never runs arbitrary code. Visit the hosted page for limits, trial and manual enrollment. The Python tools run locally. This project includes no paid model or hosting credits.

© 2026 AIVIN MEDIA. MIT, see LICENSE. Built with AI assistance. Reproduce issues using synthetic evidence before reporting them.
