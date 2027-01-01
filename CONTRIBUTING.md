# Contributing to kirimasim-ams

[日本語](CONTRIBUTING.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

Thank you for your interest. kirimasim-ams is a VPI bridge between SystemVerilog simulators and kirimaspice's transient sessions, in early development. The [README](README.md) gives the status, and the [extension plan](docs/notes/extension-plan.md) what comes next.

## What we accept for now

For now, kirimasim-ams accepts **issues only**, through its four forms. Pull requests are not accepted; collaborators push to `main`. When the project starts accepting more, this file and the README will say so.

- **Bug reports**: the netlist and the SystemVerilog source, as small as you can make them, the command line, the commits of kirimasim-ams, kirimasim and kirimaspice, the host and its version, what you expected and why, and the log of a run with `+ams_stats`.
- **Reports of wrong expected values** in the tests, with the grounds: an analytic solution, an independent run, or kirimaspice's documents.
- **Feature requests**: a plusarg, a boundary element, a host or a diagnostic to support.
- **Plan proposals**: changes to a milestone or a decision of the [extension plan](docs/notes/extension-plan.md).

Report a vulnerability as the [security policy](SECURITY.md) says, not in an issue. A problem of kirimasim or kirimaspice alone goes to their own repositories.

Do not include the output, logs, waveforms or diagnostics of commercial simulators, including anonymized excerpts or summaries ([FAQ](docs/FAQ.md#may-i-include-commercial-simulator-output-in-an-issue)). Do not paste text or figures from standards, papers, manuals or code written by others, or confidential information from your employer. Cite section numbers, describe things in your own words, and write your own small circuits.

## Use of AI tools

AI tools are welcome. A commit that an AI tool helped with says so in an `Assisted-by: <tool>:<model and version>` trailer, as in kirimasim: for example `Assisted-by: Claude Code:Claude Opus 5.5`. Do not use `Co-Authored-By` for AI tools. You remain responsible for every line you submit: review it, test it, and be ready to explain it.

## Building and testing

Build as the [user manual](docs/USER_MANUAL.md#build) says, with the test options of [Run the tests](docs/USER_MANUAL.md#run-the-tests). Before you report a change, run both CTest suites, the document check and the format check, and give their results:

```sh
ctest --test-dir build --no-tests=error --output-on-failure
python3 tools/check_docs.py
git ls-files -z '*.cpp' '*.c' '*.h' | xargs -0 clang-format --dry-run --Werror
```

## Tests and expected values

- Each case gives the same observations in kirimasim and in Icarus Verilog 13.0, is checked against an analytic solution or an independent run, and states the reason for its tolerance.
- Each new case fails when the code it targets is removed. Say in the commit how you checked that.
- Existing transition times and double values do not change. If one must, its own commit gives the reason, separate from changes to `src/`.
- Do not rewrite expected values or tests to make tests pass. When the bridge and an expected value disagree, first show which of them follows the analytic solution.
- A new case adds a row to the README's case table and updates the case counts of the README, the progress figures and the extension plan.

## Code

- Each file of the project's own code carries the SPDX line `Apache-2.0 WITH LLVM-exception`, and a new file starts with the copyright line `Copyright (c) 2026 The kirimasim-ams Authors` before it. `CMakeLists.txt` and most test circuits and testbenches carry the SPDX line alone.
- Format the lines you change with the repository's `.clang-format` (`git clang-format`); the sources were formatted with it by clang-format 23, and CI's `format` job checks them with clang-format 23.1.5, which `tools/clang-format-requirements.txt` pins and says how to install. `git config blame.ignoreRevsFile .git-blame-ignore-revs` makes `git blame` skip that commit, as GitHub's blame view does. `.editorconfig` gives the indentation and line endings.
- The build warns with `-Wall -Wextra -Wpedantic`, and CI makes the warnings errors (`-DKIRIMASIM_AMS_WERROR=ON`).
- No code under the GPL or LGPL is taken in. Icarus Verilog is built and run only as a host.
- Follow [CLAUDE.md](CLAUDE.md), which binds people as well as agents.

## Documents

- The English documents are canonical. Each has a Japanese translation, `<name>.ja.md`, with the same structure and the same number of lines.
- `python3 tools/check_docs.py` checks the line counts, the links and the anchors, and CI runs it.
- Measurements state the environment and the versions, and say what was not run.

## Commits

- One commit per purpose, in English, with an imperative first line of at most 72 characters and the reason in the body.
- The author email is your GitHub noreply address.
- Do not add `Signed-off-by`: the project does not use the DCO.

## AI assistance and verification evidence

Follow the [AI policy](AI_POLICY.md). Record AI assistance with `Assisted-by: <tool>:<model and version>`. Do not credit AI as a co-author. Separate changes to existing test expectations from implementation.

### Use of commercial simulators and other commercial EDA tools

Commercial software licenses may restrict reverse engineering, use of a product to develop competing products, and publication of comparisons and evaluation results.

To avoid license violations, keep development independent and make verification reproducible, this project prohibits the following activities regardless of the license terms of any individual product.

- Running commercial simulators or other commercial electronic design automation (EDA) tools for the purpose of development, investigation, comparison, or verification within this project
- Comparing behavior, performance or results with those of these products
- Reverse engineering these products or investigating how they work internally
- Asking a third party to perform any of the above activities
- Using or posting output or diagnostics from these products

This prohibition also covers third-party results, anonymized excerpts and summaries. Sharing this material through file attachments or external links is also prohibited.

Base implementation and verification on published standards and specifications, minimal examples you create to reproduce the behavior, analytical solutions, independent reference models and [open-source tools approved by the project](docs/OPEN_SOURCE_TOOLS.md).

When reporting a problem, cite the relevant clause or specification section and provide your own minimal example.
