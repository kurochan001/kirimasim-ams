# kirimasim-ams 文書の案内

[English](README.md) · [プロジェクトの README](../README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

[オープンソースツールと認められた用途](OPEN_SOURCE_TOOLS.ja.md)

2026-12-05 にコミット `df22dc8` に合わせて書き、2026-12-06 にコミット `8a3a80d` と照らし直しました。したいことから文書を選んでください。文書とプログラムが食い違うときは、動くのはプログラムで、その食い違いはどちらかの不具合です。

| 知りたいこと | まず読む | 次に |
| --- | --- | --- |
| ビルドして、最初の回路を動かすには？ | [ユーザーマニュアル](USER_MANUAL.ja.md) | [README](../README.ja.md) |
| plusarg、境界素子、診断メッセージの意味は？ | [リファレンスマニュアル](REFERENCE_MANUAL.ja.md) | [用語集](GLOSSARY.ja.md) |
| SystemVerilog の信号と SPICE の節点をどうつなぐ？ | [ユーザーマニュアル：回路をつなぐ](USER_MANUAL.ja.md#回路をつなぐ) | [リファレンスマニュアル：HDL への要件](REFERENCE_MANUAL.ja.md#hdl-への要件) |
| 2 つのシミュレータはどう時刻を合わせている？ | [リファレンスマニュアル：時間と同期の規則](REFERENCE_MANUAL.ja.md#時間と同期の規則) | [README のタイミング図](../README.ja.md#正弦波比較器を動かす) |
| 結果は正しい？ どう確かめている？ | [FAQ](FAQ.ja.md#結果と時間) | [README の検証結果](../README.ja.md#ブリッジを検証する) |
| これから何を足す？ | [拡張計画](notes/extension-plan.ja.md) | |

## kirimasim-ams を使う

- [ユーザーマニュアル](USER_MANUAL.ja.md)：ビルド、最初のシミュレーション、回路のつなぎ方、プローブと実数の駆動、GPIO、時間の扱い、速さ、テスト、困ったとき。
- [リファレンスマニュアル](REFERENCE_MANUAL.ja.md)：plusarg、ネットリストと HDL への要件、境界素子のパラメータ、同期の規則、統計の出力、診断メッセージ、ビルドのオプション。
- [FAQ](FAQ.ja.md) と[用語集](GLOSSARY.ja.md)：よくある質問と、文書で使う用語。

## 計画

[notes/](notes/) の文書は計画、提案、記録です。

- [拡張計画](notes/extension-plan.ja.md)：M6〜M16 のマイルストーン、完了の条件、リスクと決めること。
- [M7 の準備：殻の目印と real ポートの確認](notes/m7-shell-probe.ja.md)：2026-12-05 に両ホストで確かめた結果と、再現の手順。
- [2026-12-05 のレビュー](notes/review-2026-12-05.ja.md)：指摘、修正したことと確かめ方、提案。
- [2026-12-07 のハンドオフ](notes/claude-code-handoff-2026-12-07.ja.md)：kirimasim シリーズのレビューがここに残したこと。
- kirimaspice の[混在シミュレーションの開発計画](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.ja.md)：M1〜M5 の設計案と完了条件。このリポジトリは M3〜M5 を実装したものです。

## 参加する

- [貢献の手引き](../CONTRIBUTING.ja.md)：受け付けるもの、変更を報告する前に走らせる検査、コミット。
- [セキュリティポリシー](../SECURITY.ja.md)：脆弱性の報告。
- [行動規範](../CODE_OF_CONDUCT.ja.md)：Contributor Covenant 2.1。
- [CLAUDE.md](../CLAUDE.ja.md) と [AGENTS.md](../AGENTS.ja.md)：コーディングエージェントの決まり。人にも同じく当てはまります。

## 関係するプロジェクト

- [kirimasim](https://github.com/kurochan001/kirimasim)：SystemVerilog シミュレータ。ホストの 1 つ。
- [kirimaspice](https://github.com/kurochan001/kirimaspice)：SPICE シミュレータ。その[デジタル・アナログ混在シミュレーション](https://github.com/kurochan001/kirimaspice/blob/main/docs/MIXED_SIGNAL.ja.md)の文書に、接続例と検証結果があります。
