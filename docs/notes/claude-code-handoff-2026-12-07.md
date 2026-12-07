# Handoff of 2026-12-07

[日本語](claude-code-handoff-2026-12-07.ja.md) · [Extension plan](extension-plan.md) · This English version is canonical. The Japanese version is its translation; where they differ, follow this one.

Written on 2026-12-07 at the maintainer's request, at commit `1fed415`, by a Claude Opus 5.5 session in a cloud workspace that built nothing. It follows a review of the public repositories of the kirimasim series, for which the maintainer chose the recommended direction ("おすすめで") and asked for the changes to be pushed. [CLAUDE.md](../../CLAUDE.md) holds over this note.

## What this session changed

- The README has a table of the kirimasim series, which links every repository of the series and kirimasim's [Revisions run together](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.md).
- This note, linked from the [documentation guide](../README.md).
- Only `tools/check_docs.py` was run; nothing was built or tested, as no code changed.

## What is left

- A1: issue [#2](https://github.com/kurochan001/kirimasim-ams/issues/2), still open, asks to document ITL5 for long runs and the message that reaching it gives. Add it to the user manual, and start a `KNOWN_ISSUES.md` with its Japanese version, as kirimaspice has, that lists the known limits of the bridge with their issues.
- A2: `ci.yml` pins kirimasim `v0.5.0` (`ec31382c`), while kirimasim released 0.6.0 (`8801b6f4`) on 2026-12-07. Moving the pin needs every case to pass on both hosts, and it changes CI, so propose it and wait for a person. After the move, change the row of kirimasim-ams in kirimasim's compatibility table.
- A3: kirimasim-ams has made no release. A release or a tag is the maintainer's decision; when one is made, the compatibility table names it.
