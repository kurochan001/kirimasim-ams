# kirimasim-ams

本プロジェクトの開発に AI を利用しています。人が仕様と変更の採否を判断します。[AI 開発方針](AI_POLICY.ja.md)

[English](README.md)

[文書の案内](docs/README.ja.md) · [ユーザーマニュアル](docs/USER_MANUAL.ja.md) · [リファレンスマニュアル](docs/REFERENCE_MANUAL.ja.md) · [用語集](docs/GLOSSARY.ja.md) · [FAQ](docs/FAQ.ja.md) · [拡張計画](docs/notes/extension-plan.ja.md)

[![CI](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml?query=branch%3Amain)
[![Nightly](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml?query=branch%3Amain)
[![C++23](https://img.shields.io/badge/C%2B%2B-23-00599C?logo=cplusplus&logoColor=white)](#ビルド)
[![Linux](https://img.shields.io/badge/OS-Linux-FCC624?logo=linux&logoColor=black)](#ビルド)
[![macOS](https://img.shields.io/badge/OS-macOS-000000?logo=apple&logoColor=white)](#ビルド)
[![License: Apache-2.0 WITH LLVM-exception](https://img.shields.io/badge/license-Apache--2.0%20WITH%20LLVM--exception-blue)](LICENSE)

### 商用シミュレータおよびその他の商用EDAツールの取り扱い

商用製品のライセンス契約では、リバースエンジニアリング、競合製品の開発を目的とした利用、比較・評価結果の公開などが制限されている場合があります。

本プロジェクトでは、ライセンス契約への抵触を防ぎ、開発の独立性と検証の再現性を確保するため、個々の製品のライセンス条件にかかわらず、以下の行為を禁止します。

- 本プロジェクトの開発・調査・比較・検証を目的として、商用シミュレータやその他の商用EDAツールを実行すること
- これらの製品との動作・性能・実行結果の比較
- リバースエンジニアリングや内部動作の調査
- 上記の行為を第三者に依頼すること
- これらの製品の出力や診断情報を利用・投稿すること

第三者が取得した結果や、匿名化した抜粋・要約も禁止の対象です。ファイルの添付や外部リンクによる共有も禁止します。

実装や検証の根拠には、公開された規格・仕様、自作の最小再現例、解析解、独立した参照モデル、[プロジェクトが認めたオープンソースツール](docs/OPEN_SOURCE_TOOLS.ja.md)を使用してください。

## プロジェクトの概要

デジタルシミュレータと kirimaspice の過渡解析セッションをつなぐ VPI ブリッジです。アナログ側の各 D/A 入力を SystemVerilog の信号で駆動し、各 A/D の結果を変数で受け取ります。同じプラグインが kirimasim と Icarus Verilog 13.0 の両方で動きます。このリポジトリは、[デジタル・アナログ混在シミュレーションの開発計画](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.ja.md)のうち、M3〜M5（ブリッジ、一つの波形、実数値と双方向の接続）を実装したものです。

[![M1〜M5 は完了。M1 と M2 は kirimaspice、ブリッジの M3〜M5 はこのリポジトリで、kirimasim 0.5.0（タグ v0.5.0、ec31382c）と Icarus Verilog 13.0 で検証。CI の Ubuntu 24.04 x86-64 と macOS 26 arm64 で、比較の 19 ケースすべてが両ホストで合格し、FST の読み戻しテストも合格。M6 は進行中で、作業 10 件のうち 1 件が完了。M14〜M16 の FMI 3 の FMU を含む M7〜M16 は計画段階。](docs/diagrams/development-progress.ja.svg)](docs/notes/extension-plan.ja.md)

![デジタルホスト（kirimasim または Icarus Verilog）が kirimasim_ams.vpi を読み込む。ネットリストで名前を指定した 1 ビットの HDL 信号が dac_bridge の入力を駆動し、adc_bridge の出力を受け取る。real 変数で独立 DC 電源を駆動し、別の real 変数でノード電圧を受け取れる。波形はホストが記録する。](docs/diagrams/bridge-overview.ja.svg)

## ビルド

kirimaspice を C API 付きでビルドし、`transient-api` コンポーネントをインストールします。ブリッジは [kirimaspice 4160b11](https://github.com/kurochan001/kirimaspice/commit/4160b11) で追加された電圧源の API を使います。VPI の宣言には kirimasim が提供するものを使います。ソースディレクトリが並んでいて kirimaspice がビルド済みの場合は、このリポジトリで次のコマンドを実行します。

```sh
cmake --build ../kirimaspice/build --target kirimaspice_c
cmake --install ../kirimaspice/build --component transient-api --prefix "$PWD/build/spice"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$PWD/build/spice" \
  -DVPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include"
cmake --build build
```

![kirimaspice、kirimasim-ams、kirimasim を並べて置く。kirimaspice で kirimaspice_c をビルドし、transient-api コンポーネントを kirimasim-ams/build/spice にインストールする。CMake はそれを CMAKE_PREFIX_PATH で、kirimasim の vpi_user.h を VPI_INCLUDE_DIR で見つけ、build/kirimasim_ams.vpi をビルドする。実行時には kirimasim か vvp がプラグインを読み込み、プラグインが libkirimaspice_c と SuiteSparse を読み込む。](docs/diagrams/build-layout.ja.svg)

ホストの動的ローダーが、SuiteSparse を含め、kirimaspice のビルドが使う共有ライブラリを見つけられる必要があります。CMake はブリッジのビルドに必要なものを次のキャッシュ変数に探します。これらは直接指定することもできます。

| キャッシュ変数 | 指す先 |
| --- | --- |
| `KIRIMASPICE_INCLUDE_DIR` | `kirimaspice/transient.h` を含むディレクトリ |
| `KIRIMASPICE_LIBRARY` | ビルド済みの `kirimaspice_c` 共有ライブラリ |
| `VPI_INCLUDE_DIR` | `vpi_user.h` を含むディレクトリ |

ブリッジは kirimasim や kirimaspice と同じく C++23 でコンパイルします。次の規格を試すには `-DCMAKE_CXX_STANDARD=26` を指定します。ビルドは `-Wall -Wextra -Wpedantic` で警告を出し、`-DKIRIMASIM_AMS_WERROR=ON` を指定すると、CI と同じく警告をエラーにします。

## 正弦波比較器を動かす

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/sine.sv \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats

iverilog -g2012 -s top -o build/sine.vvp tests/sine.sv
vvp -Mbuild -mkirimasim_ams build/sine.vvp \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

ネットリストには固定ステップの `.tran` を 1 つ書きます。`dac_bridge` 素子と `adc_bridge` 素子のデジタル節点名は、`+ams_scope` で指定したモジュールの直下にある 1 ビットのオブジェクトを選びます。照合では ASCII の大文字小文字を区別せず、曖昧な名前はエラーになります。D/A 入力はネットと `reg`（`logic`）変数のどちらも読めます。A/D 出力には書き込み可能な `reg`（`logic`）変数が必要です。その 4 値の値は、通常の HDL の代入で他の論理に渡せます。

時刻 0 では、ブリッジはアナログの動作点を解く前に、HDL の実際の駆動値を読みます。A/D の書き込みと、それに続く D/A の変化があれば、同じタイムスロットで解き直します。64 回解いてもまだ変化し続けるフィードバックは、診断メッセージを出して実行を終了します。

過渡解析の間、アナログセッションは仮に先へ進みます。歩調合わせのコールバックにより、デジタルシミュレータは次のアナログ点まで実行を続けます。それより前に D/A が変化すると、そのコールバックを取り消し、アナログの区間をそのデジタル時刻まで解き直します。解き直しは書き込み可能なフェーズで行うので、新たに見つかった A/D の変化もそのスロットで通知できます。D/A はスロットの終わりの落ち着いた値を使います。A/D のイベントは確定後にだけ通知し、伝送遅延で書き込み、通知時刻はデジタルの時間目盛りに切り上げます。アナログの時刻が目盛りから数 ulp 以内なら、その目盛りとして扱います。そのため、`.tran` の刻みが目盛りの整数倍なら、アナログの点は刻みの格子の上に残ります。アナログの終了時刻に達するか、それより前に HDL が終了すると、実行は終わります。

![HDL の時刻は T₀ から右に進む。cbReadOnlySynch でブリッジは落ち着いた値を与え、アナログセッションを T₁ まで仮に計算する。それより前の Tₓ で D/A 入力が変わると、cbReadWriteSynch が T₁ のコールバックを取り消し、T₀ から Tₓ までを古い駆動値で解き直して確定する。続く Tₓ の cbReadOnlySynch が新しい値を与える。](docs/diagrams/bridge-sync.ja.svg)

ブリッジは次の VPI コールバックの中で処理を行います。

| コールバック | 時点 | ブリッジの処理 |
| --- | --- | --- |
| `cbStartOfSimulation` | 時刻 0 より前に 1 回 | plusarg を読み、`+ams_scope` のモジュールを探し、各 `+ams_drive` の変数を監視する |
| 時刻 0 の `cbReadWriteSynch` | HDL の駆動値が落ち着いた後 | D/A 入力を読んで監視し、動作点を解き、A/D の値を書き込む。駆動値が変われば最大 64 回まで解き直す |
| `cbReadOnlySynch` | 同期した各スロットの終わり | 落ち着いた D/A と実数の駆動値をアナログセッションに与えて仮に進め、次のアナログ点の時刻に `cbAfterDelay` を登録する |
| `cbAfterDelay` | その時刻 | アナログの区間を確定し、A/D のイベントを伝送遅延で書き込み、プローブを更新する |
| `cbValueChange` に続く `cbReadWriteSynch` | その時刻より前に D/A 入力または実数の駆動値が変化したとき | `cbAfterDelay` を取り消して巻き戻し、古い駆動値で現在の時刻まで解き直して確定する |
| `cbEndOfSimulation` | HDL が終了したとき | 確定していない区間を終了時刻まで確定してプローブに反映し、`+ams_stats` を出力してセッションを閉じる |

## plusarg

| plusarg | 意味 | 詳細 |
| --- | --- | --- |
| `+ams_netlist=<パス>` | 必須。固定ステップの `.tran` を 1 つ含む kirimaspice のネットリスト | [正弦波比較器を動かす](#正弦波比較器を動かす) |
| `+ams_scope=<モジュール>` | 必須。ブリッジがつなぐ信号をすべて含むモジュール。`top` や `top.io` のように指定する | [正弦波比較器を動かす](#正弦波比較器を動かす) |
| `+ams_probe=<アナログ節点>:<real 変数>` | ノード電圧を `real` 変数に書き込む。プローブごとに指定する | [アナログとデジタルの信号を一緒に記録する](#アナログとデジタルの信号を一緒に記録する) |
| `+ams_delta=<電圧>` | 前回書き込んだ値からこの値を超えて変化したときだけ、プローブをもう一度書き込む | [アナログとデジタルの信号を一緒に記録する](#アナログとデジタルの信号を一緒に記録する) |
| `+ams_drive=<電圧源>:<real 変数>` | `real` 変数で独立 DC 電圧源を駆動する。電圧源ごとに指定する | [SystemVerilog から電圧源を駆動する](#systemverilog-から電圧源を駆動する) |
| `+ams_stats` | シミュレーションの終了時に、同期の回数とコールバックの時間を出力する | [ブリッジを検証する](#ブリッジを検証する) |

## アナログとデジタルの信号を一緒に記録する

ブリッジのスコープ内に SystemVerilog の `real` を宣言し、記録したい電圧ごとに `+ams_probe=<アナログ節点>:<変数>` を指定します。ブリッジは動作点と、確定した各電圧を書き込みます。HDL が途中で終了したときに到達した最後の点も書き込みます。エラボレーション中に未使用の変数を削除するシミュレータでは、各プローブ変数を HDL から参照しておく必要があります。サンプルのテストベンチには、その参照が含まれています。

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi --wave=build/rc.fst tests/wave.sv \
  +ams_netlist=tests/wave.cir +ams_scope=top \
  +ams_probe=source:wave_source +ams_probe=cap:wave_cap
surfer build/rc.fst --command-file tests/wave.sucl
```

駆動電圧、コンデンサ電圧、デジタルのマーカーが 1 つの時間軸に並んで表示されます。`+ams_delta=0.25` を加えると、プローブの電圧が前回書き込んだ値から 0.25 V を**超えて**変化したときだけ、もう一度書き込みます。差がちょうど 0.25 V のときは前の値を保ちます。前回の値はプローブごとに管理します。プローブを読む HDL には、更新と更新の間は保持された電圧が見えます。VCD で出力するには、`--wave` のファイルの拡張子を `.vcd` にします。

![電圧プローブのケースで、コンデンサのプローブは確定したアナログの点（1 s の刻みごとと、2.5 s と 6.5 s の D/A の変化）の値を受け取り、次の点まで保つので、PWL の電源の下で階段になる。+ams_delta=0.25 では、書き込みは 0 s と 3 s の 2 回だけになる。](docs/diagrams/probe-writes.ja.svg)

## SystemVerilog から電圧源を駆動する

`+ams_drive=<電圧源>:<real 変数>` オプションは、名前で指定した独立 DC 電圧源に V 単位の電圧を与えます。初期値は動作点に反映されます。その後の変更では、そのスロットで落ち着いた HDL の値を使い、その時刻から積分をやり直します。1 つの電圧源を駆動できるホスト側の変数は 1 つだけです。駆動する電圧源には、ネットリストで定数の電源を選んでください。

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/real_drive.sv \
  +ams_netlist=tests/real_drive.cir +ams_scope=top \
  +ams_drive=Vbias:stimulus +ams_probe=cap:cap +ams_probe=src:source
```

この例では、1 kΩ・1 nF のローパスフィルタを 0.75 V、−0.25 V、1.5 V で駆動します。両シミュレータは同じ HDL 観測値を出しました。arm64 では 322 個、x86-64 では 321 個です（[理由](#2026-12-05-の-os-をまたいだ検証)）。5 ns のアナログステップで、指数応答に対する最大絶対誤差は 3.51 µV でした。

![HDL の real 変数 stimulus が +ams_drive で DC 電源 Vbias を駆動し、+ams_probe がノード cap の電圧を real 変数 cap に書く。stimulus は、ネットリストが 9 V でも動作点では 0.75 V で、12,345 ps から −0.25 V、712,345 ps から 1.5 V になる。コンデンサは時定数 1 µs で各段に追従する。](docs/diagrams/real-drive.ja.svg)

## 双方向 GPIO をつなぐ

DUT の `inout` ピンを付属の `kirimasim_ams_gpio` モジュールの `pad` につなぎ、出力イネーブルを与えます。複数のデジタルドライバがバスを共有するときは、いずれかが駆動している間は常にこのイネーブルを立ててください。駆動中の各デジタルドライバには、通常以上の駆動強度が必要です。このヘルパーは、イネーブル中は解決後の pad の値を D/A に渡し、解放すると D/A に Z を渡します。A/D の弱い読み戻しは、切り替えのスロットも含めて常に pad につながっています。これにより、受信側はいつでもアナログの読み戻しを使え、読み戻しが自分自身の D/A 駆動を保ち続けることもありません。

![pad は複数のデジタルドライバが共有する。output_enable が立っている間、ヘルパーは解決後の pad を drive から D/A に渡し、それ以外は Z を渡す。A/D の結果 sense は弱い強度で pad に戻る。例のネットリストでは、D/A の先のアナログのバスに 1 kΩ の直列抵抗、1 kΩ のプルアップ、1 nF の負荷がある。](docs/diagrams/gpio-helper.ja.svg)

```sh
kirimasim --top=top --vpi=./build/kirimasim_ams.vpi \
  rtl/kirimasim_ams_gpio.sv tests/gpio.sv \
  +ams_netlist=tests/gpio.cir +ams_scope=top.io +ams_stats
```

ネットリストでは、D/A のデジタル入力に `drive`、A/D のデジタル出力に `sense` を使います。この例では、DUT が pad を Low に引いたあと解放し、pad は 1 kΩ のプルアップ抵抗と 1 nF の負荷で充電されます。両ホストとも pad の立ち上がりを 2,687,008 ps と報告しました。しきい値に達する時刻の解析解は 2,687,006.74 ps です。

## ブリッジを検証する

```sh
python3 tests/compare.py --plugin build/kirimasim_ams.vpi \
  --kirimasim kirimasim --iverilog iverilog --vvp vvp \
  --output build/comparison --repeat 5
```

マイルストーンの比較には Icarus Verilog 13.0 を使います。各ケースを両ホストで実行し、観測結果が一致することを求めます。VPI から終了を要求してもホストが正常終了することがあるため、テストは診断メッセージを調べます。ログは指定した出力ディレクトリに保存されます。

| ケース | `tests/` のファイル | 確かめる内容 |
| --- | --- | --- |
| VPI プローブ | `probe.sv`、`probe.c` | ブリッジが使う VPI のコールバックとスケジューリングの操作 6 種 |
| 殻のプローブ | `shell_probe.sv`、`shell_probe.c`、`real_port_net.sv` | M7 の殻が頼る操作：目印の変数による殻の探索、`input var real` と `output real` のポートの読み書き、初期値付きの記録用 `real` の VCD への記録。`var` のない `input real` の受け渡しを Icarus Verilog が拒むこと（[記録](docs/notes/m7-shell-probe.ja.md)） |
| 電圧プローブ | `wave.sv`、`wave.cir` | 動作点と確定した 10 時刻すべてのプローブ値。`+ams_drive` の誤った使い方 3 通りがエラーになること |
| `+ams_delta` の倍率 | `wave.sv`、`wave.cir` | `250m`、`250mV`、`10MHz`、`1MEG` など倍率の付いた 9 つの値が、それぞれの 10 進の値と同じプローブの記録になる。英字を読み違えればその記録にはならない。形の誤った 10 個の値はエラーになる |
| 実数値の駆動 1 個 | `real_drive.sv`、`real_drive.cir` | HDL から与えた 3 つの電圧に対する RC の応答を指数関数の解析解と照合。駆動の変数へのプローブはエラーになる |
| 実数値の駆動 2 個 | `paired_drives.sv`、`paired_drives.cir` | 両方の電圧源が同じスロットで落ち着いた値をとること |
| 双方向 GPIO | `gpio.sv`、`gpio.cir` | sense の立ち下がりと立ち上がりの時刻を解析解と 10 ps 以内で照合 |
| X の受け渡し | `unknown.sv`、`unknown.cir` | 最初から X の D/A の入力は、動作点から `out_undef` の 0.5 V を出す。しきい値 0.25 V と 0.75 V の間にある A/D は時刻 0 に X を返す。そのあとの X との間の変化も D/A のランプに沿い、A/D の 0、X、1 への変化は解析的な交差時刻から 1 ps 以内に来る |
| 刻みの格子 | `grid.sv`、`grid.cir` | 1 ps の目盛りに 0.1 ns の刻み、D/A のランプが 1 ns のとき、530 点すべてが刻みの格子の上にあり、アナログのステップが ITL5 の 540 回に収まり、終了時刻で実行が終わること。ランプに対する RC の応答を厳密解と照合 |
| 刻みより粗い目盛り | `coarse.sv`、`coarse.cir` | 100 ps の目盛りに 2.5 ps の刻みのとき、アナログのステップ 40 回で 1 回の同期になり、同期は 30 回。目盛りに届くための数 ulp のステップは足さない。D/A のランプに対する RC の応答を厳密解と 6.25 µV 以内で照合 |
| 正弦波比較器 | `sine.sv`、`sine.cir` | 1 MHz の正弦波が 0.25 V を横切る 4 回の時刻が、いずれも解析解から 1.1 ps 以内の遅れであること |
| RC 発振器 | `oscillator.sv`、`oscillator.cir` | シュミット発振器の周期を 2 RC ln(3) と照合 |
| SAR ADC | `sar.sv`、`sar.cir` | 8 つのコード中点の入力がコード 0〜7 に変換され、解き直しが 1 回以上起きること |
| 遅延のない比較器 | `instant.sv`、`instant.cir` | 段差で変わる D/A にすぐ追従する比較器が、交差の位置を数 ulp まで絞り込んでも、D/A の変化の 1 目盛り後に変化を通知すること |
| `logic` 変数 | `logic_vars.sv`、`oscillator.cir` | D/A の入力と A/D の出力を `logic` 変数にした RC 発振器 |
| 途中終了 | `early_finish.sv`、`sine.cir` | アナログの終了時刻より前の 1,777 ps で HDL が終了すること |
| 曖昧な名前 | `ambiguous.sv`、`sine.cir` | 大文字小文字だけが違う 2 つの変数がエラーになること |
| 時間の進まないループ | `unsettled.sv`、`unsettled.cir` | 安定な動作点のないフィードバックが 64 回の求解で止まること |
| 誤った使い方 | `misuse.sv` と、`compare.py` が書くネットリスト | 20 通りの誤りが、それぞれ予定の目盛りでエラーの行を出すこと：`+ams_netlist` がない、`+ams_scope` がない、スコープがない、信号がない、ベクタをピンにした、ネットを A/D の出力にした、時刻 0 に NaN の実数の駆動、あとから無限大の実数の駆動、`:` のない `+ams_drive`、`reg` へのプローブ、1 つの変数への 2 本のプローブ、区別できる目盛りを超える終了時刻。kirimaspice からは、`.tran` のないネットリスト、1 つの信号への 2 つの A/D の出力、ITL5 への到達、定義のないモデル、角かっこのない、または入力と出力の数が違う `A` 素子、境界素子でないモデル、同じ名前の 2 つの境界素子 |

FST の中身を確かめるには、任意のテスト用リーダーに、kirimasim がビルドした libfst を指定します。ブリッジ自体はホストの波形ライターを使います。`kirimasim` のパスと libfst のビルドパスは、手元のチェックアウトの実際のものを使ってください。

```sh
cmake -S . -B build \
  -DKIRIMASIM_EXECUTABLE="$PWD/../kirimasim/build/dev/src/driver/kirimasim" \
  -DFST_INCLUDE_DIR="$PWD/../kirimasim/build/dev/_deps/libfst-src/src" \
  -DFST_LIBRARY="$PWD/../kirimasim/build/dev/libkirimasim_fstapi.a"
cmake --build build
ctest --test-dir build -N
ctest --test-dir build --no-tests=error --output-on-failure
```

CMake は、必要なものがすべて見つかった CTest スイートだけを登録します。

| CTest スイート | 実行するもの | 必要なもの |
| --- | --- | --- |
| `mixed_signal_comparison` | `tests/compare.py` | Python 3.12 以上、`KIRIMASIM_EXECUTABLE`、`IVERILOG_EXECUTABLE`、`VVP_EXECUTABLE` |
| `mixed_signal_fst` | `tests/waveforms.py` | Python 3.12 以上、`KIRIMASIM_EXECUTABLE`、`FST_INCLUDE_DIR`、`FST_LIBRARY`、zlib |

CMake は `kirimasim`、`iverilog`、`vvp` を `PATH` から探します。特定の Icarus のインストールを使うには、その 2 つの実行ファイルのパスを `-DIVERILOG_EXECUTABLE` と `-DVVP_EXECUTABLE` で渡します。

波形のテストは、FST に記録された double の値をそのまま読み、同じ RC 回路を C API で別に実行した結果と比べます。動作点と確定した 10 時刻すべて、予定より早い入力変化 2 回、HDL の途中終了、そして 0.25 V の境界の両側に隣接する浮動小数点値と、その境界を `250m` と `250mV` で書いたものを含む 8 通りのフィルタ設定を確かめます。2026-12-03 に、Surfer 0.7.0 で生成された FST を開き、付属のビューで 3 つの信号すべてを読み込めることを確認しました。

`+ams_stats` は、確定した同期の回数、早い変化による解き直しの回数、遅れた書き込みの回数、時刻 0 で解いた回数、VPI コールバックで費やした時間を報告します。比較テストは、各実行のコールバック時間の合計を同期回数で割った値の中央値を報告します。この時間にはアナログの求解、スケジューリング、初期化が含まれ、コールバックとコールバックの間のホストの実行は含まれません。

### GitHub Actions

どちらのワークフローも Icarus Verilog 13.0 を `v13_0` タグから、macOS 27 の SDK が必要とする上流のあとの include を加えてビルドし、Ubuntu 24.04 x86-64（GCC）と macOS 26 arm64（Apple clang）で両方のテストを実行します。CI は Ubuntu で、文書のリンクと訳（`tools/check_docs.py`）と、C と C++ のソースの整形（clang-format 23.1.5）も確かめます。どちらも kirimasim と kirimaspice に左右されないので、Nightly では確かめません。どちらのワークフローも手動で起動できます。

| ワークフロー | 実行のタイミング | kirimasim と kirimaspice |
| --- | --- | --- |
| [CI](.github/workflows/ci.yml) | `main` への push と pull request のたび | [OS をまたいだ検証](#2026-12-05-の-os-をまたいだ検証)と同じリビジョン |
| [Nightly](.github/workflows/nightly.yml) | 毎日 19:47 UTC | それぞれの最新の `main` |

### 2026-12-03 の結果

macOS arm64 のリリースビルドで、kirimasim 0.4.0（`042c95bf5648`）、安定版の Icarus Verilog 13.0、[コミット 3ba997f](https://github.com/kurochan001/kirimaspice/commit/3ba997fca057feceb1740934079cfe4fc88e4682) の kirimaspice C API を使いました。各ホストで各回路を 5 回ずつ実行しました。すべてのデジタル遷移が 1 ps の刻みで一致しました。

| 回路 | 解析解 | 実測 | 同期の回数 | 同期 1 回あたりのコールバック時間（kirimasim / Icarus） |
| --- | --- | --- | ---: | ---: |
| 1 MHz の正弦波、しきい値 0.25 V | 1 周期目の交差 40,215.31 ps と 459,784.69 ps | 目盛り 40,216 と 459,785 | 504 | 11.122 / 8.669 µs |
| シュミット RC 発振器、1 kΩ、1 nF、しきい値 0.25 V と 0.75 V | 周期 2 RC ln(3) = 2,197,224.58 ps | 周期 2,197,226 ps | 8,007 | 24.605 / 5.807 µs |
| 3 ビット SAR、順に与えた 8 つのコード中点の入力 | コード 0〜7 | コード 0〜7。早い D/A 変化による解き直しは 33 回 | 262 | 35.932 / 30.801 µs |

コールバック時間は同期 1 回あたりの平均で、5 回の実行の中央値です。3 回路すべてで、両ホストとも遅れた書き込みは 0 回でした。時間の値はこの手元での実行のもので、アナログソルバの処理を含みます。

### 2026-12-03 の OS をまたいだ検証

macOS 27.2.1 arm64 と Ubuntu 24.04.5 aarch64 で、両方の CTest スイートが通りました。どちらも kirimasim 0.4.0（`e8812898f6c5`）、安定版の Icarus Verilog 13.0、[kirimaspice `9b1e259`](https://github.com/kurochan001/kirimaspice/commit/9b1e2595dd03f95deba0005839f45b2773d34fa6)、ブリッジの `595606b` を使いました。

| 回路 | ホストごとの観測数 | 両プラットフォームでの結果 |
| --- | ---: | --- |
| 実数値の電圧源 1 個の RC | 322 | 指数応答に対するコンデンサ電圧の最大誤差は 3.51 µV |
| 実数値の電圧源 2 個の RC | 300 | 両方の電圧源が同じスロットで落ち着いた値をとった。コンデンサ電圧の最大誤差は 6.14 µV |
| 双方向 GPIO | pad と sense の遷移が各 3 回 | 解放した pad が 2,687,008 ps で立ち上がりのしきい値を横切った |

報告された時刻と電圧は、両ホストとも OS の間で一致しました。正弦波比較器、発振器、SAR ADC も同じデジタル波形を出しました。kirimasim の各実行で得た 7 個の FST ファイルを読むと、遷移時刻、デジタル値、double の値が OS の間で同一でした。

### 2026-12-05 の刻みの格子の修正の後

上の記録は、アナログの点を `.tran` の刻みの格子に保つ [issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1) の修正より前のものです。上のケースを、Ubuntu 24.04.5 x86-64、GCC 13.3.0、kirimasim 0.4.1（`81e6e9f21cc4`）、安定版の Icarus Verilog 13.0、kirimaspice `9b1e259` と `60c52d5` で、修正の前後に実行し直しました。

- デジタルの遷移時刻は、両ホストともすべて変わりません。同期の回数と、RC の最大誤差 3.51 µV・6.14 µV も変わりません。
- RC の 2 ケースには、5 ns の刻みの格子から 1 ps 後の観測値が 21 個ずつありました。いまはすべて格子の上にあります。
- SAR ADC の解き直しは、33 回から 31 回になりました。
- コールバック時間は、2026-12-06 に後のリビジョンで測り直しました（[2026-12-06 の速さ](#2026-12-06-の速さ)）。

測定は[レビューの記録](docs/notes/review-2026-12-05.ja.md)にあります。

### 2026-12-05 の OS をまたいだ検証

kirimasim の `0b725ee0ae5b`（版 0.5.0 を宣言する `main` のコミット）、安定版の Icarus Verilog 13.0、[kirimaspice `60c52d5`](https://github.com/kurochan001/kirimaspice/commit/60c52d5b50278968d958542f331b2bdb36983efd) で、両方の CTest スイートが通りました。macOS 27.2.1 arm64 では Apple clang 21.0.0 とブリッジの `9a78af7` を使いました。Linux x86-64 はメンテナーの実行で、ディストリビューション、コンパイラ、ブリッジのコミットはここには記録していません。kirimasim の `v0.5.0` のリリースは、同じ日のあとにリリース用のブランチの `ec31382c3253` にタグが付けられました。これには `0b725ee0ae5b` にないコミットが 3 つあります。2026-12-06 に macOS 27.2.1 arm64、Apple clang 21.0.0、ブリッジの `a525d2c` で、タグでも両方のスイートが通り、ログと FST の波形はファイルのパス、日付、時間を除いて `0b725ee0ae5b` の実行とすべて一致しました。CI は今、このタグと kirimaspice `60c52d5` を Ubuntu 24.04 x86-64 と macOS 26 arm64 で実行します。2026-12-06 には、メンテナーが Linux x86-64 でも実行しました（[下](#2026-12-06-の-linux-x86-64-での検証)）。

| 回路 | ホストごとの観測数 | macOS arm64 での結果 |
| --- | ---: | --- |
| 実数値の電圧源 1 個の RC | arm64 で 322、x86-64 で 321 | 指数応答に対するコンデンサ電圧の最大誤差は 3.51 µV |
| 実数値の電圧源 2 個の RC | 300 | 両方の電圧源が同じスロットで落ち着いた値をとった。コンデンサ電圧の最大誤差は 6.14 µV |
| 双方向 GPIO | pad と sense の遷移が各 3 回 | 解放した pad が 2,687,008 ps で立ち上がりのしきい値を横切った |

macOS では、両ホストとも、観測、同期の回数、FST の値が、2026-12-03 のリビジョンである kirimasim 0.4.0 と kirimaspice `9b1e259` のときと同じでした。違うのはファイルのパスとコールバック時間だけです。x86-64 の実行については、両方のスイートが通ったことと上の観測数だけを受け取ったので、値はここでは比べていません。

電圧源 1 個の RC のケースでは、12,345 ps の最初の入力変化まで、コンデンサは動作点の 0.75 V にとどまります。arm64 では 10,000 ps の解が 1 ulp 低い 0.74999999999999989 V になり、HDL はこれを変化として観測します。x86-64 では 0.75 V のままです。同期はどちらも 322 回です。macOS で kirimaspice `9b1e259` とブリッジを `-ffp-contract=off` でビルドすると 321 行になるので、この差は arm64 のビルドが標準で使う積和演算（FMA）によるものです。

### 2026-12-06 の Linux x86-64 での検証

2026-12-06 に、メンテナーがブリッジの `77851a1` を、クラウドの Linux 作業環境の Ubuntu 24.04.5 LTS x86-64（2 コア、メモリ 7 GiB）で実行しました。GCC 13.3.0、CMake 3.28.3、kirimasim v0.5.0（`ec31382c3253`、`-DKIRIMASIM_WITH_Z3=OFF -DKIRIMASIM_WITH_DPI=OFF` を付けた release プリセット）、kirimaspice `60c52d5`（Release、SuiteSparse 7.6.1）、`v13_0` に CI のパッチを当てた Icarus Verilog 13.0 を使いました。両方の CTest スイートが通り、19 ケースのどれも、両ホストで同じ観測値になりました。

| 回路 | ホストごとの観測数 | 同期の回数 | 結果 |
| --- | ---: | ---: | --- |
| 実数値の電圧源 1 個の RC | 321 | 322 | 指数応答に対するコンデンサ電圧の最大誤差は 3.51 µV |
| 実数値の電圧源 2 個の RC | 300 | 302 | コンデンサ電圧の最大誤差は 6.14 µV |
| 双方向 GPIO | pad と sense の遷移が各 3 回 | 2,504 | 解放した pad が 2,687,008 ps で立ち上がりのしきい値を横切った |

macOS 27.2.1 arm64 で、同じリビジョンとブリッジの `a9a52f8` を使うと、両ホストとも、回数、誤差、交差の時刻が同じでした。違うのは、上で説明した、電圧源 1 個の RC のケースの観測数 322 だけです。Linux の実行で、kirimasim を v0.5.0 から 0.4.1（`81e6e9f21cc4`）に替えても、kirimasim のログはバナーの行を除いて同じでした。

### 2026-12-06 の速さ

2026-12-03 の表のコールバック時間を、CI のリビジョンで測り直しました。kirimasim v0.5.0（`ec31382c3253`、release プリセット）、kirimaspice `60c52d5`（Release）、安定版の Icarus Verilog 13.0、ブリッジの `a9a52f8` です。どの時間も `compare.py --repeat 5` を 7 回実行した中央値で、`compare.py` は 5 回の実行の中央値を出します。回数は macOS での値で、すべての実行と両ホストで同じでした。

| 回路 | 同期の回数 | 解き直し | macOS 27.2.1 arm64（kirimasim / Icarus） | Ubuntu 24.04.5 x86-64（kirimasim / Icarus） |
| --- | ---: | ---: | ---: | ---: |
| 1 MHz の正弦波、しきい値 0.25 V | 504 | 0 | 2.065 / 3.144 µs | 3.81 / 4.17 µs |
| シュミット RC 発振器 | 8,007 | 0 | 1.390 / 1.948 µs | 3.15 / 3.02 µs |
| 3 ビット SAR | 262 | 31 | 5.941 / 8.420 µs | 11.12 / 11.61 µs |

- これらの回路では、kirimasim はもう Icarus Verilog より遅くありません。2026-12-03 には、発振器の同期 1 回あたり、kirimasim は 24.605 µs、Icarus Verilog は 5.807 µs でした。
- 同じ macOS の実行で、kirimasim 0.4.0（`042c95bf5648`）のリリースビルドは、同じ kirimaspice、ブリッジ、Icarus Verilog で 2.032、1.486、5.901 µs と、0.5.0 とほぼ同じでした。そのため、2026-12-03 の差は 0.4.0 から 0.5.0 への変更では説明できず、何によるのかは未確認です。その後、kirimaspice とブリッジも変わっています。0.4.0 の Debug ビルド（`dev` プリセット）は 4.040、3.245、10.039 µs でした。2026-12-03 の表がどのビルドの kirimasim を使ったかは、記録にありません。
- macOS は Apple M5 Max、Apple clang 21.0.0、既定のオプションの kirimasim の release プリセット、Homebrew の Icarus Verilog 13.0（`v13_0`）です。Linux はメンテナーの実行で、クラウドの Linux 作業環境の 2 コア・メモリ 7 GiB、GCC 13.3.0、`-DKIRIMASIM_WITH_Z3=OFF -DKIRIMASIM_WITH_DPI=OFF` を付けた kirimasim の release プリセット、SuiteSparse 7.6.1 の kirimaspice、`v13_0` に CI のパッチを当てた Icarus Verilog 13.0、ブリッジの `77851a1` です。

## 文書

[オープンソースツールと認められた用途](docs/OPEN_SOURCE_TOOLS.ja.md)

[文書の案内](docs/README.ja.md)で、したいことから文書を選べます。

- [ユーザーマニュアル](docs/USER_MANUAL.ja.md)：ビルド、回路のつなぎ方、実行、プローブと実数の駆動、時間の扱い、困ったとき
- [リファレンスマニュアル](docs/REFERENCE_MANUAL.ja.md)：plusarg、境界素子、同期の規則、統計の出力、診断メッセージ、ビルドのオプション
- [用語集](docs/GLOSSARY.ja.md)：文書で使う用語
- [FAQ](docs/FAQ.ja.md)：使う前に、つなぎ方、結果と時間、速さについてよくある質問
- [拡張計画](docs/notes/extension-plan.ja.md)：M6〜M16 のマイルストーンと完了の条件
- [M7 の準備：殻の目印と real ポートの確認](docs/notes/m7-shell-probe.ja.md)：両ホストで確かめた結果と、再現の手順
- [2026-12-05 のレビュー](docs/notes/review-2026-12-05.ja.md)：指摘、修正したことと確かめ方、提案
- [セキュリティポリシー](SECURITY.ja.md)：脆弱性の報告
- [貢献の手引き](CONTRIBUTING.ja.md)：受け付けるもの、テストと文書、コミット
- [行動規範](CODE_OF_CONDUCT.ja.md)：Contributor Covenant 2.1

## kirimasim シリーズ

このリポジトリは kirimasim シリーズの一つです。リポジトリどうしの関係は [kirimasim の README](https://github.com/kurochan001/kirimasim/blob/main/README.ja.md#関連リポジトリ)に、互いにどの版で動かしたかは[一緒に動かした版](https://github.com/kurochan001/kirimasim/blob/main/docs/COMPATIBILITY.ja.md)にあります。

| リポジトリ | 内容 |
| --- | --- |
| [kirimasim](https://github.com/kurochan001/kirimasim) | SystemVerilog シミュレータ本体 |
| [kirimasim-tests](https://github.com/kurochan001/kirimasim-tests) | シミュレータ向けの IEEE 1800-2023 の適合テスト |
| [kirimasim-uvm-tests](https://github.com/kurochan001/kirimasim-uvm-tests) | シミュレータ向けの IEEE 1800.2-2020（UVM）の適合テスト |
| [kirimasim-regress](https://github.com/kurochan001/kirimasim-regress) | 検証計画からの回帰テストと Excel の報告書 |
| [kirimasim-bench](https://github.com/kurochan001/kirimasim-bench) | 文書にした方法での SystemVerilog シミュレータの速度比較 |
| [kirimaspice](https://github.com/kurochan001/kirimaspice) | 姉妹プロジェクトの SPICE 回路シミュレータ |
| [kirimasim-ams](https://github.com/kurochan001/kirimasim-ams) | kirimaspice とのミックスドシグナル・シミュレーションの VPI ブリッジ（このリポジトリ） |
| [kirimasim-fmi](https://github.com/kurochan001/kirimasim-fmi) | FMI 3 の連成シミュレーションのマスター |
| [lsi-verification-handbook](https://github.com/kurochan001/lsi-verification-handbook) | 実行できる例で kirimasim も確かめる LSI 検証のハンドブック |
| [kurochan001/slang](https://github.com/kurochan001/slang) | kirimasim がフロントエンドに使う slang のフォーク |

## ライセンス

Apache License 2.0 with LLVM Exceptions（`Apache-2.0 WITH LLVM-exception`）です。[正式な LICENSE](LICENSE) と[日本語参照訳](LICENSE.ja.md)を参照してください。
