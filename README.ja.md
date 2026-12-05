# kirimasim-ams

[English](README.md)

[![CI](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/ci.yml?query=branch%3Amain)
[![Nightly](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml/badge.svg?branch=main)](https://github.com/kurochan001/kirimasim-ams/actions/workflows/nightly.yml?query=branch%3Amain)
[![C++23](https://img.shields.io/badge/C%2B%2B-23-00599C?logo=cplusplus&logoColor=white)](#ビルド)
[![Linux](https://img.shields.io/badge/OS-Linux-FCC624?logo=linux&logoColor=black)](#ビルド)
[![macOS](https://img.shields.io/badge/OS-macOS-000000?logo=apple&logoColor=white)](#ビルド)
[![License: Apache-2.0 WITH LLVM-exception](https://img.shields.io/badge/license-Apache--2.0%20WITH%20LLVM--exception-blue)](LICENSE)

デジタルシミュレータと kirimaspice の過渡解析セッションをつなぐ VPI ブリッジです。アナログ側の各 D/A 入力を SystemVerilog の信号で駆動し、各 A/D の結果を変数で受け取ります。同じプラグインが kirimasim と Icarus Verilog 13.0 の両方で動きます。このリポジトリは、[デジタル・アナログ混在シミュレーションの開発計画](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.ja.md)のうち、VPI のマイルストーンを実装したものです。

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

ホストの動的ローダーが、SuiteSparse を含め、kirimaspice のビルドが使う共有ライブラリを見つけられる必要があります。CMake のキャッシュ変数 `KIRIMASPICE_INCLUDE_DIR` と `KIRIMASPICE_LIBRARY` で、ヘッダとビルド済みの共有ライブラリを直接指定することもできます。

## 正弦波比較器を動かす

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/sine.sv \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats

iverilog -g2012 -s top -o build/sine.vvp tests/sine.sv
vvp -Mbuild -mkirimasim_ams build/sine.vvp \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

ネットリストには固定ステップの `.tran` を 1 つ書きます。`dac_bridge` 素子と `adc_bridge` 素子のデジタル節点名は、`+ams_scope` で指定したモジュールの直下にある 1 ビットのオブジェクトを選びます。照合では ASCII の大文字小文字を区別せず、曖昧な名前はエラーになります。D/A 入力はネットと変数のどちらも読めます。A/D 出力には書き込み可能な変数が必要です。その 4 値の値は、通常の HDL の代入で他の論理に渡せます。

時刻 0 では、ブリッジはアナログの動作点を解く前に、HDL の実際の駆動値を読みます。A/D の書き込みと、それに続く D/A の変化があれば、同じタイムスロットで解き直します。64 回解いてもまだ変化し続けるフィードバックは、診断メッセージを出して実行を終了します。

過渡解析の間、アナログセッションは仮に先へ進みます。歩調合わせのコールバックにより、デジタルシミュレータは次のアナログ点まで実行を続けます。それより前に D/A が変化すると、そのコールバックを取り消し、アナログの区間をそのデジタル時刻まで解き直します。解き直しは書き込み可能なフェーズで行うので、新たに見つかった A/D の変化もそのスロットで通知できます。D/A はスロットの終わりの落ち着いた値を使います。A/D のイベントは確定後にだけ通知し、伝送遅延で書き込み、通知時刻はデジタルの時間目盛りに切り上げます。アナログの終了時刻に達するか、それより前に HDL が終了すると、実行は終わります。

## アナログとデジタルの信号を一緒に記録する

ブリッジのスコープ内に SystemVerilog の `real` を宣言し、記録したい電圧ごとに `+ams_probe=<アナログ節点>:<変数>` を指定します。ブリッジは動作点と、確定した各電圧を書き込みます。HDL が途中で終了したときに到達した最後の点も書き込みます。エラボレーション中に未使用の変数を削除するシミュレータでは、各プローブ変数を HDL から参照しておく必要があります。サンプルのテストベンチには、その参照が含まれています。

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi --wave=build/rc.fst tests/wave.sv \
  +ams_netlist=tests/wave.cir +ams_scope=top \
  +ams_probe=source:wave_source +ams_probe=cap:wave_cap
surfer build/rc.fst --command-file tests/wave.sucl
```

駆動電圧、コンデンサ電圧、デジタルのマーカーが 1 つの時間軸に並んで表示されます。`+ams_delta=0.25` を加えると、プローブの電圧が前回書き込んだ値から 0.25 V を**超えて**変化したときだけ、もう一度書き込みます。差がちょうど 0.25 V のときは前の値を保ちます。前回の値はプローブごとに管理します。プローブを読む HDL には、更新と更新の間は保持された電圧が見えます。VCD で出力するには、`--wave` のファイルの拡張子を `.vcd` にします。

## SystemVerilog から電圧源を駆動する

`+ams_drive=<電圧源>:<real 変数>` オプションは、名前で指定した独立 DC 電圧源に V 単位の電圧を与えます。初期値は動作点に反映されます。その後の変更では、そのスロットで落ち着いた HDL の値を使い、その時刻から積分をやり直します。1 つの電圧源を駆動できるホスト側の変数は 1 つだけです。駆動する電圧源には、ネットリストで定数の電源を選んでください。

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/real_drive.sv \
  +ams_netlist=tests/real_drive.cir +ams_scope=top \
  +ams_drive=Vbias:stimulus +ams_probe=cap:cap +ams_probe=src:source
```

この例では、1 kΩ・1 nF のローパスフィルタを 0.75 V、−0.25 V、1.5 V で駆動します。両シミュレータは同じ 322 個の HDL 観測値を出しました。5 ns のアナログステップで、指数応答に対する最大絶対誤差は 3.51 µV でした。

## 双方向 GPIO をつなぐ

DUT の `inout` ピンを付属の `kirimasim_ams_gpio` モジュールの `pad` につなぎ、出力イネーブルを与えます。複数のデジタルドライバがバスを共有するときは、いずれかが駆動している間は常にこのイネーブルを立ててください。駆動中の各デジタルドライバには、通常以上の駆動強度が必要です。このヘルパーは、イネーブル中は解決後の pad の値を D/A に渡し、解放すると D/A に Z を渡します。A/D の弱い読み戻しは、切り替えのスロットも含めて常に pad につながっています。これにより、受信側はいつでもアナログの読み戻しを使え、読み戻しが自分自身の D/A 駆動を保ち続けることもありません。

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

マイルストーンの比較には Icarus Verilog 13.0 を使います。このテストは、ブリッジが使う VPI のスケジューリング操作 6 種を確かめ、観測したすべてのデジタル遷移をホスト間で比べ、RC 発振器と正弦波比較器を解析解と照合し、3 ビット SAR の全 8 コードの中点を変換します。ほかに、HDL の途中終了、曖昧な名前、時間の進まないループも扱います。VPI から終了を要求してもホストが正常終了することがあるため、テストは診断メッセージを調べます。ログは指定した出力ディレクトリに保存されます。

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

両ホストと FST リーダーがそろうと、CTest には `mixed_signal_comparison` と `mixed_signal_fst` が並びます。特定の Icarus のインストールを使うには、その 2 つの実行ファイルのパスを `-DIVERILOG_EXECUTABLE` と `-DVVP_EXECUTABLE` で渡します。

GitHub Actions は、Ubuntu 24.04 x86-64（GCC）と macOS 26 arm64（Apple clang）で両方のテストを実行します。Icarus Verilog 13.0 は `v13_0` タグからビルドします。[CI](.github/workflows/ci.yml) は `main` への push と pull request のたびに、下記の OS をまたいだ検証と同じリビジョンの kirimasim と kirimaspice で実行します。[Nightly](.github/workflows/nightly.yml) は両者の最新の `main` を使います。

波形のテストは、FST に記録された double の値をそのまま読み、同じ RC 回路を C API で別に実行した結果と比べます。確定した 11 時刻すべて、予定より早い入力変化 2 回、HDL の途中終了、そして 0.25 V の境界の両側に隣接する浮動小数点値を含む 6 通りのフィルタ設定を確かめます。2026-12-03 に、Surfer 0.7.0 で生成された FST を開き、付属のビューで 3 つの信号すべてを読み込めることを確認しました。

`+ams_stats` は、確定した同期の回数、早い変化による解き直しの回数、遅れた書き込みの回数、時刻 0 で解いた回数、VPI コールバックで費やした時間を報告します。比較テストは、各実行のコールバック時間の合計を同期回数で割った値の中央値を報告します。この時間にはアナログの求解、スケジューリング、初期化が含まれ、コールバックとコールバックの間のホストの実行は含まれません。

### 2026-12-03 の結果

macOS arm64 のリリースビルドで、kirimasim 0.4.0（`042c95bf5648`）、安定版の Icarus Verilog 13.0、[コミット 3ba997f](https://github.com/kurochan001/kirimaspice/commit/3ba997fca057feceb1740934079cfe4fc88e4682) の kirimaspice C API を使いました。各ホストで各回路を 5 回ずつ実行しました。すべてのデジタル遷移が 1 ps の刻みで一致しました。

- 1 MHz の正弦波は、1 周期目に目盛り 40,216 と 459,785 で 0.25 V を横切りました。解析解の交差時刻は 40,215.31 ps と 459,784.69 ps です。同期は 504 回でした。同期 1 回あたりの平均コールバック時間（5 回の実行の中央値）は、kirimasim で 11.122 µs、Icarus で 8.669 µs でした。
- シュミット RC 発振器の周期の実測値は 2,197,226 ps でした。1 kΩ、1 nF、しきい値 0.25 V と 0.75 V では、解析解の周期は 2 RC ln(3)、すなわち 2,197,224.58 ps です。8,007 回の同期の平均は、それぞれ 24.605 µs と 5.807 µs でした。
- SAR は、順に与えた 8 つのコード中点の入力電圧を、コード 0〜7 に変換しました。確定した同期は 262 回、早い D/A 変化による区間の解き直しは 33 回でした。同期 1 回あたりのコールバック時間は、それぞれ 35.932 µs と 30.801 µs でした。

3 回路すべてで、両ホストとも遅れた書き込みは 0 回でした。時間の値はこの手元での実行のもので、アナログソルバの処理を含みます。

### 2026-12-03 の OS をまたいだ検証

macOS 27.2.1 arm64 と Ubuntu 24.04.5 aarch64 で、両方の CTest スイートが通りました。どちらも kirimasim 0.4.0（`e8812898f6c5`）、安定版の Icarus Verilog 13.0、[kirimaspice `9b1e259`](https://github.com/kurochan001/kirimaspice/commit/9b1e2595dd03f95deba0005839f45b2773d34fa6)、ブリッジの `595606b` を使いました。

| 回路 | ホストごとの観測数 | 両プラットフォームでの結果 |
| --- | ---: | --- |
| 実数値の電圧源 1 個の RC | 322 | 指数応答に対するコンデンサ電圧の最大誤差は 3.51 µV |
| 実数値の電圧源 2 個の RC | 300 | 両方の電圧源が同じスロットで落ち着いた値をとった。コンデンサ電圧の最大誤差は 6.14 µV |
| 双方向 GPIO | pad と sense の遷移が各 3 回 | 解放した pad が 2,687,008 ps で立ち上がりのしきい値を横切った |

報告された時刻と電圧は、両ホストとも OS の間で一致しました。正弦波比較器、発振器、SAR ADC も同じデジタル波形を出しました。kirimasim の各実行で得た 7 個の FST ファイルを読むと、遷移時刻、デジタル値、double の値が OS の間で同一でした。

## ライセンス

Apache License 2.0 with LLVM Exceptions（`Apache-2.0 WITH LLVM-exception`）です。[正式な LICENSE](LICENSE) と[日本語参照訳](LICENSE.ja.md)を参照してください。
