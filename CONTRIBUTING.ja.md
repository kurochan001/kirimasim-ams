# kirimasim-ams への貢献

[English](CONTRIBUTING.md) · この英語版が正本です。日本語版はその訳で、食い違ったときは英語版に従います。

関心を持っていただきありがとうございます。kirimasim-ams は、SystemVerilog シミュレータと kirimaspice の過渡解析セッションをつなぐ VPI ブリッジで、開発の初期段階にあります。状況は [README](README.ja.md) に、この先のことは[拡張計画](docs/notes/extension-plan.ja.md)にあります。

## 今受け付けているもの

今のところ、kirimasim-ams が受け付けるのは、4 つのフォームからの **Issue だけ**です。プルリクエストは受け付けず、共同作業者が `main` にプッシュします。受け付けるものが増えるときは、このファイルと README に書きます。

- **バグ報告**：できるだけ小さくしたネットリストと SystemVerilog のソース、コマンドライン、kirimasim-ams・kirimasim・kirimaspice のコミット、ホストとその版、期待した結果とその根拠、`+ams_stats` を付けて実行したログ。
- **テストの期待値の誤りの報告**：根拠を添えます。解析解、独立した実行、kirimaspice の文書のどれかです。
- **機能の要望**：対応してほしい plusarg、境界素子、ホスト、診断メッセージ。
- **計画の提案**：[拡張計画](docs/notes/extension-plan.ja.md)のマイルストーンや決定事項の変更。

脆弱性は Issue ではなく、[セキュリティポリシー](SECURITY.ja.md)のとおりに報告してください。kirimasim や kirimaspice だけの問題は、それぞれのリポジトリへどうぞ。

商用シミュレータの出力、ログ、波形、診断メッセージは、匿名化した抜粋や要約も含めて載せないでください（[FAQ](docs/FAQ.ja.md#商用シミュレータの出力を-issue-に載せてよいですか)）。規格、論文、マニュアル、他人の書いたコードの文章や図、勤務先の秘密情報も貼らないでください。節の番号を挙げ、自分の言葉で説明し、小さな回路は自分で書いてください。

## AI ツールの利用

AI ツールの利用は歓迎します。AI ツールが手伝ったコミットは、kirimasim と同じく、トレーラー `Assisted-by: <tool>:<model and version>` でそう示します。例：`Assisted-by: Claude Code:Claude Opus 5.5`。AI ツールに `Co-Authored-By` は使いません。送ったコードの責任は、一行残らずあなたにあります。読み、テストし、説明できるようにしてください。

## ビルドとテスト

[ユーザーマニュアル](docs/USER_MANUAL.ja.md#ビルド)のとおりにビルドし、[テストを走らせる](docs/USER_MANUAL.ja.md#テストを走らせる)のオプションを付けます。変更を報告する前に、2 つの CTest スイート、文書の検査、整形の検査を走らせ、その結果を添えてください。

```sh
ctest --test-dir build --no-tests=error --output-on-failure
python3 tools/check_docs.py
git ls-files -z '*.cpp' '*.c' '*.h' | xargs -0 clang-format --dry-run --Werror
```

## テストと期待値

- 各ケースは kirimasim と Icarus Verilog 13.0 で同じ観測を出し、解析解か独立した実行と照合し、許容誤差の理由を書きます。
- 新しいケースは、対象のコードを取り除くと失敗します。どう確かめたかをコミットに書いてください。
- 既存の遷移時刻と double の値は変えません。変えざるを得ないときは、`src/` の変更とは別のコミットで理由を書きます。
- テストを通すために期待値やテストを書き換えないでください。ブリッジと期待値が食い違うときは、まずどちらが解析解に従っているかを示してください。
- 新しいケースを足したら、README のケースの表に行を足し、README、進捗の図、拡張計画にあるケースの数を更新します。

## コード

- このプロジェクトのコードのファイルには SPDX の行 `Apache-2.0 WITH LLVM-exception` を書き、新しいファイルはその前に著作権の行 `Copyright (c) 2026 The kirimasim-ams Authors` を置いて始めます。`CMakeLists.txt` と、テストの回路とテストベンチの多くは、SPDX の行だけです。
- 変更した行は、リポジトリの `.clang-format` で整形してください（`git clang-format`）。ソースは clang-format 23 で整形済みで、CI の `format` ジョブが clang-format 23.1.5 で確かめます。この版は `tools/clang-format-requirements.txt` が固定し、入れ方もそこにあります。`git config blame.ignoreRevsFile .git-blame-ignore-revs` とすると、GitHub の blame の表示と同じく、`git blame` がその整形のコミットを飛ばします。インデントと改行は `.editorconfig` に従います。
- ビルドは `-Wall -Wextra -Wpedantic` で警告を出し、CI は警告をエラーにします（`-DKIRIMASIM_AMS_WERROR=ON`）。
- GPL や LGPL のコードは取り込みません。Icarus Verilog はホストとしてビルドし、動かすだけです。
- [CLAUDE.md](CLAUDE.ja.md) に従ってください。エージェントだけでなく人も縛る規則です。

## 文書

- 英語の文書が正本です。それぞれに日本語訳 `<name>.ja.md` があり、構成と行数を揃えます。
- `python3 tools/check_docs.py` が行数、リンク、アンカーを確かめ、CI もこれを走らせます。
- 測定には環境と版を書き、走らせなかったものはそう書きます。

## コミット

- 目的ごとに 1 コミットにし、英語で、1 行目は命令形で 72 文字以内、本文に理由を書きます。
- 作者のメールアドレスは GitHub の noreply アドレスにします。
- `Signed-off-by` は付けません。このプロジェクトは DCO を使いません。

## AI の利用と検証資料

AI が作成を支援した変更には [AI 開発方針](AI_POLICY.ja.md)に従って `Assisted-by: <ツール>:<モデルと版>` を付けます。AI を共同著者にせず、既存の期待値の変更は実装と分けてください。

商用シミュレータや比較・検証用の商用プログラムは実行・比較・リバースエンジニアリング・内部調査をせず、他者にも依頼しません。出力や診断は、第三者の結果、匿名化した要約、添付やリンクを含め、利用も投稿もしません。 規格の節番号と自作の最小例を示してください。
