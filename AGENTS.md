# AGENTS.md: rules for coding agents working on kirimasim-ams

[日本語](AGENTS.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

This file only points to the rules and says how they apply to a tool other than Claude Code. It does not restate them, so that it cannot drift away from them.

## Where the rules are

Read [CLAUDE.md](CLAUDE.md) before changing anything. Its title names Claude Code, but its rules bind every coding agent: build and test commands, tests and expected values, documents, commits, and what must not go in the public repository. It is the source of truth: where this file differs from it, it holds.

For the present state of the project, read [README.md](README.md) and the [extension plan](docs/notes/extension-plan.md), not a dated note.

## Marking commits

- Add the trailer `Assisted-by: <tool>:<model and version>`, with the name of the tool that did the work: for example `Assisted-by: Codex:GPT-6`. Where CLAUDE.md writes `Claude Code` in this trailer, write your own tool's name.
- Do not add `Co-Authored-By` or `Signed-off-by`.

## What to ask a person first

Show the proposal and its diff, and wait, before changing an existing expected value, published text, CI policy, dependencies, or the tools to install.

Push only when a person says so, after both CTest suites, `python3 tools/check_docs.py` and the clang-format check pass, and report their results.

Do not post to another project's issues or pull requests without a person's go.

## AI assistance and verification evidence

Follow the [AI policy](AI_POLICY.md). Record AI assistance with `Assisted-by: <tool>:<model and version>`. Do not credit AI as a co-author. Separate changes to existing test expectations from implementation.

Commercial software licenses may restrict reverse engineering, use of a product to develop competing products, or publication of benchmark results. To avoid license violations, keep development independent and make verification reproducible, we apply the following rules even when a particular license permits these activities.

For commercial simulators and other commercial programs used to investigate behavior, compare results or verify a design or implementation, the following actions are prohibited.

- Running the products or comparing their behavior, performance or results
- Reverse engineering the products or inspecting their internals
- Asking someone else to do any of the above

Do not use or post output or diagnostics from these products. This includes third-party results, anonymized excerpts and summaries. Do not share this material through attachments or external links.

When reporting a problem, cite the relevant clause or specification section and provide your own minimal example.
