# Reduce Git listing tokens in Claude Code and Codex CLI

A long list of files can repeat the same directory hundreds of times. AIVIN Git Saver v0.1.0 groups those prefixes locally. It keeps filenames, order and Git status codes. Short or unsupported listings pass through unchanged.

[Download the MIT source, installer and tests](https://aivin-agent-check.curvedhydrangea8.chatgpt.site/git-saver)

## Try it on a repository you trust

With Node.js 18+, Git and both CLIs on PATH, extract the ZIP and run `node install.cjs install both` from the installer directory. Replace `both` with `claude` or `codex` for a single client. Restart at the repository root. Tested on Linux x64.

- Claude Code automatically compacts supported Bash results such as `git ls-files` and `git status --short` through a PostToolUse hook.
- In Codex, ask “Use aivin_git paths with view files to list tracked files.” The local MCP tool handles compaction when selected. Ordinary shell output stays unchanged.
- To uninstall both integrations, run `node install.cjs remove both`.

## What changed in the next request?

We used the actual CLI clients with scripted local model responses. For 205 project paths the tool text fell from 1,874 to 1,025 estimated tokens (45.3%). A 120-file synthetic staged status listing fell from 2,160 to 517 (76.1%). We decoded the compact output and checked every row against the original.

Counts use o200k_base as a common estimate. They exclude tool definitions and other conversation overhead. Total spend, answer quality and speed were not measured.
