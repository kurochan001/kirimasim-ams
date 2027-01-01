# kirimasim-ams documentation guide

[Project README](../README.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one. · [日本語](README.ja.md)

[Open-source tools and approved uses](OPEN_SOURCE_TOOLS.md)

Written on 2026-12-05 for commit `df22dc8`, and checked again against commit `8a3a80d` on 2026-12-06. Choose a document by what you want to do. Where a document and the program disagree, the program is what runs, and the disagreement is a defect in one of them.

| What you want to know | Read first | Then |
| --- | --- | --- |
| How do I build it and run a first circuit? | [User manual](USER_MANUAL.md) | [README](../README.md) |
| What do the plusargs, boundary elements and diagnostics mean? | [Reference manual](REFERENCE_MANUAL.md) | [Glossary](GLOSSARY.md) |
| How do SystemVerilog signals connect to SPICE nodes? | [User manual: connect a circuit](USER_MANUAL.md#connect-a-circuit) | [Reference manual: HDL requirements](REFERENCE_MANUAL.md#hdl-requirements) |
| How do the two simulators keep the same time? | [Reference manual: time and synchronization rules](REFERENCE_MANUAL.md#time-and-synchronization-rules) | [README's timing diagram](../README.md#run-the-sine-comparator) |
| Are the results right, and how is that checked? | [FAQ](FAQ.md#results-and-time) | [README's verification](../README.md#verify-the-bridge) |
| What comes next? | [Extension plan](notes/extension-plan.md) | |

## Using kirimasim-ams

- [User manual](USER_MANUAL.md): building, a first simulation, connecting a circuit, probes and real drives, GPIO, time, speed, tests and troubleshooting.
- [Reference manual](REFERENCE_MANUAL.md): plusargs, netlist and HDL requirements, boundary element parameters, synchronization rules, statistics output, diagnostics and build options.
- [FAQ](FAQ.md) and [glossary](GLOSSARY.md): common questions and the terms the documents use.

## Plans

The documents in [notes/](notes/) are plans, proposals and records.

- [Extension plan](notes/extension-plan.md): milestones M6–M16, their completion criteria, risks and open decisions.
- [M7 preparation: shell markers and real ports](notes/m7-shell-probe.md): results checked on both hosts on 2026-12-05, and how to reproduce them.
- [Review of 2026-12-05](notes/review-2026-12-05.md): findings, what was fixed and how it was checked, and proposals.
- [Handoff of 2026-12-07](notes/claude-code-handoff-2026-12-07.md): what the review of the kirimasim series left here.
- kirimaspice's [mixed-signal co-simulation plan](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.md): the design and completion criteria of M1–M5. This repository implements M3–M5.

## Taking part

- [Contributing](../CONTRIBUTING.md): what the project accepts, the checks to run before reporting a change, and commits.
- [Security policy](../SECURITY.md): reporting a vulnerability.
- [Code of conduct](../CODE_OF_CONDUCT.md): the Contributor Covenant 2.1.
- [CLAUDE.md](../CLAUDE.md) and [AGENTS.md](../AGENTS.md): the rules for coding agents, which bind people as well.

## Related projects

- [kirimasim](https://github.com/kurochan001/kirimasim): the SystemVerilog simulator, one of the hosts.
- [kirimaspice](https://github.com/kurochan001/kirimaspice): the SPICE simulator. Its [mixed-signal simulation](https://github.com/kurochan001/kirimaspice/blob/main/docs/MIXED_SIGNAL.md) document has connection examples and verification results.
