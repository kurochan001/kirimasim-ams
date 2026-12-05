# kirimasim-ams の拡張計画

[English](extension-plan.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

この計画は 2026-12-05 に、kirimasim-ams `2376826`、kirimaspice `60c52d5`、kirimasim `81e6e9f2` を読んで作成しました。FMI のマイルストーン M14〜M16 は同じ日に、kirimasim-ams `5dc9757`、kirimaspice `60c52d5`、kirimasim `ea4c35ed` を読んで足しました。制約 17、M11 の作業 6、M12 の作業 4、E19 は 2026-12-06 に、kirimasim-ams `a727dac` と kirimaspice `60c52d5` を読んで足しました。マイルストーンの番号は、kirimaspice の[デジタル・アナログ混在シミュレーションの開発計画](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.ja.md)の M1〜M5 に続けて M6 からとします。

## 目次

- [要約](#要約)
- [現状の整理](#現状の整理)
- [拡張の方針](#拡張の方針)
- [ロードマップ](#ロードマップ)
- [各マイルストーンの詳細](#各マイルストーンの詳細)
- [テストと検証の進め方](#テストと検証の進め方)
- [リスクと未決事項](#リスクと未決事項)
- [次の一手](#次の一手)
- [参照した資料](#参照した資料)

## 要約

kirimasim-ams を、理想素子の 1 ブロックを 1 ビットずつつなぐブリッジから、TOML の全体設定だけで SystemVerilog のモジュールを SPICE のサブサーキットに置き換えて自動でつなぎ、トランジスタを含む複数のブロックを回帰テストに載せられるブリッジへ広げます。あわせて、アナログのブロック、デジタルの設計、混在のブロックを FMI 3 の FMU にし、ほかのシミュレーションツールから動かせるようにします。M6〜M16 の 11 段階で進めます。

- 最初は M6（土台とリリース 0.1.0）です。続く M7（モジュールの置き換えと自動接続）と M8（トランジスタ回路の照合）が、使える範囲を最も広げます。
- M14〜M16 は、アナログのブロック、デジタルの設計、混在のブロックを、1 段階に 1 種類ずつ FMI 3 の Co-Simulation 型の FMU にします。
- M6〜M9、M12、M14〜M16 はこのリポジトリだけで進められます。M10 と M11 は kirimaspice の API 追加、M13 は kirimasim の P5.6・P9・P11・P13 が前提です。
- どの機能も、解析解か別の実行との照合と、kirimasim・Icarus Verilog 13.0 の一致を完了の条件にします。FMU は、2 つのインポーター（FMU を読み込んで動かすツール）で同じ結果になることも条件にします。

## 現状の整理

kirimasim-ams は、kirimaspice の過渡解析セッションを VPI でつなぐブリッジで、本体は [`src/bridge.cpp`](../../src/bridge.cpp) の 611 行です。kirimaspice 側の開発計画でいう M3〜M5 を実装済みで、2026-12-05 に kirimasim 0.5.0 と Icarus Verilog 13.0 の両方で検証されています。

### いまできること

| 機能 | 使い方 | 検証結果（[README](../../README.ja.md) より） |
| --- | --- | --- |
| 1 ビットの論理 → アナログ節点 | ネットリストの `dac_bridge` | 3 ビット SAR ADC で全 8 コードが一致 |
| アナログ節点 → 1 ビットの論理 | ネットリストの `adc_bridge` | 正弦波の交差時刻が解析解から 1.1 ps 以内 |
| `real` → 独立 DC 電圧源 | `+ams_drive=<電圧源>:<変数>` | RC 応答の最大誤差 3.51 µV |
| 節点電圧 → `real` | `+ams_probe=<節点>:<変数>` と `+ams_delta` | FST の値が C API と、動作点と 10 個の確定時刻すべてで一致 |
| 双方向 GPIO | [`rtl/kirimasim_ams_gpio.sv`](../../rtl/kirimasim_ams_gpio.sv) | 立ち上がり 2,687,008 ps（解析解 2,687,006.74 ps） |

テストは [`tests/compare.py`](../../tests/compare.py) の 19 ケースと FST の読み戻しです。CI は、固定したリビジョン（kirimasim `0b725ee0`（`main` の 0.5.0）と kirimaspice `60c52d5`）で、Ubuntu 24.04 x86-64 と macOS 26 arm64 でビルドしてテストし、文書のリンクと、C と C++ のソースの整形（clang-format 23.1.5）も確かめます。Nightly が kirimasim と kirimaspice の最新 `main` を追います。

### いまの制約

次の制約は `src/bridge.cpp`、README、kirimaspice の C API（`transient.h`）を読んで確認しました。拡張計画はこの表の番号を参照します。

| # | 制約 | 根拠 |
| --- | --- | --- |
| 1 | 1 回の実行でつなげるのは、ネットリスト 1 つとスコープ 1 つ | `Bridge::instance()` が単一で、`+ams_netlist` と `+ams_scope` は 1 つずつ |
| 2 | つなげる信号は、スコープ直下の 1 ビットのオブジェクトだけ | `pin()` が `vpiSize != 1` を拒否する。`sar.sv` はベクタを `wire b2 = trial[2]` のように分解している |
| 3 | A/D の出力先は書き込み可能な変数（`reg`）に限る | `pin()` が `vpiReg` 以外を拒否する |
| 4 | 観測できるのは節点電圧だけ | C API は `branch_currents` を返すが、ブリッジは使っていない |
| 5 | 実数で駆動できるのは定数の独立電圧源だけで、変化は階段状 | `real` から電源を駆動する API は `kirimaspice_transient_drive_voltage` だけ。`kirimaspice_transient_drive` は D/A の入力を設定する |
| 6 | `+ams_delta` は全プローブ共通の絶対値 1 つ | メンバー `delta` が 1 個 |
| 7 | アナログは固定ステップで、1 ステップごとに HDL と同期する | README の実測は同期 262〜8,007 回、1 回あたり 5.8〜35.9 µs |
| 8 | 設定手段は plusarg だけ | 接続が増えるとコマンドラインが長くなる |
| 9 | 検証した回路は R・C・理想素子だけ | `tests/*.cir` にトランジスタもダイオードもない |
| 10 | インストール手順、バージョン番号、リリースタグがない | `CMakeLists.txt` に `install()` も `VERSION` もなく、リモートにタグがない |
| 11 | 対応 OS は Linux と macOS | README のバッジと CI の構成 |
| 12 | アナログの終了時刻に達すると、HDL の実行も終わる | `read_only()` が `.tran` の終了時刻で `vpi_control(vpiFinish, 0)` を呼ぶ |
| 13 | `+ams_` で始まる plusarg を打ち間違えても、エラーにならず無視される | `start()` は決まった 6 つの名前だけを調べ、ほかは読み飛ばす |
| 14 | 2026-12-05 に解消：`+ams_delta` は SPICE の倍率の接尾辞（`250m` など）を受け付けなかった | `std::stod` で読み、数の後ろに文字が残るとエラーにしていた。いまは M6 の作業 7 で、kirimaspice の倍率の決まりで読む |
| 15 | ブリッジのエラーでも、ホストの終了コードが 0 になることがある | kirimasim は `vpiFinish` を `$finish` と同じ規則で扱い（VPI の取り決め）、`$finish` はコード 0 で終わる（CLI 仕様の 5 節）。テストは終了コードでなく、ログの診断メッセージで判定している |
| 16 | ブロックを動かせるのは、VPI を通した HDL のホストだけ。FMU を読み込むツールからは使えない | プラグインの入口は `vlog_startup_routines` だけで、FMI のインターフェースがない |
| 17 | チャタリングする A/D の出力を知らせない | ブリッジはセッションが報告する A/D の変化をすべて書き、数えるのは遅れた書き込み（`late`）だけ。ヒステリシスのない比較器の入力がしきい値にとどまると、出力が点ごとに変わっても何も知らせない |

## 拡張の方針

拡張の目標は、実際の混在回路を、テストベンチを書き換えずにつなぎ、速く回し、原因を追えるようにすることです。M6〜M16 の 11 のマイルストーンで進めます。

### 目標

- 接続：TOML に全体の設定を書くだけで、SV のモジュールを SPICE のサブサーキットに置き換え、ポートを自動でつなぐ。信号ごとの宣言は書かない。複数のアナログブロックを 1 回の実行で動かす（制約 1〜3、8）。
- 回路：トランジスタを含む回路を動かし、結果を別の実行と照合する（制約 9）。
- 量：電流、差動電圧、しきい値の交差を HDL から扱う（制約 4〜6）。
- 速さ：同期の回数を減らす。目標値は測ってから置く（制約 7）。
- 運用：インストールでき、版があり、誤った使い方と失敗を確実に知らせ、回帰テストとデバッグの道具につながる（制約 10、12〜15、17）。
- ほかのツール：アナログのブロック、デジタルの設計、混在のブロックを、FMI 3 の Co-Simulation 型の FMU を読み込めるツールなら、どれからでも動かせる（制約 16）。

### 守る原則

これまでの設計と検証のやり方を、拡張でも変えません。

1. 両方のシミュレータを知るのはブリッジだけ。kirimasim と kirimaspice は互いに依存しない。
2. デジタル側は時間を戻らない。戻るのはアナログ側で、最後に確定した点まで。
3. 結果は入力だけで決まる。スレッドは 1 つで、実時間を使わない。
4. 機能ごとに、解析解か別の実行と照合するテストを持つ。kirimasim と Icarus Verilog 13.0 の観測は 1 目盛りまで一致させる。
5. ホストの VPI の挙動は、使う前に小さなプローブで確かめる。足りなければ kirimasim に Issue を立てる。
6. 性能は測ってから目標を置く。実測値には環境と版を添える。
7. GPL・LGPL のコードは取り込まない。Icarus Verilog と ngspice は外部のツールとして実行するだけにする。M14 から CI で 3 つ目のインポーターとして動かす予定の OMSimulator（AGPL-3.0 か OSMC-PL 1.8）も同じ扱いにする（E18）。FMU には、kirimaspice がリンクする共有ライブラリを、LGPL のものも含めて手を加えずに、ライセンス文書と一緒に入れる。Icarus Verilog は FMU に入れない（E16）。
8. 利用者が書くのは全体の設定だけにする。自動で決めた接続は、実行の前に両方向で突き合わせ、読める形で残す。

### やらないこと

- Verilog-AMS の言語、HDL で書くアナログの振る舞い、ディシプリンによるコネクトモジュールの自動挿入。境界素子は、ディシプリンではなく、TOML の規則とポートの向きで入れる（M7）。
- VHDL と商用シミュレータ。
- ソケットでつなぐ 2 プロセス構成と、kirimaspice が kirimasim を抱える構成。VPI のプロセス内ブリッジを続ける。M15 と M16 の FMU は、HDL のホストをインポーターの子プロセスとして動かす。それでも kirimasim と kirimaspice が出会うのは、そのプロセスの中のブリッジだけである。
- アナログブロックどうしを回路として直接つなぐこと。ブロック間のやり取りは HDL の信号を通す。
- FMI の Model Exchange、Scheduled Execution、クロック、FMI 2、FMI の階層化規格（FMI-LS-BUS、FMI-LS-XCP、FMI-LS-STRUCT など）、FMU を HDL の実行に読み込むこと（E12、E13）。
  - FMI-LS-STRUCT は、表の形をしたパラメータを FMU から見せることになったら見直す。たとえば、kirimaspice に表で特性を与える素子が入ったときや、M10 のパラメータの上書きを、インポーターが調整できる FMU のパラメータにするときである。1.0.0（2026-11-24）が定めているのは、サンプリングしたマップ（ルックアップテーブル）だけである。

## ロードマップ

M6〜M9、M12、M14〜M16 はこのリポジトリだけで進められます。M10・M11 は kirimaspice の API 追加が、M13 は kirimasim のフェーズ完了が先に要ります。着手は M6 からです。M6 の後は M7 と M8 を、M7 の後は M14 と M15 を並行できます。

```mermaid
flowchart TB
  subgraph bridge["ブリッジだけで進められる"]
    M6["M6 土台と 0.1.0"] --> M7["M7 置き換えと自動接続"]
    M7 --> M9["M9 複数ブロック"]
    M6 --> M8["M8 記録・再生"]
    M7 --> M12["M12 デバッグ出力"]
    M7 --> M14["M14 アナログの FMU"]
    M7 --> M15["M15 デジタルの FMU"]
    M14 --> M16["M16 混在の FMU"]
    M15 --> M16
  end
  subgraph spice["kirimaspice の API 追加が先"]
    M10["M10 実数と事象"]
    M11["M11 同期の削減"]
  end
  subgraph sim["kirimasim のフェーズ完了が先"]
    M13["M13 kirimasim の新機能との連携"]
  end
  M7 --> M10
  M8 --> M11
```

矢印は「先に終わっている必要がある」関係を表します。下の 2 段は他のリポジトリの作業を待ちます。

| | マイルストーン | 内容 | 解消する制約 | 前提 | 規模 |
| --- | --- | --- | --- | --- | --- |
| M6 | 土台とリリース 0.1.0 | ブリッジを複数生成できる構造に分け、インストールと版を整える。plusarg の打ち間違いと `+ams_delta` の倍率を直し、エラー時の終了コードを調べる | 10、13、14 | なし | M |
| M7 | モジュールの置き換えと自動接続 | TOML の全体設定だけで SV のモジュールを SPICE のサブサーキットに置き換え、ポートを自動でつなぐ。電流・差動プローブ、量ごとのしきい値、終了時の動作 | 2、3、4、6、8、12 | M6 | L |
| M8 | 記録・再生とトランジスタ回路 | D/A の変化を記録し、単体の kirimaspice と ngspice-47 で再生して照合する | 9 | M6 | L |
| M9 | 複数のアナログブロック | 複数のモジュールと、同じモジュールの複数のインスタンスを、インスタンスごとのセッションで動かす | 1 | M7 | M |
| M10 | 実数接続とアナログ事象 | 電流源の駆動、傾き付きの駆動、任意節点の交差イベント、パラメータの上書き | 5 | M7、kirimaspice の API 追加 | L |
| M11 | 同期の削減 | 内訳の計測、複数ステップの先読み、可変刻み、A/D の交差の速い探索 | 7 | M8、可変刻みは kirimaspice のセッション対応、交差の探索は kirimaspice の変更 | L |
| M12 | デバッグと回帰への出力 | 同期の記録、統計の JSON、失敗の終了コード、チャタリングする A/D の警告 | 15、17 | M7 | M |
| M13 | kirimasim の新機能との連携 | cocotb との同居、P9 の一時停止、P11 の保存と復元、P13 の波形表示 | 3（手動の接続） | kirimasim の P5.6・P9・P11・P13 | L |
| M14 | アナログの FMU（FMI 3） | M7 で置き換えたモジュールを、サブサーキットを kirimaspice でプロセス内で動かす FMI 3 の Co-Simulation 型 FMU にする。3 種類の FMU に共通の部分（変数の規則、`modelDescription.xml`、パッケージ化、2 つのインポーターでのテスト）を作る | 16（アナログのブロック） | M7 | L |
| M15 | デジタルの FMU（FMI 3） | SystemVerilog の設計を、kirimasim を VPI プラグイン付きの子プロセスで動かす FMU にする | 16（デジタルの設計） | M7 | L |
| M16 | 混在の FMU（FMI 3） | モジュールを置き換えた設計を、kirimasim・ブリッジ・kirimaspice を動かす 1 つの FMU にする。中の D/A と A/D はブリッジの時刻の精度を保つ | 16 | M14、M15 | M |

規模は S が 1 日以内、M が数日、L が 1 週間以上です。kirimaspice の TODO と同じ目盛りの見積もりで、測った値ではありません。制約 11（対応 OS）は、どのマイルストーンにも入れていません。FMU も同じ 2 つのプラットフォーム向けに作ります（E17）。

## 各マイルストーンの詳細

各マイルストーンは、作業と完了の条件を組にしています。完了の条件は M1〜M5 と同じく、解析解か別の実行との照合で書きます。

### M6・土台とリリース 0.1.0

機能を足す前に、ブリッジを複数生成できる構造にし、版を指定して入れられるようにします。分割では動作を変えません。分割の後で、利用者がつまずきやすい動作を直し、それから v0.1.0 にします。

作業：

1. `src/bridge.cpp` を、設定の読み込み、信号の結び付け、同期の手順、VPI の呼び出しに分ける。`Bridge::instance()` の単一インスタンスをやめ、ブリッジをオブジェクトとして複数持てるようにする。
2. 同期の手順を、VPI を偽物に差し替えて単体でテストできるようにする。対象は巻き戻し、時刻 0 の反復、目盛りへの切り上げ。単体テストは ASan と UBSan 付きでも実行する。
3. CMake に `install()` とバージョンを足す。インストールするのはプラグイン、`rtl/`、文書。
4. 版を表示する plusarg `+ams_version` を足す。
5. CHANGELOG と同期の設計ノートを置く。利用者向けの例を `tests/` から `examples/` に分ける。
6. `+ams_` で始まる未知の plusarg をエラーにする（制約 13）。メッセージには、いちばん近い正しい名前を候補として出す。`+ams_` で始まる plusarg はブリッジが予約していると、リファレンスマニュアルと CHANGELOG に書く。
7. `+ams_delta` の値を、kirimaspice の倍率の決まり（[NETLIST_CONVENTIONS の 1](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.ja.md#1-倍率の接尾辞)）と同じ規則で読む（制約 14）。`250m` は 0.25、`1meg` は 10<sup>6</sup> で、倍率の後ろの文字は無視するので `250mV` も 0.25 になる。kirimaspice の C API には数を読む関数がないので、ブリッジに同じ規則を実装し、NETLIST_CONVENTIONS の例をそのままテストにする。M7 の設定ファイルの数も、同じ関数で読む。2026-12-05 に実装済み：`tests/compare.py` の `+ams_delta` の検査が、その例を両ホストで動かす。
8. ブリッジのエラーのあとの終了コードを、VPI プローブで両ホストについて調べる（制約 15）。`vpi_control(vpiFinish, 1)` のあとのコードを記録し、0 以外にできる方法がホストにあれば、ブリッジのエラーで使う。kirimasim では `vpi_control(vpiStop)` が `--stop` に従うので、`--stop=error` と組み合わせる方法も調べる。Icarus Verilog の `vvp` は `$stop` で対話モードに入るので、`vpiStop` は使わない。kirimasim 側の対応が要るものは M12 で取り決める。
9. 6〜8 に合わせて、リファレンスマニュアル、ユーザーマニュアル、FAQ を直す。
10. v0.1.0 のタグを打ち、検証に使った kirimasim と kirimaspice のリビジョンをリリースノートに書く。

完了の条件：

- 既存の 19 ケースと FST のテストが、分割の前後で同じ遷移時刻と同じ double の値を出す。
- 単体テストが、ホストなしで巻き戻しと時刻 0 の反復を通る。
- `cmake --install` した先のプラグインだけで README の例が動く。
- `+ams_prob=cap:cap` のような打ち間違いが、両ホストで、正しい名前の候補を示すエラーになる。
- `+ams_delta=250m` と `+ams_delta=250mV` が、`+ams_delta=0.25` と同じプローブの値を両ホストで出す。数で始まらない値は、今と同じくエラーになる。
- 両ホストについて、ブリッジのエラーのあとの終了コードと、0 以外にする方法の有無が README に書いてある。

### M7・モジュールの置き換えと自動接続

利用者が TOML に全体の設定を書くだけで、SystemVerilog のモジュールを SPICE のサブサーキットに置き換え、ポートを自動でつなぎます。信号ごとの宣言は書きません。自動で決める処理は生成ツールに集め、実行時のブリッジは今の仕組み（スコープの中の名前の照合）をそのまま使います。生成したファイルがそのまま解決した接続の一覧になるので、中身を読んで確かめられます。

```mermaid
flowchart LR
  T["ams.toml<br/>全体の設定"] --> G["生成ツール"]
  S["元の SV モジュール<br/>（ポートだけ読む）"] --> G
  N["利用者のネットリスト<br/>（サブサーキット）"] --> G
  G --> SH["殻の SV モジュール"]
  G --> W["包みのネットリスト"]
  SH --> H["ホスト<br/>kirimasim・Icarus"]
  W --> B["ブリッジ"]
  T --> B
  B <--> H
```

利用者は、元のモジュールのファイルの代わりに殻をホストに渡し、`+ams_config=ams.toml` を付けて実行します。生成をビルドの手順に入れれば、毎回自動で作り直せます。

作業：

1. TOML の設定ファイルと `+ams_config=<ファイル>` を足す（E2）。書くのは全体の設定だけで、元のモジュールの読み方、置き換えるモジュール、ネットリストとサブサーキット、電源、境界素子の規則、記録する量、終了時の動作。既存の plusarg と、ネットリストに `A` 素子を書く手動の接続は残し（E11）、同じ項目を両方で指定したらエラーにする。
2. 生成ツール（`tools/kirimasim-ams-gen`）を足す。TOML、元の SV モジュール、サブサーキットを読み、殻の SV モジュールと包みのネットリストを書く。元のモジュールのポートは pyslang で読む（E8）。
3. 殻を生成する。殻は元のモジュールと同じ名前、パラメータ、ポートを持ち、中身だけを自動で作る：入力ポートのビットごとの `wire`（D/A の入力）、出力ポートのビットごとの `reg` と継続代入（A/D の出力）、記録用の `real`、インスタンスを見つけるための目印の変数。生成する名前には予約した接頭辞を付ける。殻の変数（目印と記録用の `real`）にはすべて初期値を付け、`real` の入力ポートは `input var real` で宣言する。Icarus Verilog は初期値も参照もない変数を消し、`var` のない `input real` を下のモジュールへ渡せないためである（[確認の記録](m7-shell-probe.ja.md)）。
4. 包みのネットリストを生成する。利用者のネットリストを `.include` してサブサーキットを置き、ポートごとの `A` 素子と `.model`、電源の電圧源、`real` ポート用の電圧源を足す。利用者のサブサーキットには `A` 素子を書かない。特定のポートだけ境界素子の規則を変えるときは、`[connect.ports.<ポート>]` に上書きを書ける（任意）。
5. ポートとピンを対応させる。名前で対応させ（大文字小文字を区別しない）、ベクタはビットごとのピン名の規則（E9）で展開する。ポートの向きで境界素子を選ぶ。
    - `input` → D/A
    - `output` → A/D
    - `input real` → ピンを駆動する独立電圧源
    - `output real` → ピンの電圧のプローブ
    - `inout` → TOML で、出力イネーブルに使う入力ポートの名前を書いたときだけ、GPIO ヘルパーと同じ形でつなぐ

    どのポートにも対応しないピンは、TOML の電源にあればその電圧につなぎ、なければエラーにする。
6. ブリッジが、デザインの中から目印の変数を持つインスタンスを探し、それをスコープにして今の仕組みでつなぐ。探すのに使う VPI の操作（モジュールの反復と、変数の列挙）は、ブリッジがすでに両ホストで使っている。M7 で置き換えるインスタンスは 1 つで、2 つ以上見つかったらエラーにする（複数は M9）。
7. 記録する量を `[record]` に書く。節点の電圧 `v(n)`、全節点 `v(*)`、差動 `v(a,b)`、電圧源の電流 `i(V)` と、量ごとの `delta`（絶対値か相対値）。殻にそれぞれの `real` を作り、ホストの波形ファイルに入れる。電流は C API の `branch_currents` を使う。
8. 終了時の動作を `[run]` で選べるようにする（E3）。今の動作（HDL も終える）か、最後の値を保って HDL を続けるか。
9. 突き合わせと一覧。生成ツールは、ポートとピンの名前・向き・幅を両方向で突き合わせ、合わないものを全部一覧にしてから止まる。解決した対応表を殻の先頭のコメントに書く。殻と包みのネットリストには生成元のファイルの内容のハッシュを埋め込み、ブリッジは実行時にそれを今のファイルと比べて、古ければ生成し直すよう求めるエラーにする。
10. ユーザーマニュアルとリファレンスマニュアルに、TOML の書式と生成ツールの使い方を書く。

設定ファイルの書式の案です。

```toml
# ams.toml（書式は案）
[sv]                          # 生成ツールが元のモジュールを読むための設定
files   = ["rtl/sar_adc.sv"]
include = ["rtl/include"]

[analog.sar_adc]              # 置き換える SV モジュール
netlist = "spice/sar_adc.cir" # 利用者のネットリスト（A 素子は書かない）
subckt  = "sar_adc"
supply  = { vdd = 1.8, vss = 0.0 }
inout   = { pad = "pad_oe" }  # inout ポートと、その出力イネーブルの入力ポート

[connect]                     # 自動で入れる D/A・A/D の規則
out_low  = 0.0
out_high = 1.8
in_low   = 0.54
in_high  = 1.26
t_rise   = 100e-12
t_fall   = 100e-12

[record]
quantities = ["v(vin)", "v(vin,dac_out)", "i(vdd)"]
delta      = 1e-3

[run]
stop = "hold"                 # 既定は "finish"
```

生成する殻の案です。元のモジュールが `module sar_adc(input wire [2:0] trial, output wire above);` のとき、次のようになります。

```systemverilog
// 生成した殻（書式は案）
module sar_adc(input wire [2:0] trial, output wire above);
  reg ams__cell = 0;                 // ブリッジが探す目印
  wire ams__trial_2 = trial[2];      // D/A の入力（ビットごと）
  wire ams__trial_1 = trial[1];
  wire ams__trial_0 = trial[0];
  reg  ams__above;                   // A/D の出力
  assign above = ams__above;
  real ams__v_vin = 0.0;             // [record] の記録用（初期値が要る）
endmodule
```

完了の条件：

- 今の `tests/sar.cir` から `A` 素子を除いたサブサーキットと TOML だけで、階層の下に置いた SAR ADC のモジュールが、同じコード 0〜7 を両ホストで出す。
- RC 発振器のモジュールを 2 階層下のインスタンスで置き換えても、今と同じ周期を出す。
- `input real` と `output real` のポートで、今の `real_drive` と同じ RC の応答が出る。
- `inout` のポートで、今の `gpio` と同じ解放時刻 2,687,008 ps が出る。
- 電流のプローブが V/R と、差動のプローブが 2 本の電圧の差と一致し、`[record]` の値が同じ時刻の C API の値と一致する（既存の FST テストと同じ方法）。
- 続行の設定で、アナログの終了後も HDL が `$finish` まで進み、プローブは最後の値を保つ。
- 名前・向き・幅のずれ、TOML と plusarg の二重指定、古い生成物が、それぞれ一覧付きのエラーになる。
- すべて kirimasim と Icarus Verilog 13.0 で同じ観測になる。

### M8・記録・再生とトランジスタ回路

トランジスタを含む回路には解析解がないので、照合の方法を先に作ります。協調実行で D/A に入った変化を記録し、同じ変化を電源として与えた単体のアナログ実行と波形を比べます。

作業：

1. `+ams_record=<ファイル>` を足す。確定した D/A の変化と実数の駆動を、時刻付きで PWL 電源のネットリスト断片に書き出す。Z の区間の表し方は設計時に決める。
2. ブリッジ素子を記録した電源に置き換えて、再生用のネットリストを作るスクリプトを足す。
3. kirimaspice が対応する MOSFET モデルで回路例を 3 つ足す。CMOS インバータ、デジタルのイネーブルで止まるリングオシレータ、トランジスタの比較器を使う SAR ADC。
4. 求解に失敗したときの診断を整える。時刻、節点、直前の D/A の変化を出す。

完了の条件：

- 既存の RC 回路（`real_drive`、`gpio`）で、記録を再生した単体実行が協調実行のプローブと一致する。許容差は測ってから決め、根拠をテストに書く。
- トランジスタ回路 3 例で、A/D の遷移時刻が両ホストで 1 目盛りまで一致する。
- 同じ 3 例を ngspice-47 で再生し、遷移時刻と電圧の差を記録する。合否の幅は記録の後で決める。
- 収束しない回路が、時刻と節点を示すエラーで終わる。

### M9・複数のアナログブロック

置き換えるモジュールとそのインスタンスを、1 回の実行でいくつでも動かせるようにします。kirimaspice のセッションは互いに状態を共有しないので（計画の M1 の完了条件）、ブリッジ側の作業だけで済みます。

作業：

1. TOML に複数の `[analog.<モジュール>]` を書けるようにする。
2. 同じモジュールの複数のインスタンス（ADC の 8 チャネルなど）を動かす。インスタンスごとにセッション、歩調合わせのコールバック、統計を持つ（E10）。
3. 時刻 0 の反復を全インスタンスまとめて行う。あるインスタンスの A/D が別のインスタンスの D/A を変えるためで、上限の 64 回は全体で数える。
4. 同じ時刻に複数のインスタンスが確定するときの処理順を、インスタンスの階層名の順に固定して文書にする。モジュールを反復する順はホストによって違う（[確認の記録](m7-shell-probe.ja.md)）。
5. `+ams_stats` と診断メッセージに、インスタンスの階層名を付ける。

完了の条件：

- 周期の違う RC 発振器 2 個を 1 回で動かし、それぞれの遷移時刻が単独実行と同じになる。
- 同じモジュールの 2 つのインスタンスが、別々の入力に別々の応答を出す。
- インスタンス A の A/D 出力が HDL を通ってインスタンス B の D/A に入る構成が、解析解と一致する。
- 1 つのインスタンスの失敗が、階層名付きの診断で全体を止める。

### M10・実数接続とアナログ事象

M10 は kirimaspice の C API に関数を足してもらう必要があります。機能ごとに kirimaspice へ Issue を立て、API が入ってからブリッジ側を実装します。

| ブリッジの機能 | kirimaspice に求める API | 完了の条件 |
| --- | --- | --- |
| 独立電流源を `real` で駆動する | 電流源の値の設定（`drive_voltage` の電流版） | 定電流で充電するコンデンサの電圧が I·t/C と一致する |
| 傾き付きで駆動する（階段でなく、指定時間で直線的に変える） | 目標値と遷移時間を渡す駆動。両端をブレークポイントにする | 傾き付きで駆動した RC が解析解と一致する |
| 任意の節点の交差イベントを HDL に通知する | 交差の監視の登録と、位置を求めた交差時刻の読み出し | 正弦波の交差時刻が、`adc_bridge` を使う既存テストと同じ値になる |
| `.param` を設定ファイルから上書きする | セッション開始時のパラメータ指定 | R を上書きした RC の時定数が解析値どおりに変わる |

API を待たずに進められる作業が 1 つあります。システム関数 `$ams_v("節点")` と `$ams_i("電源")` を足し、プローブ変数を宣言せずに、確定済みの値を式やアサーションの中で読めるようにします。完了の条件は、同じ時刻のプローブ変数と同じ値を両ホストで返すことです。

### M11・同期の削減

まず内訳を測り、効く順に手を入れます。README の実測では、同じ RC 発振器で同期 1 回あたりのコールバック時間が kirimasim 24.6 µs、Icarus 5.8 µs と約 4 倍違います。アナログの求解は共通なので、差は VPI の呼び出し側にあると見ていますが、これは推測で、まだ測っていません。

作業：

1. `+ams_stats` に内訳を足す。アナログの求解、VPI の読み書き、コールバックの登録と取り消しを分けて数える。この作業は M6 の直後に前倒しできる。
2. ベンチマーク回路を決める。M8 のトランジスタ回路と、同期が 10 万回を超える長い実行を入れ、環境と版を添えて記録する。
3. kirimasim 側で遅い VPI 呼び出しが見つかれば、再現手順を付けて kirimasim に Issue を立てる。
4. 複数ステップの先読みを入れる。A/D の交差、プローブのしきい値超え、終了時刻のどれかが起きる点までアナログを仮に進め、その点にだけ歩調合わせのコールバックを置く。先読みの上限ステップ数は設定で変えられるようにする。
5. kirimaspice のライブラリにある可変刻みを、セッション API で使えるようにしてもらう。ブリッジは誤差で決まる点を受け取るだけにする。
6. A/D の交差の探索が大きな割合を占めると内訳で分かったら、二分法の代わりに、補間を使うはさみ込みの方法（はさみうち法のイリノイ変形など）で探すよう kirimaspice に頼む。二分法は中点ごとに、アナログのステップの始めから回路全体を解き直すので、刻み 4 ns、`cross_tol` 0.1 ps では、交差 1 回に ⌈log₂(4 ns / 0.1 ps)⌉ = 16 回解き、最後の中点が交差より前なら、もう 1 回解く。これはコードから数えた値で、測ってはいない。はさみ込みは保つので結果は `cross_tol` の中に残るが、見つかる時刻はその中で動き、double の値が変わり得る。

先読みには条件があります。`delta` を指定していないプローブは毎点で書くので、先読みが効きません。また、D/A が途中で変わると解き直す区間が長くなります。

完了の条件：

- 内訳の計測結果が文書にあり、目標値はその後で置く。
- 先読みを有効にしても、全テストのデジタル遷移と、書き込まれたプローブの値が変わらない。遅れた書き込み（`late`）は 0 のまま。
- 同期の回数と実行時間の変化を、ベンチマーク回路ごとに記録する。
- 交差の探索を変えたときは、全ケースの A/D の遷移時刻が変わらないか、変わったものは理由とともに記録してある。交差 1 回あたりの解く回数を、変更の前後で記録してある。

### M12・デバッグと回帰への出力

失敗した実行の原因を追う手段と、kirimasim-regress に結果を渡す手段を足します。プローブの自動生成は、M7 の `[record]` と殻に含めました。

作業：

1. 同期の記録 `+ams_trace=<ファイル>` を足す。確定、巻き戻し、A/D の通知を 1 行ずつ書く。
2. 統計を JSON でも出す。kirimasim-regress が集計できる形にする。
3. 失敗を確実に伝える（制約 15）。kirimasim は `vpiFinish` による終了をコード 0 で終える。プラグインが失敗を伝えてコード 1 で終わらせる方法を、P5.6 の VPI の提案として kirimasim に出し、`--result` の結果ファイルにも載るようにする。Icarus Verilog での方法は、M6 で調べた結果から決める。
4. チャタリングする A/D を警告する（制約 17、E19）。1 つの A/D の出力が連続する N 個の確定点で変わったら、素子、節点、しきい値を挙げて警告し、ヒステリシス（`in_low` を `in_high` より大きくする）を勧める。警告の数を `+ams_stats` に出す。
5. 利用者向けの文書（[ユーザーマニュアル](../USER_MANUAL.ja.md)、[リファレンスマニュアル](../REFERENCE_MANUAL.ja.md)、[FAQ](../FAQ.ja.md)）に、新しい出力の形式と診断メッセージを足す。

完了の条件：

- 同じ回路の同期の記録が、kirimasim と Icarus で行単位に一致する。違う行があれば根拠を書く。
- ブリッジのエラーで終わった実行が、kirimasim-regress で失敗として数えられる。
- 入力が刻みごとにしきい値を横切る、ヒステリシスのない比較器では、両ホストが同じ目盛りで警告する。ヒステリシスがあれば警告せず、既存のケースもどれも警告しない。

### M13・kirimasim の新機能との連携

kirimasim 側のフェーズが入った時点で、対応する項目に着手します。2026-12-05 の kirimasim の README では、P9 と P11 は提案中で未承認、P13 は承認済みで未着手です。

| 項目 | 待つもの | ブリッジの作業 | 完了の条件 |
| --- | --- | --- | --- |
| cocotb との同居 | なし。kirimasim は cocotb 2.1.0 で検証済み | cocotb のテストとブリッジを同時に読み込む例とテスト | Python から D/A 側の信号を動かし、プローブの `real` が解析解と一致する |
| ネットへの A/D 書き込み | P5.6（ネットの部分・遅延付きの書き込み） | 手動の接続で、A/D の出力先にネットを許す（制約 3。M7 の殻を使えば要らない） | `reg` を介さずネットに返す回路が、今と同じ遷移時刻を出す |
| 一時停止と再開 | P9 | 一時停止中はアナログ側を進めない。プローブを名前で読めることを確かめる | 途中で止めて再開した実行が、止めない実行と同じ観測になる |
| 保存と復元 | P11 M5 と、kirimaspice のセッション状態の保存 API | VPI の保存・再開コールバックでセッションの状態を保存し復元する | 復元後の実行が、通しの実行と同じ遷移時刻と電圧を出す |
| 波形表示 | P13 | 失敗したケースを、関係するプローブを並べて Surfer で開く手順 | デジタルの遷移とアナログのプローブを 1 画面で開ける |

### M14〜M16 に共通の FMU の作り

M14〜M16 では、3 種類のブロックを FMI 3 の FMU（Functional Mock-up Unit）にします。こうすると、HDL のシミュレータだけでなく、FMU を読み込むツール（インポーター）からも動かせます。従う版は FMI 3 の最新リリースの 3.0.2（2024-11-27）で、保守リリースが出たらそれにも従います（E12）。

FMU はすべて Co-Simulation 型にします（E13）。kirimaspice は自分で時間積分をし、HDL はイベント駆動なので、どちらも Model Exchange 型には合いません。

| FMU | 動かすもの | 変数の元 | プロセス | マイルストーン |
| --- | --- | --- | --- | --- |
| アナログ | kirimaspice（FMU のライブラリから） | M7 で置き換えたモジュールのポートと `[record]` の量 | インポーターのプロセス | M14 |
| デジタル | kirimasim（このリポジトリの VPI プラグイン付き） | 設計のトップモジュールのポート | 子プロセス | M15 |
| 混在 | kirimasim（同じプラグイン、ブリッジ、kirimaspice 付き） | トップモジュールのポート。中のモジュールは M7 と同じく置き換える | 子プロセス | M16 |

次の部分は 3 種類で共通です。M14 で作り、M15 と M16 で使い回します。

1. TOML の `[fmu]` 節と、`modelDescription.xml` と FMU のアーカイブを書く生成ツールのコマンド。
2. ポートを FMU の変数にする規則。生成ツールは、解決した対応表を FMU の文書に書く。

    | ポート | FMU の変数 | 向き（causality） |
    | --- | --- | --- |
    | 1 ビットの `input`・`output` | `Boolean`（E14） | 入力・出力 |
    | 64 ビットまでのベクタの `input`・`output` | 幅と符号の合う整数型（E14） | 入力・出力 |
    | `input real`・`output real` | `Float64` | 入力・出力 |
    | `[record]` の量 | `Float64` | 出力 |
    | `inout`（アナログの FMU だけ） | 駆動する値の `Boolean` 入力と、読み取った値の `Boolean` 出力。M7 と同じく、TOML に名前を書いた入力ポートで駆動を有効にする | 入力と出力 |

    FMI の変数の向きは 1 つなので、M15 と M16 でトップモジュールに `inout` ポートがあれば、生成のときにエラーにする。
3. `modelDescription.xml` で宣言する能力：

    | `<CoSimulation>` の属性 | 値 | 理由 |
    | --- | --- | --- |
    | `canHandleVariableCommunicationStepSize` | `true` | インポーターが、自分のイベントの時刻に通信点を置ける |
    | `mightReturnEarlyFromDoStep` | `true` | ステップの途中で出力が変わったら、その時刻で知らせる（早期リターン、early return） |
    | `hasEventMode` | `true` | インポーターが、その変化を同じ時刻にイベントモード（Event Mode）で処理できる |
    | `canGetAndSetFMUState` | `false` | 状態の保存が要る。アナログ側は kirimaspice の API、デジタル側は kirimasim の P11 で、M13 の保存と復元と同じものを待つ |
    | `canBeInstantiatedOnlyOncePerProcess` | `false` | インスタンスごとに、セッションか子プロセスを別に持つ |
    | `needsExecutionTool` | `false` | FMU が kirimasim と、必要なライブラリを持つ（E16） |

4. アーカイブに入れるもの：
    - `modelDescription.xml`
    - `x86_64-linux` と `aarch64-darwin` のバイナリ（E17）
    - `resources/` に、ネットリスト、生成したファイル、設計のソース、TOML
    - `documentation/licenses/` に、kirimasim-ams、kirimaspice、kirimasim と、同梱するすべてのライブラリのライセンス文書。FMI 3 がそのために決めているディレクトリである。
5. kirimaspice、kirimasim、ブリッジの診断メッセージは、`logMessage` でインポーターに渡す。失敗したら、診断メッセージをログに出して `fmi3Error` を返す。
6. テストでは、どの FMU も、独立した 2 つのインポーター FMPy と fmusim（どちらも BSD-2-Clause）で動かす。早期リターンとイベントモードは、それぞれ有効と無効の両方で試す。ブリッジで 2 つの HDL のホストを一致させるのと同じく、2 つのインポーターの結果を一致させる。`modelDescription.xml` は FMI 3.0.2 の XML スキーマで検査する。OpenModelica の OMSimulator でも、3 つ目のインポーターとして同じ場合を動かす。ただし、OpenModelica は FMI 3.0.2 への対応を試験的としているので、結果は記録するだけにして、合否には使わない（E18）。

### M14・アナログの FMU

M7 で置き換えたモジュールを FMU にします。モジュールのサブサーキットは、FMU 自身のライブラリが kirimaspice で動かします。HDL のホストはありません。インポーターが D/A の入力と実数の駆動を与え、A/D の出力と記録する量を読みます。時刻は目盛りに丸めず、そのまま扱います。

作業：

1. 上に挙げた共通の部分を作る。
2. FMI 3 の Co-Simulation の関数を、kirimaspice のセッション API（`transient.h`）の上に実装する。
    - `fmi3ExitInitializationMode` は、`kirimaspice_transient_begin_file_configured` でセッションを始める。初期化モード（Initialization Mode）で設定された入力を渡し、動作点がそれを使うようにする。
    - `fmi3DoStep` は、まず通信点で設定された入力を `drive` と `drive_voltage` で与える。そのあと、ステップの終わりまで `advance` と `commit` を繰り返す。
3. A/D の変化を、それぞれの時刻で知らせる。変化が効くのは交差時刻に伝達遅延を足した時刻で、後のステップに入ることもある。
    - いちばん早い未処理の変化より先には進まない。ステップがその時刻を越えたら、巻き戻してその時刻まで進め、確定する。そのあと、その時刻を `lastSuccessfulTime` にして早期リターンする。
    - インポーターが早期リターンを許さないときは、ステップの終わりまで進め、変化はそこで出す。変化の時刻がずれたことをログに書く。
4. `.tran` の終了時刻を越えるステップは、`terminateSimulation` で終える。`[run] stop = "hold"` のときは、代わりに最後の値を保つ（E3）。
5. `fmi3Reset` はセッションを終え、インスタンス生成の直後の状態に戻す。
6. ライブラリを `libkirimaspice_c` とリンクする。FMU には、それと SuiteSparse の共有ライブラリを `binaries/<プラットフォーム>/` に入れ、`$ORIGIN` か `@loader_path` で見つかるようにする（E16）。
7. FMU の作り方と使い方、変数の規則を、ユーザーマニュアルとリファレンスマニュアルに書く。
8. OMSimulator を 3 つ目のインポーターとして CI に足す（E18）。pip では入れず、版を固定したアーカイブを証明書の検証を有効にして取ってきて、SHA-256 を確かめてキャッシュする。秘密情報を持たない別のジョブで同じ場合を動かし、結果と FMPy・fmusim との違いを記録する。ビルドは失敗させない。

完了の条件：

- FMU の `modelDescription.xml` が FMI 3.0.2 のスキーマに合格し、FMU が両方の CI のプラットフォームで FMPy と fmusim の両方で動く。
- `Float64` の入力を階段状に変えると、今の `real_drive` と同じ RC の応答が、そのテストの許容差の中で出る。
- 早期リターンで知らせる正弦波の交差時刻が、今の `adc_bridge` のテストの許容差の中で解析解と一致する。
- 同じ D/A の変化を、インポーターが与えても、HDL の実行の中でブリッジが与えても、同じ時刻に同じ節点電圧になる。
- FMPy と fmusim が、早期リターンとイベントモードのそれぞれ有効・無効で、同じ時刻に同じ出力を出す。早期リターンが有効なら、A/D の変化はすべてそれぞれの時刻で知らされる。
- 1 つのインポーターのプロセスの中の 2 つのインスタンスが、別々の入力に別々の応答を出す。
- SuiteSparse を入れていない CI のランナーで FMU が動く。
- 同じ場合の OMSimulator の結果が、FMPy・fmusim と一致してもしなくても、版と一緒に記録される。Linux で記録し、macOS では固定した版のアーカイブが出てから記録する（E18）。

### M15・デジタルの FMU

SystemVerilog の設計を、kirimasim で動かす FMU にします。kirimasim は実行ファイルで、組み込み用のライブラリはまだありません。ライブラリの書き出しは kirimasim の P6 にあり、その仕様は見出しだけです。

そこで、FMU のライブラリは、このリポジトリの VPI プラグインを付けて kirimasim を子プロセスとして起動し、パイプで要求をやり取りします（E15）。子プロセスは要求に 1 つずつ答えるので、結果は入力だけで決まるという原則 3 は保たれます。

作業：

1. ホストの挙動に頼る前に、次の 2 点を VPI プローブで両ホストについて確かめる（原則 5）。
    - コールバックの中で、要求を待って止まっていられること。
    - タイムスロットの終わりで止まった後に書いた値が、いつ効くか。VPI は読み取り専用の領域での書き込みを許さないので、早期リターンした時刻に設定された入力は、早くても 1 目盛り後に効く可能性がある。

    結果から規則を決め、文書に書く。
2. VPI プラグインを足す。
    - 開始時にトップモジュールのポートを探し、そのあと要求に答える。要求は、入力の設定、指定した時刻までの実行、出力の読み出し。
    - ステップの終わりまでは `cbAfterDelay` で進め、出力は `cbValueChange` で見張る。
    - 終わりより前に出力が変わったら、そのタイムスロットの終わり（`cbReadOnlySynch`）で実行を止め、その時刻での早期リターンとして答える。
3. FMU のライブラリを足す。
    - `fmi3InstantiateCoSimulation` は、`binaries/<プラットフォーム>/` の `kirimasim` を、`resources/` の設計を渡して起動する。
    - `fmi3Terminate` で実行を終え、`fmi3FreeInstance` で子プロセスの終了を待つ。
    - パイプが閉じたらプラグインが kirimasim を終わらせるので、子プロセスがインポーターより長く残ることはない。
4. 通信点は、設計の時間精度の目盛りに切り上げる。目盛りに乗らない通信点は、FMU がログに書く。早期リターンの時刻は目盛りに乗る。
5. `$finish` で、FMU の実行を `terminateSimulation` で終える。コンパイルできない設計では、kirimasim の診断メッセージをログに出して `fmi3InstantiateCoSimulation` を失敗させる。
6. 同じ設計とプラグインを Icarus Verilog 13.0 で動かす、テスト専用の設定を足す。Icarus Verilog は FMU に入れない（E16）。
7. kirimasim の P9 が入ったら、プラグインとパイプを P9 の制御プロトコルに置き換えることを検討する（E15）。P9 には、指定した時刻までの実行、値の読み書き、値の変化の通知がある。

完了の条件：

- カウンタと状態機械が、kirimasim で直接動かしたときと同じ時刻に同じ出力を出す。FMPy と fmusim の両方で、早期リターンとイベントモードのそれぞれ有効・無効で成り立つ。
- 早期リターンが有効なら、ステップの途中の出力の変化が、それぞれの目盛りで知らされる。
- 同じテストが、kirimasim と Icarus Verilog 13.0 で同じ観測になる。
- ステップの途中の `$finish` で、実行が `terminateSimulation` で終わる。構文エラーのある設計では、診断メッセージがログに出てインスタンスの生成が失敗する。
- 2 つのインスタンスが、それぞれの子プロセスで並んで動く。`fmi3FreeInstance` の後も、インポーターを強制終了した後も、子プロセスが残らない。

### M16・混在の FMU

M14 と M15 を組み合わせます。子プロセスで、M15 のプラグインとブリッジを付けた kirimasim を動かし、設計の中のモジュールは M7 の殻に置き換えます。

FMU の中の D/A と A/D は、巻き戻しも含めて、ブリッジの時刻の精度を保ちます。通信点か早期リターンを待つのは、FMU 自身のポートだけです。

作業：

1. 生成ツールが、M7 の殻、包みのネットリスト、TOML を `resources/` に入れる。ブリッジのプラグインと kirimaspice のライブラリは `binaries/<プラットフォーム>/` に入れる。
2. M15 のプラグインとブリッジを一緒に読み込んでも、同じ時刻のコールバックが互いを乱さないことを、VPI プローブで両ホストについて確かめる。
3. アナログの終了時刻で、FMU の実行を `terminateSimulation` で終える（制約 12）。`[run] stop = "hold"` のときは、代わりに HDL を続ける（E3）。
4. M9 の後で、1 つの FMU の中に、置き換えたモジュールとインスタンスを複数置けるようにする。

完了の条件：

- 今の SAR ADC を、入力電圧を `input real`、3 ビットのコードを出力にしたブロックにすると、kirimasim で直接動かしたときと同じ時刻に同じコードを出す。FMPy と fmusim の両方で成り立つ。
- FMU の入力を一定に保つと、FMU の中の遷移時刻が、通信ステップ 1 ns と 1 µs で同じになり、直接動かしたときとも一致する。
- 同じテストが、kirimasim と Icarus Verilog 13.0 で同じ観測になる。

## テストと検証の進め方

M3 で使った検証の手順を、すべてのマイルストーンで繰り返します。新しく足すのは、単体テスト、生成物の照合、記録・再生、性能の記録、FMU の検査の 5 つです。

| 段階 | やること | 位置づけ |
| --- | --- | --- |
| VPI プローブ | 新しく使う VPI 操作を、`tests/probe.c` と同じ形で両ホストで先に確かめる | 既存の方法 |
| 単体テスト | 同期の手順を偽の VPI で動かし、境界の時刻を確かめる | M6 で新設 |
| 生成物の照合 | 生成ツールが書く殻と包みのネットリストを、期待するファイルと比べる | M7 で新設 |
| 解析解との照合 | 回路ごとに、式と許容差の根拠をテストに書く | 既存の方法 |
| ホスト間の照合 | kirimasim と Icarus Verilog 13.0 の観測を 1 目盛りまで比べる | 既存の方法 |
| 記録・再生 | 協調実行を、単体の kirimaspice と ngspice-47 の実行と比べる | M8 で新設 |
| 誤用の診断 | 設定の誤りごとに、期待するメッセージを確かめる | 既存の方法 |
| 性能の記録 | `+ams_stats` の結果を、環境と版を添えて文書に残す | M11 で拡張 |
| FMU の検査 | `modelDescription.xml` を FMI 3.0.2 のスキーマで検査する。各 FMU を、FMPy と fmusim で、早期リターンとイベントモードのそれぞれ有効・無効で動かし、必要なライブラリを入れていないランナーでも動かす。OMSimulator の結果は記録するだけで、合否には使わない（E18） | M14 で新設 |

CI は今の 2 環境（Ubuntu 24.04 x86-64 と macOS 26 arm64）を保ち、FMU もその 2 つのプラットフォーム（`x86_64-linux` と `aarch64-darwin`）向けに作ります（E17）。CI が固定する kirimasim と kirimaspice のリビジョンはリリースごとに動かし、上流の変化は Nightly で先に検出します。FMPy、fmusim、OMSimulator も、同じように版を固定します。

## リスクと未決事項

最大のリスクは、他リポジトリ待ちで M10、M11、M13 が止まることです。ブリッジだけで進む M6〜M9 と M12 を先に置いたのは、そのためです。

### リスク

| リスク | 影響 | 対策 |
| --- | --- | --- |
| 目印の変数がホストの最適化で消える | ブリッジが置き換えたインスタンスを見つけられない | 2026-12-05 に両ホストで確認（Linux）：初期値付きの目印は、参照がなくても見つかる。初期値も参照もない `real` は Icarus Verilog で消えるので、殻の変数にはすべて初期値を付ける（[記録](m7-shell-probe.ja.md)） |
| `real` 型のポートの扱いがホストで違う | `input real`・`output real` のポートが片方のホストで動かない | 2026-12-05 に両ホストで確認（Linux）：`input var real` と `output real` は、読み書きと値の変化の通知が両ホストで働く。`var` のない `input real` を下のモジュールへ渡すと Icarus Verilog はエラーにするので、殻は `input var real` で宣言し、この制限を文書に書く（[記録](m7-shell-probe.ja.md)） |
| 殻と包みのネットリストが、TOML や元のモジュールと食い違う | 古い生成物のまま、意図と違う接続で走る | 生成元のハッシュを埋め込み、実行時に照合してエラーにする |
| pyslang が元のモジュールを読めない（マクロや include に依存するポート宣言） | 殻を作れない | `[sv]` に include パスとマクロ定義を書けるようにする |
| kirimaspice の API 追加が遅れる | M10 と、M11 の可変刻みと交差の探索が止まる | M6〜M9 と M12 を先に進める。Issue は M6 の間に立てておく |
| 先読みで解き直しの区間が長くなる | D/A がよく変わる回路で、かえって遅くなる | 上限ステップ数を設定にし、解き直しの割合を統計に出す |
| 補間を使う交差の探索で、見つかる交差が `cross_tol` の中で動く | 既存のケースの double の値が変わり、目盛りの境に近い遷移は 1 目盛り動き得る | 全ケースの遷移時刻を前後で比べ、変わった値は理由とともに記録する |
| 目盛りすれすれの短いアナログステップ | 蓄積素子の微分が失われる。次の目盛りの点として扱うと、点が刻みの格子から外れる（[issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)）。今は `read_only()` が、目盛りから丸めの範囲にある点を目盛りの時刻で解き直し、`grid` と `instant` のケースが確かめている。何回かのステップで目盛りのわずか手前に着いた点は `reach()` が目盛りとして扱い、`coarse` のケースが確かめている | M6 の単体テストに境界の時刻を入れる |
| VPI が関わる部分は kirimasim が融合評価でなく通常の経路で評価する | デジタル側の実行が遅くなる可能性がある（未計測） | コールバック時間だけでなく、実行全体の時間を測る |
| kirimasim の P9 と P11 が未承認 | M13 の時期が読めない | M13 は項目ごとに独立させ、入ったものから着手する |
| `+ams_` で始まる plusarg を予約する | 利用者が `+ams_` で始まる独自の plusarg を使っていると、M6 からエラーになる | 予約をリファレンスマニュアルと CHANGELOG に書き、エラーメッセージで理由を示す |
| 早期リターンとイベントモードの使い方がインポーターで違う | ツールによって FMU の振る舞いが変わる | 独立した 2 つのインポーターで、それぞれの機能の有効・無効を試す。早期リターンがないときに何が起きるかを文書に書く |
| FMU が持つライブラリ（SuiteSparse など）の別の版を、インポーターのプロセスがすでに読み込んでいる | 違う版が使われる。またはプロセスが落ちる | kirimaspice の C API は、すでに自分のシンボルだけを公開している。同梱したライブラリはパスで読み込み、別々の FMU 2 つを 1 つのインポーターのプロセスで試す |
| VPI は読み取り専用の領域での書き込みを許さない | 早期リターンした時刻に設定した入力が、1 目盛り遅れて効く | M15 の最初にプローブで両ホストについて確かめ、規則を文書に書く |
| 子プロセスがインポーターより長く残る | kirimasim のプロセスが取り残される | パイプが閉じたらプラグインが kirimasim を終わらせる。M15 でテストする |
| 多くのインポーターは Windows で使われる | そこでは FMU を使えない | E17 |
| OMSimulator の pip のパッケージは、入れるときに毎晩のビルドを、証明書の検証を切ってダウンロードする。2026-12-05 の時点で、macOS 用のディレクトリには 3.0.0.post241 のアーカイブがなく、最新は 2026-10-12 の 3.0.0.post200 だった | CI で改ざんされたバイナリを使う。またはバイナリが手に入らない。macOS では記録できない | 版を固定したアーカイブを、証明書の検証を有効にして自分で取ってきて、SHA-256 を確かめてキャッシュする。秘密情報を持たず、ビルドの合否に関わらないジョブで動かす。Linux で記録し、macOS ではアーカイブが出てから記録する（E18） |
| FMI の新しいリリース（GitHub では 3.0.3 と 3.1 のマイルストーンが開いている） | FMU を追従させる必要がある | 3.0.x は新機能のない保守リリースで、3.0.2 で作った FMU は 3.0 と 3.0.1 でも有効、その逆も成り立つ。3.0.x には追従し、3.1 は出てから決める（E12） |

### 決めること

| | 決めること | 選択肢 | おすすめ |
| --- | --- | --- | --- |
| E1 | この計画の置き場所 | kirimasim-ams の `docs/notes/`。または kirimaspice の計画に追記 | 2026-12-05 に決定：kirimasim-ams の `docs/notes/`。英語版を正とし、日本語訳を並べる |
| E2 | 設定ファイルの書式 | TOML（パーサーが新しい依存になる）。または依存のない独自の行形式 | 2026-12-05 に決定：TOML。書くのは全体の設定だけで、信号ごとの結び付けは自動で決める。C++ のパーサーは toml++（MIT。kirimasim が slang を通してすでに使っている）を候補にし、版を固定する |
| E3 | アナログ終了時の既定の動作 | 今のまま HDL も終了。または値を保って HDL を続行 | 既定は今のまま。設定で切り替える |
| E4 | トランジスタ回路の合否の幅 | ngspice-47 との差に先に幅を置く。または測ってから決める | 測ってから決める |
| E5 | OS とホストの追加（Windows、Verilator など） | 足す。または今は足さない | 今は足さない。kirimaspice の計画でも、kirimasim と Icarus 以外は範囲外 |
| E6 | kirimaspice への API 依頼の出し方 | まとめて 1 つの計画ノート。または機能ごとの Issue | 機能ごとの Issue。M10 の表の 1 行を 1 件にする |
| E7 | 未知の `+ams_` plusarg の扱い | エラーで止める。または警告を出して続ける | エラー。打ち間違いに気づかないまま、意図と違う設定で最後まで走るのを防ぐ |
| E8 | 元のモジュールのポートを読む方法 | pyslang（生成ツールだけの新しい依存）。kirimasim の P8 の `kirimasim inspect`（未承認）。TOML にポートを書く | pyslang。kirimasim と同じ slang のフロントエンドで、kirimasim の P8 の計画でも pyslang 12.2.0 で確かめている。P8 が入ったら切り替えを検討する |
| E9 | ベクタのビットごとのピン名 | `d<3>`、`d_3`、`d[3]` など | kirimaspice と ngspice がノード名に使える文字を確かめてから決める。`[ ]` は境界素子の角かっこと紛れるので避ける |
| E10 | 複数のインスタンスのセッション | インスタンスごと。または 1 つにまとめる | インスタンスごと（M9）。1 つにまとめると、どれか 1 つの D/A の変化で全体を解き直すため |
| E11 | 手動の接続（plusarg とネットリストの `A` 素子）を残すか | 残す。または M7 でやめる | 残す。既存のテストと README の例が使っていて、小さな実験には手軽なため |
| E12 | FMI の版 | FMI 3 だけ。または FMI 2.0.5 も | 2026-12-05 に決定：FMI 3 の最新リリース 3.0.2（2024-11-27）に従い、保守リリースにも追従する。FMI 2 のおすすめ：今は対応しない |
| E13 | FMI のインターフェースの種類と機能 | Co-Simulation、Model Exchange、Scheduled Execution、クロック | Co-Simulation だけにし、早期リターンとイベントモードを使う。kirimaspice は自分で時間積分をし、HDL はイベント駆動のため。クロックと Scheduled Execution は M16 の後で検討する |
| E14 | FMU の境界での論理値とベクタ | `Boolean`、0・1・X・Z の列挙型、`Boolean` の配列、ベクタを整数にする | 1 ビットは `Boolean`、64 ビットまでのベクタは整数にする。出力が X か Z になったら前の値を保ち、時刻とポートをログに書く。0・1・X・Z の列挙型は、後で選んだポートに足せる |
| E15 | デジタルと混在の FMU で HDL のホストを動かす方法 | 今は VPI プラグインとパイプ。kirimasim の P9 のプロトコル（未承認）。kirimasim がライブラリを書き出せるようになったらプロセス内（P6） | 今はプラグインとパイプにし、プロトコルはこのリポジトリの中だけのものにする。P9 が入ったら移る |
| E16 | FMU に入れるもの | 必要なライブラリをすべて入れる。またはインポーターのマシンに入っているものを使う | すべて入れ、インポーターだけを入れたマシンで FMU が動くようにする。FMI 3.0.2 は依存先を静的にリンクするよう勧めているが、LGPL のコードを静的にリンクすると義務が増える。そこで KLU と BTF（LGPL-2.1-or-later）は、手を加えずに共有ライブラリのまま、ライセンス文書と一緒に入れる。Icarus Verilog は入れない |
| E17 | FMU の Windows 用バイナリ | 足す。または今は足さない | 今は足さない（E5）。多くのインポーターは Windows で使われるので、M14 の後に、kirimasim を使わないアナログの FMU から検討する。kirimasim 自体が対応している OS は Linux と macOS |
| E18 | FMPy と fmusim のほかのインポーター | OMSimulator もそれらと一緒に合否を決める。OMSimulator は結果を記録するだけにする。MATLAB/Simulink | 2026-12-05 に決定：OMSimulator を使い、結果は記録するだけにする。OpenModelica のユーザーズガイドは FMI 3.0.2 を試験的としているので、違いがインポーターから来ることがある。試験的でなくなったら見直す。MATLAB/Simulink は確認に使わない。Home ライセンスは個人の利用に限られるので結果を公開できず、CI でも動かせない。FMU は FMI 3.0.2 に従うので、Simulink の利用者は自分のライセンスで試せる |
| E19 | チャタリングする A/D（M12） | 警告にするか、エラーにするか。回数 N | 警告。回路がわざと点ごとに A/D を変えることもあるため。N は plusarg と M7 の TOML で設定できるようにする。既定値は既存のケースで試してから決める |

## 次の一手

最初の区切りは M6 の完了と v0.1.0 のタグです。並行して、後のマイルストーンが待たされないように、プローブでの確認と Issue の発行を先に済ませます。

- [x] この計画を `docs/notes/` に置く（2026-12-05）
- [x] 設定の書式を TOML にし、信号の結び付けは自動で決めると決める（E2、2026-12-05）
- [x] アナログ、デジタル、混在のブロックを、FMI 3.0.2 の FMU にすると決める（E12、2026-12-05）
- [x] OMSimulator を、結果を記録するだけの 3 つ目のインポーターにし、MATLAB/Simulink は確認に使わないと決める（E18、2026-12-05）
- [ ] E3〜E11、E13〜E17、E19 を決める
- [ ] `src/bridge.cpp` を分割し、偽の VPI での単体テストを足す（M6）
- [x] `+ams_delta` に倍率を付けられるようにする（M6 の作業 7、2026-12-05）
- [ ] 未知の `+ams_` plusarg を直し、エラーのあとの終了コードを両ホストで調べる（M6）
- [ ] `install()`、バージョン、CHANGELOG を足し、v0.1.0 のタグを打つ（M6）
- [x] VPI プローブで、目印の変数によるインスタンスの探索と `real` 型のポートを、両ホストで確かめる（M7 の準備。2026-12-05 に Linux で確認、[記録](m7-shell-probe.ja.md)。以後は CI で毎回確かめる）
- [x] ステップが目盛りから丸めの範囲で終わったとき、アナログの点を刻みの格子に保つ（[issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)、2026-12-05、[レビュー](review-2026-12-05.ja.md)）
- [x] [2026-12-05 のレビュー](review-2026-12-05.ja.md#提案)の提案を取り上げる（2026-12-05、[その後の対応](review-2026-12-05.ja.md#その後の対応)）
- [ ] kirimaspice と ngspice がノード名に使える文字を確かめる（E9、M7 の準備）
- [ ] kirimaspice に、M10 の API 4 件とセッションの可変刻み対応の Issue を立てる
- [x] kirimaspice に、ステップが失敗した理由（ITL5 など）がわかるステータスかメッセージ（[kirimaspice#1](https://github.com/kurochan001/kirimaspice/issues/1)）と、D/A のランプの終わりが現在時刻から丸めの範囲にあるときに到達済みとして扱うこと（[kirimaspice#2](https://github.com/kurochan001/kirimaspice/issues/2)）を依頼する（2026-12-05）
- [ ] kirimaspice#1 で理由がわかるようになったら、ブリッジのエラーの行にステップが失敗した理由（ITL5 など）を出す（[issue #2](https://github.com/kurochan001/kirimasim-ams/issues/2)）
- [ ] `+ams_stats` に内訳を足し、今の 3 回路で測る（M11 の準備）
- [ ] Reference FMUs を、両方の CI のプラットフォームで FMPy と fmusim で動かす（M14 の準備）
- [ ] Reference FMUs を、版を固定した Linux 用のアーカイブの OMSimulator で動かし、FMI 3 の Co-Simulation で早期リターンとイベントモードを使うかを確かめる（M14 の準備）
- [ ] コールバックの中で止まっていられることと、読み取り専用の領域の後で書いた値がいつ効くかを、VPI プローブで両ホストについて確かめる（M15 の準備）

## 参照した資料

3 つのリポジトリの `main` を 2026-12-05 に読みました。括弧内は読んだ時点のコミットです。M14〜M16 のために同じ日に読み直し、下の FMI の資料は GitHub で読みました。制約 17 と E19 のために、2026-12-06 に kirimasim-ams と kirimaspice を読み直しました。

- kirimasim-ams（`2376826`）：[README](../../README.ja.md)、[src/bridge.cpp](../../src/bridge.cpp)、[tests/compare.py](../../tests/compare.py)、[CI の定義](../../.github/workflows/build-test.yml)
- kirimaspice（`60c52d5`）：[混在シミュレーションの開発計画](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.ja.md)、[MIXED_SIGNAL](https://github.com/kurochan001/kirimaspice/blob/main/docs/MIXED_SIGNAL.ja.md)、[transient.h](https://github.com/kurochan001/kirimaspice/blob/main/include/kirimaspice/transient.h)、[TODO](https://github.com/kurochan001/kirimaspice/blob/main/TODO.ja.md)
- kirimasim（`81e6e9f2`）：[README](https://github.com/kurochan001/kirimasim/blob/main/README.ja.md)、[VPI の実行範囲](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/vpi-execution.ja.md)、[P5 の計画](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p5-plan.ja.md)、[P8 の計画](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p8-design-introspection-plan.ja.md)、[P9 の計画](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p9-simulation-control-plan.ja.md)、[P11 の計画](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p11-checkpoint-triage-plan.ja.md)、[P13 の計画](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p13-waveform-viewer-plan.ja.md)、[THIRD_PARTY_NOTICES](https://github.com/kurochan001/kirimasim/blob/main/THIRD_PARTY_NOTICES.ja.md)
- M14〜M16 のため：kirimasim-ams（`5dc9757`）の [src/bridge.cpp](../../src/bridge.cpp)。kirimaspice（`60c52d5`）の [transient.h](https://github.com/kurochan001/kirimaspice/blob/main/include/kirimaspice/transient.h) と [CMakeLists.txt](https://github.com/kurochan001/kirimaspice/blob/main/CMakeLists.txt) の SuiteSparse の節。kirimasim（`ea4c35ed`）の [README](https://github.com/kurochan001/kirimasim/blob/main/README.ja.md)、[P9 の計画](https://github.com/kurochan001/kirimasim/blob/main/docs/notes/p9-simulation-control-plan.ja.md)、[LIB_EXPORT_SPEC](https://github.com/kurochan001/kirimasim/blob/main/docs/spec/LIB_EXPORT_SPEC.ja.md)、[THIRD_PARTY_NOTICES](https://github.com/kurochan001/kirimasim/blob/main/THIRD_PARTY_NOTICES.ja.md)
- 制約 17、M11 の作業 6、M12 の作業 4、E19 のため：kirimasim-ams（`a727dac`）の [src/bridge.cpp](../../src/bridge.cpp)、kirimaspice（`60c52d5`）の `src/solvers/transient_session.cpp` の `locate_crossing`
- FMI：[FMI 3.0.2 の仕様](https://fmi-standard.org/docs/3.0.2/)（スキーマと、配布についての 2.5 節）と[リリース](https://github.com/modelica/fmi-standard/releases)（3.0.3 と 3.1 はマイルストーンが開いている段階）、[FMPy](https://github.com/CATIA-Systems/FMPy) 0.3.32、[fmusim](https://github.com/modelica/fmusim) 0.17.0、[Reference FMUs](https://github.com/modelica/Reference-FMUs) 0.0.42、階層化規格の [FMI-LS-BUS](https://github.com/modelica/fmi-ls-bus) 1.0.0、[FMI-LS-XCP](https://github.com/modelica/fmi-ls-xcp) 1.0.0、[FMI-LS-STRUCT](https://github.com/modelica/fmi-ls-struct) 1.0.0
- OpenModelica（2026-12-05 に読んだ）：[OpenModelica のユーザーズガイドの FMI のページ](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/fmitlm.html)（3.0.2 を試験的としている）、[OMSimulator](https://github.com/OpenModelica/OMSimulator)、[PyPI の OMSimulator](https://pypi.org/project/OMSimulator/) 3.0.0.post241（2026-12-04。インストールの仕組みとライセンスはソースパッケージで確かめた）、毎晩のビルドの [Linux 用](https://build.openmodelica.org/omsimulator/nightly/linux-amd64/)と [macOS 用](https://build.openmodelica.org/omsimulator/nightly/osx/)のディレクトリ、[OpenModelica Workshop 2026 の OMSimulator の講演](https://openmodelica.org/images/M_images/OpenModelicaWorkshop_2026/Lennart_Arun_OMSimulator_talk_OM_2026.pdf)
