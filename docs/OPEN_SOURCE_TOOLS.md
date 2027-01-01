# Approved open-source tools and uses for kirimasim-ams

[日本語](OPEN_SOURCE_TOOLS.ja.md) · [README](../README.md) · [AI policy](../AI_POLICY.md)

Check each bridge case against an analytical solution or an independent run and justify the tolerance. Agreement between the two digital hosts alone cannot validate the analog solver.

The table distinguishes minimum requirements (≥), pinned versions and examples of tested configurations. Use each tool only for the purpose shown.

| Tool | Approved use | Conditions and limits | Evidence |
| --- | --- | --- | --- |
| kirimasim, Icarus Verilog 13.0 | Load the VPI bridge and compare observations on both hosts. | Use the test setup for both hosts and record the time step, units and transition times. | [User manual](USER_MANUAL.md) · [Development rules](../CLAUDE.md) |
| kirimaspice | Solve the analog transient through the C API. | Record the circuit and reference waveform. Both hosts use the same solver. | [README](../README.md) · [CMakeLists.txt](../CMakeLists.txt) |
| libfst, Surfer | Read back FST data and display mixed-signal waveforms. | Use the recorded values and time scale for comparisons. A screenshot is only a visual aid. | [README](../README.md) · [CMakeLists.txt](../CMakeLists.txt) |
| CMake, Ninja, CTest, Python ≥ 3.12, clang-format | Build the plugin and check tests, documents and formatting. | Run both CTest suites and report each result. | [Development rules](../CLAUDE.md) · [ci.yml](../.github/workflows/ci.yml) |

## Other uses and source access

For an unlisted tool or a different use, [ask the maintainers](https://github.com/kurochan001/kirimasim-ams/issues/new/choose) first. Include the name, version, purpose and proposed evidence. Prior use in CI does not qualify a result as an expected value.

Running a tool grants no permission to inspect or port its source. Keep GPL or LGPL source out of implementation sessions. Follow the [commercial EDA restrictions and approval process](../AI_POLICY.md).
