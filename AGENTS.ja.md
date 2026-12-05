# AGENTS.md：kirimasim-ams で作業するコーディングエージェントの規則

[English](AGENTS.md) · この英語版が正本です。日本語版はその訳で、食い違ったときは英語版に従います。

このファイルは、規則のありかと、Claude Code 以外のツールへの当てはめ方だけを示します。規則そのものは繰り返しません。規則からずれていかないようにするためです。

## 規則のありか

何かを変える前に [CLAUDE.md](CLAUDE.ja.md) を読んでください。題名は Claude Code ですが、その規則はどのコーディングエージェントも縛ります。ビルドとテストのコマンド、テストと期待値、文書、コミット、公開リポジトリに入れてはいけないものです。CLAUDE.md が正本で、このファイルと食い違うときは CLAUDE.md に従います。

プロジェクトの今の状態は、日付の付いたメモではなく、[README.md](README.ja.md) と[拡張計画](docs/notes/extension-plan.ja.md)で確かめてください。

## コミットの印

- トレーラー `Assisted-by: <tool>:<model and version>` を、作業したツールの名前で付けます。例：`Assisted-by: Codex:GPT-6`。CLAUDE.md がこのトレーラーに `Claude Code` と書くところは、自分のツールの名前にします。
- `Co-Authored-By` と `Signed-off-by` は付けません。

## 先に人に聞くこと

既存の期待値、公開する文章、CI の方針、依存関係、入れるツールを変える前には、提案とその差分を見せて待ちます。

プッシュは人が言ったときにだけ、2 つの CTest スイート、`python3 tools/check_docs.py`、clang-format の検査が通ってから行い、その結果を報告します。

人の了承なしに、ほかのプロジェクトの Issue やプルリクエストに書き込まないでください。
