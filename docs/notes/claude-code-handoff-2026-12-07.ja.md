# 2026-12-07 のハンドオフ

[English](claude-code-handoff-2026-12-07.md) · [拡張計画](extension-plan.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

2026-12-07 に保守者の依頼で、コミット `1fed415` の時点で、何もビルドしていないクラウドの作業環境の Claude Opus 5.5 のセッションが書きました。kirimasim シリーズの公開リポジトリのレビューを受けたもので、保守者はおすすめの方針を選び（「おすすめで」）、変更のプッシュを依頼しました。[CLAUDE.md](../../CLAUDE.ja.md) がこのノートより優先します。

## このセッションが変えたこと

- README に kirimasim シリーズの表を足しました。シリーズのすべてのリポジトリと、kirimasim の[一緒に動かした版](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.ja.md)へリンクします。
- このノートを足し、[文書の案内](../README.ja.md)からリンクしました。
- 実行したのは `tools/check_docs.py` だけです。コードは変えていないので、ビルドもテストもしていません。

## 残っていること

- A1：まだ開いている Issue [#2](https://github.com/kurochan001/kirimasim-ams/issues/2) は、長い実行での ITL5 と、それに達したときのメッセージを文書にするよう求めています。ユーザーマニュアルに書き、kirimaspice と同じように `KNOWN_ISSUES.md` とその日本語版を作って、ブリッジの既知の制限を Issue とともに並べます。
- A2：`ci.yml` は kirimasim の `v0.5.0`（`ec31382c`）に固定していますが、kirimasim は 2026-12-07 に 0.6.0（`8801b6f4`）を出しました。固定を動かすには両方のホストで全ケースが通る必要があり、CI も変わるので、提案して人を待ちます。動かしたら、kirimasim の互換表の kirimasim-ams の行を直します。
- A3：kirimasim-ams はまだリリースしていません。リリースやタグは保守者が決めます。出したら、互換表にその名前を書きます。
