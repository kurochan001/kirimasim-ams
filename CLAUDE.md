# CLAUDE.md: rules for Claude Code working on kirimasim-ams

[日本語](CLAUDE.ja.md) · This English text is the main version; the Japanese version follows it, and where they differ, this text holds.

## Purpose of the project

kirimasim-ams is a VPI bridge between a SystemVerilog simulator and kirimaspice's transient sessions. One plugin, `kirimasim_ams.vpi`, built from `src/bridge.cpp`, runs in kirimasim and in Icarus Verilog 13.0. It implements M3–M5 of kirimaspice's mixed-signal plan. The [README](README.md) gives the status, and the [extension plan](docs/notes/extension-plan.md) the milestones from M6 on.

## Layout

| Path | Content |
| --- | --- |
| `src/bridge.cpp` | The bridge: plusargs, binding, synchronization with the analog session, diagnostics |
| `rtl/` | `kirimasim_ams_gpio.sv`, the bidirectional GPIO helper |
| `tests/` | `compare.py` and `waveforms.py`, the cases they run, and the VPI probes |
| `tools/check_docs.py` | The check of the documents' links, anchors and translations |
| `tools/clang-format-requirements.txt` | The clang-format version, with its hashes, that the format check of CI installs |
| `docs/` | The user and reference manuals, the FAQ and glossary, and plans and records in `docs/notes/` |

## Build and test commands

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DKIRIMASIM_AMS_WERROR=ON \
  -DCMAKE_PREFIX_PATH="$PWD/build/spice" -DVPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include"
cmake --build build
ctest --test-dir build --no-tests=error --output-on-failure
python3 tools/check_docs.py
git ls-files -z '*.cpp' '*.c' '*.h' | xargs -0 clang-format --dry-run --Werror
```

- The tests need kirimasim, Icarus Verilog 13.0 and libfst. [Run the tests](docs/USER_MANUAL.md#run-the-tests) gives the options that find them.
- CI runs on GitHub's standard runners, Ubuntu 24.04 x86-64 and macOS 26 arm64, at the revisions of kirimasim and kirimaspice that `ci.yml` pins; Nightly follows their `main`. Workflows do not use self-hosted runners: the public logs of a job name the machine that ran it.

## Tests

- Every case gives the same observations in kirimasim and in Icarus Verilog 13.0, is checked against an analytic solution or an independent run, and states the reason for its tolerance.
- Existing transition times and double values must not change. If they do, record the reason.
- Each new case must fail when the code it targets is removed. Check it by removing or changing that code, and say so in the commit.
- A new case updates the case counts: the alt text of the README figure in both READMEs, the description and body of `docs/diagrams/development-progress.svg` and `.ja.svg`, and two places in each of `docs/notes/extension-plan.md` and `.ja.md`. It also adds a row to the README's case table.
- When the line count of `src/bridge.cpp` changes, update it in the extension plan.

## Documents

- The English documents are canonical. Each English and Japanese pair keeps the same structure and the same number of lines. `tools/check_docs.py` checks the lines, the links and the anchors, and CI runs it.
- Measurements state the environment and the versions, and say what was not run.

## How to write commits

- One commit per item, in English, with an imperative first line of at most 72 characters and the reason in the body.
- When Claude Code helped, add the trailer `Assisted-by: Claude Code:<model name and version>`, as kirimasim does; other tools add `Assisted-by: <tool>:<model and version>`. Do not add `Co-Authored-By`.
- Do not add `Signed-off-by`: the project does not use the DCO.
- The author email of commits is the GitHub noreply address.
- Changes go directly to `main`, pushed only when a person says so. After a push, CI must pass on both Ubuntu and macOS, and the report gives its result.

## Code under the GPL or LGPL

- No code under the GPL or LGPL (any version) is taken in. Icarus Verilog (GPL) is built and run only as a host.
- Do not copy other projects' tests or the reproducing code of their issues. Write the test anew from what the bug is.

## What must not go in the public repository

- Absolute paths of home directories, user names, machine names, and e-mail addresses (except GitHub noreply addresses and the contact in `CODE_OF_CONDUCT.md`).
- Information about workplaces or work.
- Output, logs or waveforms of commercial simulators. Do not run commercial simulators.
- Copies of the text or figures of standards, papers or manuals. Section numbers and summaries in your own words are fine.
- Build outputs.

## Write "not confirmed" for what is not known

Do not fill in by guessing what has not been checked: versions, the behaviour of the hosts or of kirimaspice, performance figures. Write "not confirmed", with a way to check it.

## What to ask a person first

Show the proposal and its diff, and wait, before: changing an existing expected value, adding a dependency or a tool to install, changing CI policy or published text, posting to another project's issues, or pushing. Texts with official wording (licenses, codes of conduct) are fetched from the official source, not written from memory.

@AGENTS.md
