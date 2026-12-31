# kirimasim-ams ユーザーマニュアル

[English](USER_MANUAL.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

このマニュアルでは、kirimasim-ams のビルド、SystemVerilog と SPICE ネットリストのつなぎ方、実行、結果の読み方を説明します。2026-12-05 に、コミット `df22dc8` のソースを読んで書き、2026-12-05 と 2026-12-06 に、刻みの格子の修正（[issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)）、ITL5、kirimasim での長い実行、`+ams_delta` の倍率、粗い目盛り、図について改訂し、2026-12-06 にコミット `8a3a80d` のソースと照らし直しました。示している出力は、README の 2026-12-03 と 2026-12-05 の検証と、CI のテストが確かめているものです。改訂のために実行したことは[レビューの記録](notes/review-2026-12-05.ja.md)にあります。

plusarg、境界素子のパラメータ、診断メッセージを引くときは[リファレンスマニュアル](REFERENCE_MANUAL.ja.md)を使ってください。用語は[用語集](GLOSSARY.ja.md)に、よくある質問は [FAQ](FAQ.ja.md) にあります。

## 目次

- [何をするプラグインか](#何をするプラグインか)
- [必要なもの](#必要なもの)
- [ビルド](#ビルド)
- [最初のシミュレーション](#最初のシミュレーション)
- [回路をつなぐ](#回路をつなぐ)
- [アナログ電圧を読んで記録する](#アナログ電圧を読んで記録する)
- [HDL から電圧源を動かす](#hdl-から電圧源を動かす)
- [双方向 GPIO をつなぐ](#双方向-gpio-をつなぐ)
- [時間の扱い](#時間の扱い)
- [速さを見る](#速さを見る)
- [テストを走らせる](#テストを走らせる)
- [困ったとき](#困ったとき)
- [問題を報告する](#問題を報告する)

## 何をするプラグインか

kirimasim-ams は、HDL シミュレータに読み込む VPI プラグイン `kirimasim_ams.vpi` です。プラグインを読み込む HDL シミュレータを、この文書では[ホスト](GLOSSARY.ja.md#host)と呼びます。ホストは kirimasim か Icarus Verilog 13.0 で、どちらにも同じプラグインを使えます。

プラグインは kirimaspice の共有ライブラリをリンクし、ネットリストの過渡解析を、ホストの時間に合わせて少しずつ進めます。HDL とアナログ回路の間では、次の 4 種類の値をやり取りできます。

| | 論理値（1 ビット） | 実数（V） |
| --- | --- | --- |
| HDL → アナログ | ネットリストの `dac_bridge` | `+ams_drive=<電圧源>:<変数>` |
| アナログ → HDL | ネットリストの `adc_bridge` | `+ams_probe=<節点>:<変数>` |

波形ファイルを書くのはホストです。アナログの電圧を `real` 変数に書き込めば、デジタルの信号と同じ波形ファイルに入ります。

![デジタルホスト（kirimasim または Icarus Verilog）が kirimasim_ams.vpi を読み込む。ネットリストで名前を指定した 1 ビットの HDL 信号が dac_bridge の入力を駆動し、adc_bridge の出力を受け取る。real 変数で独立 DC 電源を駆動し、別の real 変数でノード電圧を受け取れる。波形はホストが記録する。](diagrams/bridge-overview.ja.svg)

## 必要なもの

- C++23 のコンパイラと、kirimaspice と同じ CMake 3.25 以上。テストのために kirimasim 0.5.0 をビルドするには、CMake 3.28 と Ninja が要ります。CI は Ubuntu 24.04 の GCC と macOS 26 の Apple clang を使っています。
- kirimaspice の C API（`transient-api` コンポーネント）。電圧源の API を使うので、kirimaspice のコミット `4160b11` 以降が必要です。kirimaspice は SuiteSparse を使うので、実行時にローダーがそれを見つけられる必要があります。
- VPI のヘッダー `vpi_user.h`。kirimasim の `src/kernel/include` にあるものを使います。
- ホストとして kirimasim か Icarus Verilog 13.0。Ubuntu 24.04 のパッケージは Icarus Verilog 12.0 で、Homebrew の formula は新しいリリースに移るので、CI はどちらのランナーでもタグ `v13_0` のコミットから、macOS 27 の SDK が必要とする上流のあとの include を加えてビルドしています（[CI の定義](../.github/workflows/build-test.yml)）。
- テストには Python 3.12 以上 が要ります。ホスト間の比較には kirimasim と Icarus Verilog 13.0 の両方、FST のテストには zlib と kirimasim がビルドする libfst が要ります。

## ビルド

kirimasim、kirimaspice、kirimasim-ams のソースディレクトリが並んでいて、kirimaspice がビルド済みとします。kirimasim-ams のディレクトリで次を実行します。

```sh
cmake --build ../kirimaspice/build --target kirimaspice_c
cmake --install ../kirimaspice/build --component transient-api --prefix "$PWD/build/spice"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$PWD/build/spice" \
  -DVPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include"
cmake --build build
```

`build/kirimasim_ams.vpi` ができます。CMake が kirimaspice のヘッダーやライブラリを見つけられないときは、キャッシュ変数で直接指定します（[ビルドのオプション](REFERENCE_MANUAL.ja.md#ビルドのオプション)）。

実行時には、ホストのローダーが `kirimaspice_c` の共有ライブラリと SuiteSparse を見つけられる必要があります。CI は kirimaspice を `-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=ON` で構成し、インストールしたライブラリにリンク先のディレクトリを残しています。

![kirimaspice、kirimasim-ams、kirimasim を並べて置く。kirimaspice で kirimaspice_c をビルドし、transient-api コンポーネントを kirimasim-ams/build/spice にインストールする。CMake はそれを CMAKE_PREFIX_PATH で、kirimasim の vpi_user.h を VPI_INCLUDE_DIR で見つけ、build/kirimasim_ams.vpi をビルドする。実行時には kirimasim か vvp がプラグインを読み込み、プラグインが libkirimaspice_c と SuiteSparse を読み込む。](diagrams/build-layout.ja.svg)

## 最初のシミュレーション

リポジトリの `tests/` にある正弦波の比較器を動かします。ネットリストは、振幅 1 V、1 MHz の正弦波を、しきい値 0.25 V の A/D で論理値にします。

```spice
Sine comparator, 1 MHz, 0.25 V rising threshold
Vwave v 0 SIN(0 1 1MEG)
Aread [v] [sense] adc
.model adc adc_bridge(in_low=.25 in_high=.25 cross_tol=.1p rise_delay=0 fall_delay=0)
.tran 4n 2u
.end
```

`Aread` の行が境界素子です。アナログ節点 `v` を読み、その論理値をデジタル信号 `sense` に書きます。SystemVerilog 側は、その値を受ける 1 ビットの変数を持つだけです。

```systemverilog
`timescale 1ps/1ps
module top;
  reg Sense;
  always @(Sense) $display("sample %0d %b", $time, Sense);
endmodule
```

ネットリストの `sense` と HDL の `Sense` は、大文字と小文字を区別せずに対応します。kirimasim では次のように実行します。

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/sine.sv \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

Icarus Verilog では、コンパイルしてから `vvp` にプラグインを読み込ませます。

```sh
iverilog -g2012 -s top -o build/sine.vvp tests/sine.sv
vvp -Mbuild -mkirimasim_ams build/sine.vvp \
  +ams_netlist=tests/sine.cir +ams_scope=top +ams_stats
```

どちらのホストでも、`sense` の変化は次の時刻に出ます。

```text
sample 0 0
sample 40216 1
sample 459785 0
sample 1040216 1
sample 1459785 0
```

最初の立ち上がりの解析解は asin(0.25)/(2π·1 MHz) ≈ 40,215.31 ps で、ブリッジはアナログの交差時刻を 1 ps の目盛りに切り上げて通知します。アナログの終了時刻 2 µs に達すると、ブリッジがホストの実行を終えます。`+ams_stats` を付けたので、最後に次の形の行が出ます。

```text
ams_stats syncs=504 retakes=0 late=0 op=1 callback_us=...
```

`syncs` は確定したアナログの点の数、`callback_us` はブリッジのコールバックに使った実時間です（[統計の出力](REFERENCE_MANUAL.ja.md#統計の出力)）。

## 回路をつなぐ

### ネットリストに境界素子を書く

ネットリストには固定ステップの `.tran` を 1 つ書きます。`.STEP` や複数の温度のようなスイープは使えません。アナログのステップは `.tran` の刻みで、ブリッジはそのステップごとに、時間精度がステップより粗いときは目盛りごとに、ホストと時刻を合わせます。

デジタルとアナログの境目には、ngspice と同じ形の `A` 素子を置きます。

```spice
Adrive [b2 b1 b0] [v2 v1 v0] dac
Acompare [err] [above] adc
.model dac dac_bridge(t_rise=0 t_fall=0)
.model adc adc_bridge(in_low=0 in_high=0 rise_delay=.5n fall_delay=.5n cross_tol=.1p)
```

- `dac_bridge` は、左の角かっこのデジタル信号を、右の角かっこのアナログ節点の電圧にします。0 と 1 は `out_low` と `out_high`、X は `out_undef`、Z は高い抵抗を通して節点を放します。
- `adc_bridge` は、左のアナログ節点の電圧を、右のデジタル信号の論理値にします。しきい値の決め方と遅延は `in_low`、`in_high`、`rise_delay`、`fall_delay` で決めます。
- 2 つの角かっこの中は同じ数で、書いた順に対応します。

![X の受け渡しのケースを 9 ns にわたって示す。D/A の入力 d は X で始まり、1 ns で 0、3 ns で 1、5 ns で X、7 ns で 0 になる。節点は out_undef の 0.5 V から始まり、t_rise または t_fall の 1 ns でフルスイングする傾きで動く。しきい値 0.25 V と 0.75 V の A/D の出力 q は、その間では X になる。0 で X、1.25 ns で 0、3.25 ns で X、3.75 ns で 1、5.25 ns で X、7.25 ns で 0。](diagrams/boundary-x.ja.svg)

パラメータの既定値と、しきい値の間での振る舞いは[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#境界素子)にあります。

### HDL 側を用意する

`+ams_scope` で、つなぐ信号をすべて含むモジュールのインスタンスを 1 つ選びます。ネットリストに書いたデジタル信号の名前は、そのインスタンスの直下にある名前と、ASCII の大文字小文字を区別せずに照合します。

| ネットリストでの役割 | HDL 側に置くもの |
| --- | --- |
| `dac_bridge` の入力 | 1 ビットのネットか `reg`（`logic`）変数 |
| `adc_bridge` の出力 | 1 ビットの書き込み可能な変数（`reg`） |

A/D の結果をネットや DUT の入力に渡すときは、受け取った `reg` を継続代入でつなぎます。テストで確かめているのは `reg` と、`logic_vars` のケースで両方の役割に使っている SystemVerilog の `logic` 変数です。両ホストとも、`logic` 変数の VPI の型は `reg` と同じです。

つなげるのは 1 ビットのオブジェクトだけです。ベクタは、スコープの中でビットごとの `wire` に分けます。

```systemverilog
reg above;
reg [2:0] trial;
wire b2 = trial[2];
wire b1 = trial[1];
wire b0 = trial[0];
```

DUT の中の信号をつなぐときも、スコープに 1 ビットのネットか変数を置き、ポートや継続代入で DUT とつなぎます。

### 実行する

kirimasim では `--vpi` でプラグインのパスを渡し、残りの引数に plusarg を並べます。

```sh
kirimasim --top=top --vpi=./build/kirimasim_ams.vpi design.sv tb.sv \
  +ams_netlist=circuit.cir +ams_scope=top
```

Icarus Verilog では、`-M` にプラグインのディレクトリ、`-m` に拡張子を除いた名前を渡します。

```sh
iverilog -g2012 -s top -o build/sim.vvp design.sv tb.sv
vvp -Mbuild -mkirimasim_ams build/sim.vvp +ams_netlist=circuit.cir +ams_scope=top
```

## アナログ電圧を読んで記録する

スコープの中に `real` 変数を宣言し、読みたい節点ごとに `+ams_probe=<節点>:<変数>` を指定します。ブリッジは、動作点と、確定したアナログの点ごとに、その節点の電圧を変数に書きます。節点 `0` と `gnd` はグラウンドで、常に 0 V です。

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi --wave=build/rc.fst tests/wave.sv \
  +ams_netlist=tests/wave.cir +ams_scope=top \
  +ams_probe=source:wave_source +ams_probe=cap:wave_cap
surfer build/rc.fst --command-file tests/wave.sucl
```

`--wave` の拡張子を `.vcd` にすると VCD で書きます。Surfer では、2 本の電圧とデジタルのマーカーが同じ時間軸に並びます。

`+ams_delta=<電圧>` を付けると、前回書いた値との差がその電圧を超えたときだけ書き直します。差がちょうどその値のときは書きません。書く回数が減るだけで、ホストとの同期の回数は変わりません。電圧には、ネットリストと同じように倍率を付けられます。`+ams_delta=10m` と `+ams_delta=10mV` は 0.01 V です。

![電圧プローブのケースで、コンデンサのプローブは確定したアナログの点（1 s の刻みごとと、2.5 s と 6.5 s の D/A の変化）の値を受け取り、次の点まで保つので、PWL の電源の下で階段になる。+ams_delta=0.25 では、書き込みは 0 s と 3 s の 2 回だけになる。](diagrams/probe-writes.ja.svg)

エラボレーションで使われない変数を消すホストでは、プローブの変数を HDL のどこかで参照しておいてください。参照がないと、ブリッジがその変数を見つけられません。`tests/wave.sv` は `always @(wave_cap)` で参照しています。

## HDL から電圧源を動かす

`+ams_drive=<電圧源>:<変数>` で、ネットリストの独立 DC 電圧源の電圧を `real` 変数の値（V）にします。

```systemverilog
module top;
  real stimulus, cap, source;
  initial begin
    stimulus = 0.75;
    #12345 stimulus = -0.25;
    #700000 stimulus = 1.5;
  end
endmodule
```

```sh
kirimasim --vpi=./build/kirimasim_ams.vpi tests/real_drive.sv \
  +ams_netlist=tests/real_drive.cir +ams_scope=top \
  +ams_drive=Vbias:stimulus +ams_probe=cap:cap +ams_probe=src:source
```

![HDL の real 変数 stimulus が +ams_drive で DC 電源 Vbias を駆動し、+ams_probe がノード cap の電圧を real 変数 cap に書く。stimulus は、ネットリストが 9 V でも動作点では 0.75 V で、12,345 ps から −0.25 V、712,345 ps から 1.5 V になる。コンデンサは時定数 1 µs で各段に追従する。](diagrams/real-drive.ja.svg)

- 変数の初期値が動作点に入ります。`tests/real_drive.cir` の `Vbias` は 9 V と書いてありますが、動作点の電圧は HDL の 0.75 V です。
- その後の変化は、そのタイムスロットで落ち着いた値を使い、その時刻から積分をやり直します。電圧は階段状に変わります。
- 動かせるのは、過渡解析の波形（`PULSE`、`SIN`、`PWL` など）を持たない DC の電圧源だけです。1 つの電圧源を動かせる変数は 1 つです。1 つの変数で複数の電圧源を動かすことはできます。

## 双方向 GPIO をつなぐ

`rtl/kirimasim_ams_gpio.sv` のモジュールを使うと、DUT の `inout` ピンをアナログのバスにつなげます。DUT のピンをモジュールの `pad` に、出力イネーブルを `output_enable` につなぎ、`+ams_scope` にこのモジュールのインスタンスを指定します。

![pad は複数のデジタルドライバが共有する。output_enable が立っている間、ヘルパーは解決後の pad を drive から D/A に渡し、それ以外は Z を渡す。A/D の結果 sense は弱い強度で pad に戻る。例のネットリストでは、D/A の先のアナログのバスに 1 kΩ の直列抵抗、1 kΩ のプルアップ、1 nF の負荷がある。](diagrams/gpio-helper.ja.svg)

```systemverilog
tri pad;
reg enable, data;
assign pad = enable ? data : 1'bz;
kirimasim_ams_gpio io(.pad(pad), .output_enable(enable));
```

ネットリストでは、D/A の入力に `drive`、A/D の出力に `sense` という名前を使います。

```spice
Adrive [drive] [out] dv
Rseries out bus 1k
Asense [bus] [sense] av
```

```sh
kirimasim --top=top --vpi=./build/kirimasim_ams.vpi \
  rtl/kirimasim_ams_gpio.sv tests/gpio.sv \
  +ams_netlist=tests/gpio.cir +ams_scope=top.io
```

- 複数のデジタルドライバが `pad` を共有するときは、どれかが駆動している間は必ずイネーブルを立ててください。駆動中のドライバは、通常以上の駆動強度が必要です。
- イネーブル中は解決後の `pad` の値を D/A に渡し、解放すると D/A に Z を渡します。
- A/D の結果は、弱い駆動強度で常に `pad` に戻ります。受信側はいつでもアナログの読み戻しを使えます。

この例では、解放した `pad` がプルアップで充電され、両ホストとも 2,687,008 ps で 1 になりました。解析解は 2,687,006.74 ps です。

## 時間の扱い

- ブリッジの時刻の単位は、デザイン全体でいちばん細かい時間精度です。A/D の変化の時刻は、アナログの交差時刻に遅延を足し、この単位に切り上げてから HDL に書きます。交差の時刻を細かく見たいときは、`timeprecision` を細かくします。
- アナログの時刻が[目盛り](GLOSSARY.ja.md#tick)から数 ulp 以内なら、その目盛りとして扱います。`.tran` の刻みは目盛りの整数倍にしてください。そうすると、D/A の変化、A/D の交差、電源のブレークポイントで加わる点を除いて、アナログの点は刻みの格子の上に残ります。刻みが目盛りの整数倍でなくても動きますが、点ごとに短いアナログのステップがもう 1 つ入り、次の目盛りまで進みます。
- 時刻 0 では、HDL の駆動値で動作点を解き、A/D の値を書き込みます。その値で D/A の入力が変われば、同じ時刻でもう一度解きます。64 回解いても落ち着かなければ、エラーで終わります。
- 1 つのタイムスロットの中で D/A の入力が何度変わっても、アナログ側に届くのはスロットの終わりの値です。幅 0 のパルスは届きません。
- アナログの終了時刻（`.tran` の終了時刻）に達すると、ブリッジがホストの実行を終えます。HDL を長く動かしたいときは、`.tran` の終了時刻を十分に長くしてください。
- HDL が先に終わったときは、その時刻までアナログ側を確定し、プローブに書いてから終わります。

![アナログ電圧は 2 つの目盛りの間の tc で in_high を横切り、その時刻は cross_tol 以内に絞られる。アナログの点は次の目盛り T₁ で確定する。イベントの時刻は、tc に rise_delay を足して目盛りに切り上げた Tₑ。T₁ でブリッジは Tₑ − T₁ の伝送遅延を付けて書き、HDL は Tₑ で新しい値を見る。](diagrams/ad-event-timing.ja.svg)

同期の手順は README の[タイミング図](../README.ja.md#正弦波比較器を動かす)と、[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#時間と同期の規則)にあります。

![HDL の時刻は T₀ から右に進む。cbReadOnlySynch でブリッジは落ち着いた値を与え、アナログセッションを T₁ まで仮に計算する。それより前の Tₓ で D/A 入力が変わると、cbReadWriteSynch が T₁ のコールバックを取り消し、T₀ から Tₓ までを古い駆動値で解き直して確定する。続く Tₓ の cbReadOnlySynch が新しい値を与える。](diagrams/bridge-sync.ja.svg)

## 速さを見る

`+ams_stats` を付けると、終了時に同期の回数とコールバックの時間が出ます。

- ブリッジは、アナログのステップごとにホストと同期します。時間精度が刻みより粗いときは、目盛りごとに 1 回です。同期の回数はおよそ `.tran` の終了時刻を刻みで割った数で、A/D の交差や D/A の変化があるとその分増えます。正弦波の比較器では 2 µs ÷ 4 ns = 500 に対して 504 回でした。
- 精度が許すなら `.tran` の刻みを大きくすると、同期が減ります。A/D の交差の位置は刻みとは別に `cross_tol` で求めます。
- クロックごとに変わる信号を D/A につなぐと、変化のたびに解き直しが起きます。アナログ側が必要としない信号は D/A につながないでください。
- `+ams_delta` は書き込みを減らしますが、同期の回数は減らしません。
- kirimaspice は、過渡解析のアナログのステップが ITL5 回（既定は 100,000 回）に達すると止まります。点がそれより多い実行では、ネットリストに `.options itl5=<n>` を書きます。`n` はアナログのステップの数より大きくします。ステップの数は、`.tran` の終了時刻を刻みで割った数に、D/A の変化、D/A のランプの終わり、A/D の交差、電源のブレークポイントごとに 1 つ、刻みが目盛りの整数倍でなければ点ごとにもう 1 つ短いステップを足した数です。`grid` のケースは、530 点に 540 を許しています。上限に達すると、`transient step failed; rollback before retry` で終わります（[困ったとき](#困ったとき)）。
- kirimasim では、実行が進むほどプローブの書き込み 1 回が遅くなります（[kirimasim#198](https://github.com/kurochan001/kirimasim/issues/198)）。そのため、下の表のとおり、プローブのある長い実行は Icarus Verilog よりずっと遅くなります。この issue が直るまで、kirimasim で長く実行するときは `+ams_delta` を使うか、プローブを減らしてください。

同期 80,000 回の実行 1 回にかかった実時間です。10 ns ごとに切り替わる D/A の先に RC がある回路を、Ubuntu 24.04.5 x86-64 と `main` の kirimasim 0.5.0（`0b725ee0`）で 3 回実行した中央値です（[測定](notes/review-2026-12-05.ja.md#kirimasim-での長い実行)）。

| 実行 | kirimasim 0.5.0 | Icarus Verilog 13.0 |
| --- | ---: | ---: |
| プローブなし | 0.63 秒 | 0.26 秒 |
| プローブ 1 個 | 38.55 秒 | 0.17 秒 |
| プローブ 1 個、`+ams_delta=0.01` | 0.88 秒 | 測っていない |

## テストを走らせる

`tests/compare.py` は、同じプラグインを kirimasim と Icarus Verilog 13.0 の両方で動かし、観測を比べます。

```sh
python3 tests/compare.py --plugin build/kirimasim_ams.vpi \
  --kirimasim kirimasim --iverilog iverilog --vvp vvp \
  --output build/comparison --repeat 5
```

CMake に kirimasim と libfst の場所を渡し、Python 3.12 以上、`iverilog`、`vvp`、zlib が見つかると、CTest に 2 つのスイートが登録されます。

```sh
cmake -S . -B build \
  -DKIRIMASIM_EXECUTABLE="$PWD/../kirimasim/build/dev/src/driver/kirimasim" \
  -DFST_INCLUDE_DIR="$PWD/../kirimasim/build/dev/_deps/libfst-src/src" \
  -DFST_LIBRARY="$PWD/../kirimasim/build/dev/libkirimasim_fstapi.a"
cmake --build build
ctest --test-dir build --no-tests=error --output-on-failure
```

パスは手元のチェックアウトのものに置き換えてください。ケースの一覧は README の[ブリッジを検証する](../README.ja.md#ブリッジを検証する)にあります。

`python3 tools/check_docs.py` は文書を確かめます。相対リンク、GitHub のこのリポジトリの `main` へのリンク、アンカーが実在すること（コードの中は除く）、日本語訳の行数が英語の文書と同じこと（ライセンスの読むための写しは見出しが同じこと）、英語の文書が日本語の文書にリンクしないことです。Python 3 だけで動き、CI は既知の誤りを仕込んで確かめる `--self-test` のあとで実行します。

## 困ったとき

ブリッジのエラーは `kirimasim-ams: error at tick <時刻>: <メッセージ>` の形で出ます。主なものと対処です。全部の一覧は[リファレンスマニュアル](REFERENCE_MANUAL.ja.md#診断メッセージ)にあります。

| メッセージ | 対処 |
| --- | --- |
| `supply +ams_netlist=<path> and +ams_scope=<module>` | 2 つの plusarg を両方渡す |
| `module scope not found: <スコープ>` | `top.io` のように、モジュールのインスタンスの階層名を書く |
| `no signal <スコープ>.<名前>` | ネットリストの名前の信号をスコープの直下に置く。ベクタの一部やビット選択は使えない |
| `bridge pin must be one bit: <名前>` | 1 ビットの `wire` に分ける |
| `A/D output must be a writable variable: <名前>` | `reg` で受けて、継続代入で渡す |
| `ambiguous case-insensitive name: <名前>` | 大文字小文字だけが違う名前を、スコープの中で 1 つにする |
| `a constant independent voltage source is required: <電源>` | `+ams_drive` には、過渡解析の波形を持たない DC の電圧源を指定する |
| `mixed-signal operating point did not settle in 64 iterations` | 時刻 0 で D/A と A/D の間に安定な点のない帰還がある。初期値か回路を見直す |
| `a session requires one .TRAN without a sweep` | `.tran` を 1 つにし、`.STEP` や複数の温度を外す |
| `transient step failed; rollback before retry` | kirimaspice がアナログのステップを進められなかった。理由は、すぐ上に出る kirimaspice の `[error]` の行にある。`Transient analysis exceeded ITL5 limit` なら、ITL5 を超えるステップ数が要る実行なので、ネットリストに `.options itl5=<n>` を足す（[速さを見る](#速さを見る)） |

ほかによくあることです。

- エラーなのにホストの終了コードが 0 になることがあります。VPI から終了を要求しても、ホストが正常に終わることがあるためです。スクリプトで判定するときは、ログに `kirimasim-ams: error` があるかを調べてください。
- `+ams_` で始まる plusarg を打ち間違えても、エラーにはならず無視されます。
- HDL がすぐに終わるときは、`.tran` の終了時刻が短すぎないか確かめてください。
- プラグインを読み込めないときは、`kirimaspice_c` と SuiteSparse の共有ライブラリをローダーが見つけられるか確かめてください。

## 問題を報告する

GitHub の Issue を不具合の報告のフォームから作り、次のものを添えてください。

- kirimasim-ams、kirimasim、kirimaspice のコミット
- ホストとその版（`kirimasim --version`、`iverilog -V`）と OS
- ネットリスト、SystemVerilog のソース、コマンドライン
- `+ams_stats` を付けて実行したログ
