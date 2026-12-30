# CLAUDE.md：kirimasim-ams で作業する Claude Code の規則

[English](CLAUDE.md) · この英語版が正本です。日本語版はその訳で、食い違ったときは英語版に従います。

## プロジェクトの目的

kirimasim-ams は、SystemVerilog シミュレータと kirimaspice の過渡解析セッションをつなぐ VPI ブリッジです。`src/bridge.cpp` からビルドする 1 つのプラグイン `kirimasim_ams.vpi` が、kirimasim でも Icarus Verilog 13.0 でも動きます。kirimaspice の混在信号の計画の M3〜M5 を実装しています。状況は [README](README.ja.md) に、M6 以降のマイルストーンは[拡張計画](docs/notes/extension-plan.ja.md)にあります。

## 構成

| パス | 内容 |
| --- | --- |
| `src/bridge.cpp` | ブリッジ本体。plusarg、結び付け、アナログのセッションとの同期、診断メッセージ |
| `rtl/` | 双方向 GPIO のヘルパー `kirimasim_ams_gpio.sv` |
| `tests/` | `compare.py` と `waveforms.py`、それらが走らせるケース、VPI のプローブ |
| `tools/check_docs.py` | 文書のリンク、アンカー、訳の検査 |
| `tools/clang-format-requirements.txt` | CI の整形の検査が入れる clang-format の版とハッシュ |
| `docs/` | ユーザーマニュアルとリファレンスマニュアル、FAQ と用語集、`docs/notes/` の計画と記録 |

## ビルドとテストのコマンド

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DKIRIMASIM_AMS_WERROR=ON \
  -DCMAKE_PREFIX_PATH="$PWD/build/spice" -DVPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include"
cmake --build build
ctest --test-dir build --no-tests=error --output-on-failure
python3 tools/check_docs.py
git ls-files -z '*.cpp' '*.c' '*.h' | xargs -0 clang-format --dry-run --Werror
```

- テストには kirimasim、Icarus Verilog 13.0、libfst が要ります。それらを見つけるオプションは[テストを走らせる](docs/USER_MANUAL.ja.md#テストを走らせる)にあります。
- CI は GitHub の標準ランナー、Ubuntu 24.04 x86-64 と macOS 26 arm64 で、`ci.yml` が固定した kirimasim と kirimaspice の版で動きます。Nightly はそれらの `main` を追います。ワークフローはセルフホストのランナーを使いません。ジョブの公開ログに、実行したマシンの名前が出るからです。

## テスト

- どのケースも kirimasim と Icarus Verilog 13.0 で同じ観測を出し、解析解か独立した実行と照合し、許容誤差の理由を書きます。
- 既存の遷移時刻と double の値は変えません。変わったときは理由を記録します。
- 新しいケースは、対象のコードを取り除くと失敗しなければなりません。そのコードを取り除くか変えて確かめ、コミットにそう書きます。
- ケースを足したら、ケースの数を更新します。両方の README の図の代替テキスト、`docs/diagrams/development-progress.svg` と `.ja.svg` の説明と本文、`docs/notes/extension-plan.md` と `.ja.md` のそれぞれ 2 か所です。README のケースの表にも行を足します。
- `src/bridge.cpp` の行数が変わったら、拡張計画の行数を更新します。

## 文書

- 英語の文書が正本です。英語と日本語の対は、構成と行数を揃えます。`tools/check_docs.py` が行数、リンク、アンカーを確かめ、CI もこれを走らせます。
- 測定には環境と版を書き、走らせなかったものはそう書きます。

## コミットの書き方

- 項目ごとに 1 コミットにし、英語で、1 行目は命令形で 72 文字以内、本文に理由を書きます。
- Claude Code が手伝ったときは、kirimasim と同じく、トレーラー `Assisted-by: Claude Code:<model name and version>` を付けます。ほかのツールは `Assisted-by: <tool>:<model and version>` を付けます。`Co-Authored-By` は付けません。
- `Signed-off-by` は付けません。このプロジェクトは DCO を使いません。
- コミットの作者のメールアドレスは GitHub の noreply アドレスです。
- 変更は `main` に直接入れ、人が言ったときにだけプッシュします。プッシュしたら CI が Ubuntu と macOS の両方で通る必要があり、報告にその結果を書きます。

## GPL や LGPL のコード

- GPL や LGPL（どの版も）のコードは取り込みません。Icarus Verilog（GPL）はホストとしてビルドし、動かすだけです。
- ほかのプロジェクトのテストや、その Issue の再現コードを写さないでください。テストは、何が不具合なのかから新しく書きます。

## 公開リポジトリに入れてはいけないもの

- ホームディレクトリの絶対パス、ユーザー名、マシン名、メールアドレス（GitHub の noreply アドレスと `CODE_OF_CONDUCT.md` の連絡先を除く）。
- 勤務先や業務の情報。
- 商用シミュレータの出力、ログ、波形。商用シミュレータは動かしません。
- 規格、論文、マニュアルの文章や図の写し。節の番号と、自分の言葉での要約はかまいません。
- ビルドの出力。

## わからないことは「未確認」と書く

確かめていないことを推測で埋めないでください。版、ホストや kirimaspice の振る舞い、性能の数字などです。「未確認」と書き、確かめ方を添えます。

## 先に人に聞くこと

次のことの前には、提案とその差分を見せて待ちます。既存の期待値を変える、依存関係や入れるツールを足す、CI の方針や公開する文章を変える、ほかのプロジェクトの Issue に書き込む、プッシュする。正式な文言のある文書（ライセンス、行動規範）は、記憶から書かず、公式の出典から取ってきます。

英語版は [AGENTS.md](AGENTS.ja.md) を取り込みます。[AI 開発方針](AI_POLICY.ja.md)も参照してください。
