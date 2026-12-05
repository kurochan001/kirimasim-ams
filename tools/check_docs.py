#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-ams Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Check the links of the Markdown documents and the pairs of their translations.

Only the standard library is used, so CI runs this without installing anything.

- A relative link, or a link to this repository's main branch on GitHub, names
  a file or directory that exists, with the same case in every component.
- A fragment into a Markdown file names one of its headings, by GitHub's slug,
  or an <a id> or <a name>. Japanese headings keep their letters.
- Links in fenced code blocks and code spans are not links, and are skipped.
- Each X.ja.md has an X.md with the same number of lines. The license's
  reading copy keeps the line breaks of the license text, which a translation
  cannot follow, so that pair must have the same headings instead.
- An English document links no Japanese one, and a Japanese document links
  the Japanese version of a page that has one, except in the language links
  [日本語] and [English].

Run it from anywhere: python3 tools/check_docs.py. With --self-test it checks
itself against a small tree of documents with known faults.
"""
import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import unquote

REPOSITORY_URL = re.compile(r"https://github\.com/kurochan001/kirimasim-ams/(?:blob|tree)/main/([^\s)\"'<>]*)")
SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
LINK_TARGET = re.compile(r"\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
HTML_ANCHOR = re.compile(r"<a\s[^>]*?\b(?:id|name)=\"([^\"]+)\"")
FENCE = re.compile(r" *(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
LANGUAGE_LINKS = {"日本語", "English"}
# Translations held to the headings of their English document, not its lines.
# kirimasim's license copies are paired the same way.
SAME_HEADINGS = {Path("LICENSE.ja.md")}


def prose_lines(path):
    """Yield (number, line) outside fenced code, with code spans blanked."""
    fence = None
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            match = FENCE.match(line)
            if fence:
                if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) \
                        and not line[match.end():].strip():
                    fence = None
                continue
            if match:
                fence = match.group(1)
                continue
            yield number, CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line.rstrip("\n"))


def slug(text):
    """The anchor GitHub gives a heading: github-slugger's rule."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)          # images have no text
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)      # a link keeps its text
    text = re.sub(r"<[^>]+>", "", text)                       # tags keep their content
    text = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"\1", html.unescape(text)).strip().lower()
    # Letters, marks, decimal and letter numbers, connector punctuation, the
    # space and the hyphen stay; the spaces become hyphens.
    kept = (ch for ch in text if ch in " -" or unicodedata.category(ch)[0] in "LM"
            or unicodedata.category(ch) in ("Nd", "Nl", "Pc"))
    return "".join(kept).replace(" ", "-")


def anchors(path):
    found, used = set(), set()
    with open(path, encoding="utf-8") as f:
        raw = f.read().splitlines()
    for number, line in prose_lines(path):
        found.update(HTML_ANCHOR.findall(line))
        match = HEADING.match(raw[number - 1])
        if match:
            base = slug(match.group(2) or "")
            name, count = base, 0
            while name in used:
                count += 1
                name = f"{base}-{count}"
            used.add(name)
            found.add(name)
    return found


def exact_path(root, relative):
    """Whether the path exists with this case in every component, as on GitHub."""
    path = root
    for part in Path(relative).parts:
        if part == ".":
            continue
        if not path.is_dir() or part not in os.listdir(path):
            return None
        path = path / part
    return path


def link_text(line, close):
    """The text of the link whose ']' is at close, or None."""
    depth = 0
    for i in range(close, -1, -1):
        if line[i] == "]":
            depth += 1
        elif line[i] == "[":
            depth -= 1
            if depth == 0:
                return line[i + 1:close]
    return None


def documents(root):
    # The tracked files of a checkout; otherwise every file but build trees.
    if (root / ".git").exists():
        listed = subprocess.run(["git", "ls-files", "*.md", "*.yml", "*.yaml"], cwd=root, check=True,
                                stdout=subprocess.PIPE, text=True).stdout.splitlines()
    else:
        listed = [str(p.relative_to(root)) for p in root.rglob("*") if p.suffix in (".md", ".yml", ".yaml")
                  and not any(part.startswith(".") and part != ".github" or part == "build"
                              for part in p.relative_to(root).parts)]
    return sorted(Path(name) for name in listed)


def check(root):
    root = Path(root).resolve()
    problems, links, cache = [], 0, {}
    names = documents(root)
    markdown = [name for name in names if name.suffix == ".md"]

    def target_anchors(path):
        if path not in cache:
            cache[path] = anchors(path)
        return cache[path]

    def check_target(name, number, relative, fragment, text):
        # relative is the path from the repository root, decoded; empty for
        # a fragment alone.
        if relative.startswith("../") or relative == "..":
            problems.append(f"{name}:{number}: link leaves the repository: {relative}")
            return
        target = exact_path(root, relative) if relative else root / name
        if target is None:
            problems.append(f"{name}:{number}: no such file: {relative}")
            return
        if target.suffix == ".md" and name.suffix == ".md":  # the issue forms link both languages
            japanese = name.name.endswith(".ja.md")
            if not japanese and target.name.endswith(".ja.md") and text not in LANGUAGE_LINKS:
                problems.append(f"{name}:{number}: an English document links a Japanese one: {relative}")
            if japanese and not target.name.endswith(".ja.md") and text not in LANGUAGE_LINKS \
                    and target.with_name(target.name[:-3] + ".ja.md").exists():
                problems.append(f"{name}:{number}: a Japanese document links the English version: {relative}")
        if target.suffix == ".md" and fragment and fragment not in target_anchors(target):
            problems.append(f"{name}:{number}: no anchor #{fragment} in {target.relative_to(root)}")

    for name in names:
        path = root / name
        if name.suffix == ".md":
            lines = prose_lines(path)
        else:
            with open(path, encoding="utf-8") as f:
                lines = list(enumerate(f.read().splitlines(), 1))
        for number, line in lines:
            for match in REPOSITORY_URL.finditer(line):
                links += 1
                relative, _, fragment = match.group(1).partition("#")
                check_target(name, number, unquote(relative).rstrip("/") or ".", unquote(fragment), None)
            if name.suffix != ".md":
                continue
            for match in LINK_TARGET.finditer(line):
                target = match.group(1).strip("<>")
                if SCHEME.match(target):
                    continue  # an external link, or one to this repository, checked above
                links += 1
                relative, _, fragment = target.partition("#")
                relative = unquote(relative)
                if relative:
                    relative = os.path.normpath(os.path.join(os.path.dirname(name), relative))
                check_target(name, number, relative, unquote(fragment), link_text(line, match.start()))

    pairs = 0
    listed = set(markdown)
    for name in markdown:
        if not name.name.endswith(".ja.md"):
            continue
        english = name.with_name(name.name[:-6] + ".md")
        if english not in listed:
            problems.append(f"{name}: no English document {english}")
            continue
        pairs += 1
        texts = [(root / n).read_text(encoding="utf-8").splitlines() for n in (english, name)]
        if name in SAME_HEADINGS:
            levels = [[m.group(1) for line in text if (m := HEADING.match(line))] for text in texts]
            if levels[0] != levels[1]:
                problems.append(f"{name}: headings {levels[1]}, but {english} has {levels[0]}")
        elif len(texts[0]) != len(texts[1]):
            problems.append(f"{name}: {len(texts[1])} lines, but {english} has {len(texts[0])}")
    return problems, links, len(names), pairs


SELF_TEST = {
    "README.md": "[日本語](README.ja.md)\n\n# Run the 1 MHz sine comparator\n\n## FAQ\n\n## FAQ\n\n"
                 "[ok](#run-the-1-mhz-sine-comparator) [dup](#faq-1) [id](docs/A.md#kept)\n"
                 "[bad](#faq-2) [file](docs/missing.md) [case](docs/a.md) [ja](docs/A.ja.md)\n"
                 "```\n[fenced](nowhere.md)\n```\n`[span](nowhere.md)`\n"
                 "[url](https://github.com/kurochan001/kirimasim-ams/blob/main/docs/A.md#nothing)\n",
    "README.ja.md": "[English](README.md)\n\n# 正弦波の比較器を動かす\n\n## よくある質問\n\n## よくある質問\n\n"
                    "[ok](#正弦波の比較器を動かす) [ok](#%E3%82%88%E3%81%8F%E3%81%82%E3%82%8B%E8%B3%AA%E5%95%8F-1)\n"
                    "[en](docs/A.md) [ok](docs/A.ja.md#ひとつめ)\n"
                    "```\n```\n`x`\n\n",
    "docs/A.md": "# First\n\n<a id=\"kept\"></a>\n",
    "docs/A.ja.md": "# ひとつめ\n",
    "LICENSE.md": "# License\n\nwrapped\nlines\n",
    "LICENSE.ja.md": "# ライセンス\n\n## 余分な見出し\n",
}
SELF_TEST_PROBLEMS = {
    "README.md:10: no anchor #faq-2 in README.md",
    "README.md:10: no such file: docs/missing.md",
    "README.md:10: no such file: docs/a.md",
    "README.md:10: an English document links a Japanese one: docs/A.ja.md",
    "README.md:15: no anchor #nothing in docs/A.md",
    "README.ja.md:10: a Japanese document links the English version: docs/A.md",
    "README.ja.md: 14 lines, but README.md has 15",
    "docs/A.ja.md: 1 lines, but docs/A.md has 3",
    "LICENSE.ja.md: headings ['#', '##'], but LICENSE.md has ['#']",
}


def self_test():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for name, text in SELF_TEST.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        problems, links, files, pairs = check(root)
    if set(problems) != SELF_TEST_PROBLEMS or (links, files, pairs) != (14, 6, 3):
        print("self-test failed:", file=sys.stderr)
        for line in sorted(set(problems) ^ SELF_TEST_PROBLEMS):
            print(("unexpected: " if line in problems else "missing: ") + line, file=sys.stderr)
        print(f"{links} links, {files} files, {pairs} pairs", file=sys.stderr)
        return 1
    print(f"self-test: the {len(SELF_TEST_PROBLEMS)} planted faults were found, and nothing else")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--self-test", action="store_true", help="check the checker on planted faults")
    parser.add_argument("root", nargs="?", default=Path(__file__).resolve().parent.parent, type=Path)
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    problems, links, files, pairs = check(args.root)
    for problem in problems:
        print(problem)
    print(f"{links} links in {files} files and {pairs} translation pairs: "
          f"{len(problems) or 'no'} problem{'' if len(problems) == 1 else 's'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
