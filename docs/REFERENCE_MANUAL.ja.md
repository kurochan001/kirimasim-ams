# kirimasim-ams リファレンスマニュアル

[English](REFERENCE_MANUAL.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

VPI プラグイン `kirimasim_ams.vpi` の plusarg、ネットリストと HDL への要件、同期の規則、出力、診断メッセージ、ビルドのオプションのリファレンスです。2026-12-05 に、コミット `df22dc8` のソースを読んで書き、2026-12-05 と 2026-12-06 に、刻みの格子の修正（[issue #1](https://github.com/kurochan001/kirimasim-ams/issues/1)）、ITL5、`+ams_delta` の倍率、新しい診断とそのテスト、図について改訂し、2026-12-06 にコミット `8a3a80d` のソースと照らし直しました。境界素子の既定値は kirimaspice `60c52d5` の [NETLIST_CONVENTIONS](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.ja.md#6-混合信号の境界素子) によります。コードを読んだだけで、テストで確かめていない項目には、そう書いてあります。

使い方の手引きは[ユーザーマニュアル](USER_MANUAL.ja.md)に、用語は[用語集](GLOSSARY.ja.md)にあります。

## 目次

- [プラグインの読み込み](#プラグインの読み込み)
- [plusarg](#plusarg)
- [ネットリストへの要件](#ネットリストへの要件)
- [境界素子](#境界素子)
- [HDL への要件](#hdl-への要件)
- [GPIO のヘルパーモジュール](#gpio-のヘルパーモジュール)
- [時間と同期の規則](#時間と同期の規則)
- [VPI コールバック](#vpi-コールバック)
- [統計の出力](#統計の出力)
- [診断メッセージ](#診断メッセージ)
- [ビルドのオプション](#ビルドのオプション)
- [テストのスクリプト](#テストのスクリプト)
- [ソースファイル](#ソースファイル)

## プラグインの読み込み

プラグインは `vlog_startup_routines` を公開する VPI ライブラリで、ファイル名は `kirimasim_ams.vpi` です。起動時に `cbStartOfSimulation` と `cbEndOfSimulation` を登録します。

| ホスト | 読み込み方 |
| --- | --- |
| kirimasim | `kirimasim --vpi=<プラグインのパス> <ソース>... <plusarg>...` |
| Icarus Verilog 13.0 | `iverilog -g2012 -s <トップ> -o <ファイル>.vvp <ソース>...` の後、`vvp -M<プラグインのディレクトリ> -mkirimasim_ams <ファイル>.vvp <plusarg>...` |

plusarg は `vpi_get_vlog_info` で読みます。macOS では、`vvp` がプラグインを外した後もスレッドローカル変数の後始末が動くので、ブリッジは kirimaspice のライブラリをプロセスの終わりまでメモリに残します。

## plusarg

| plusarg | 必須 | 値 | 何度も指定したとき |
| --- | --- | --- | --- |
| `+ams_netlist=<パス>` | 必須 | kirimaspice のネットリストのファイル。`.include` はネットリストの場所から解決する | 最後の指定を使う |
| `+ams_scope=<階層名>` | 必須 | つなぐ信号をすべて含むモジュールのインスタンス。`top`、`top.io` | 最後の指定を使う |
| `+ams_probe=<節点>:<変数>` | 任意 | 節点の電圧を `real` 変数に書く | 指定ごとに 1 本のプローブ。同じ変数への 2 本目と、`+ams_drive` の変数へのプローブはエラー |
| `+ams_delta=<電圧>` | 任意 | プローブの書き直しの幅（V）。0 以上の有限の数で、`250m` のような倍率を付けてもよい | 最後の指定を使う |
| `+ams_drive=<電圧源>:<変数>` | 任意 | `real` 変数の値で独立 DC 電圧源を駆動する | 指定ごとに 1 つの電圧源。同じ電圧源への 2 つ目はエラー |
| `+ams_stats` | 任意 | なし。終了時に統計を出す | — |

- `+ams_probe` と `+ams_drive` は、値を最後の `:` で区切ります。左は大文字小文字を区別しない名前として扱います。
- `+ams_delta` の値は、kirimaspice の[倍率の決まり](https://github.com/kurochan001/kirimaspice/blob/main/docs/spec/NETLIST_CONVENTIONS.ja.md#1-倍率の接尾辞)で読みます。数のあとには英字だけを書けます。英字の先頭の倍率（`T`、`G`、`MEG`、`K`、`MIL`、`M`、`U`、`N`、`P`、`F`、`A`。大文字と小文字は区別しない）を数に掛け、残りの英字は単位として無視します。`M` はミリ、`MEG` はメガなので、`250m`、`250mV`、`0.25` は同じ値です。数は C++ の `std::from_chars` で読み、ロケールに左右されません。数で始まらない値、数のあとに英字以外がある値はエラーです。16 進の数、`inf`、`nan` もエラーです。
- `+ams_` で始まっていても、上の 6 つ以外は読みません。打ち間違いはエラーにならず、無視されます。
- `+ams_stats` は、ちょうどこの文字列のときだけ効きます。

## ネットリストへの要件

ネットリストは kirimaspice が読み、過渡解析のセッションとして開きます。

- 固定ステップの `.tran` が 1 つ必要です。`.tran` がない、`.STEP` のスイープがある、温度が複数あるときは、`a session requires one .TRAN without a sweep` で終わります。
- kirimaspice の可変刻みが有効なら、`a session requires fixed-step integration` で終わります。有効にできるのは kirimaspice の C++ API だけです。kirimaspice `60c52d5` と `9d2218c` では、ネットリストの文やオプションでは有効にならないため、ブリッジに渡すネットリストはこのメッセージに届きません。
- アナログのステップは `.tran` の刻みです。D/A の変化、D/A のランプの終わり、A/D の交差、電源のブレークポイント、ホストの目盛りに合わせるために、それより短いステップが入ることがあります。
- kirimaspice が 1 回の実行で進めるアナログのステップは ITL5 回までです。既定は 100,000 回で、`.options itl5=<n>` で変えられます。上の短いステップも 1 回に数えます。巻き戻したステップは数えません。上限に達すると、`transient step failed; rollback before retry` で終わります。
- `uic` は使えます（`tests/oscillator.cir`）。開始時刻を指定した `.tran` はテストにありません。
- `A` 素子を含むネットリストを `kirimaspice` だけで実行すると、`<素子名> requires a mixed-signal session` の入力エラーになります。

## 境界素子

境界素子は `A<名前> [<入力>...] [<出力>...] <モデル名>` の形で書き、`.model` で `dac_bridge` か `adc_bridge` を選びます。2 つの角かっこの中は同じ数の空でない列で、書いた順に対応します。デジタル信号の名前は大文字小文字を区別せず、アナログ節点の名前とは別に扱います。

### `dac_bridge`（デジタル → アナログ）

入力はデジタル信号、出力はアナログ節点です。

| パラメータ | 既定値 | 意味 |
| --- | --- | --- |
| `out_low` | 0 V | 0 のときの電圧 |
| `out_high` | 1 V | 1 のときの電圧 |
| `out_undef` | `out_low` と `out_high` の中点 | X のときの電圧 |
| `t_rise` | 1 ns | 全振幅の立ち上がり時間 |
| `t_fall` | 1 ns | 全振幅の立ち下がり時間 |
| `input_load` | 1 pF | デジタル端子の入力負荷 |
| `r_z` | 1 TΩ | Z のときに出力を接地する抵抗（kirimaspice の拡張） |

ランプの途中で入力が変わると、その時点の電圧から、全振幅のときと同じ傾きで変わります。

### `adc_bridge`（アナログ → デジタル）

入力はアナログ節点、出力はデジタル信号です。

| パラメータ | 既定値 | 意味 |
| --- | --- | --- |
| `in_low` | 0.1 V | 0 にするしきい値 |
| `in_high` | 0.9 V | 1 にするしきい値 |
| `rise_delay` | 1 ns | 1 になる変化に足す伝搬遅延 |
| `fall_delay` | 1 ns | 0 になる変化に足す伝搬遅延 |
| `cross_tol` | 1 ps | 交差時刻を挟む区間の幅（kirimaspice の拡張） |

- `in_low` < `in_high` のとき：`in_high` 以上で 1、`in_low` 以下で 0、その間で X です。
- 2 つのしきい値が等しいとき：入力がそれに等しければ 1 です。
- `in_low` > `in_high` のとき：ヒステリシスになり、大きい方のしきい値以上で 1、小さい方以下で 0 に切り替わり、その間では直前の値を保ちます。最初から間にあるときは 0 です。

![入力電圧に対する A/D の出力。in_low が in_high より小さいとき（X の受け渡しのケース）は、in_low 以下で 0、その間で X、in_high 以上で 1。しきい値が等しいとき（正弦波の比較器）は、等しい入力が 1 になる。in_low が in_high より大きいとき（RC 発振器）は、大きい方のしきい値以上で 1 に、小さい方以下で 0 に切り替わり、その間では値を保つ。](diagrams/adc-thresholds.ja.svg)

1 つのデジタル信号に 2 つの A/D 出力をつなぐと、`multiple A/D drivers for <信号>` で終わります。

![X の受け渡しのケースを 9 ns にわたって示す。D/A の入力 d は X で始まり、1 ns で 0、3 ns で 1、5 ns で X、7 ns で 0 になる。節点は out_undef の 0.5 V から始まり、t_rise または t_fall の 1 ns でフルスイングする傾きで動く。しきい値 0.25 V と 0.75 V の A/D の出力 q は、その間では X になる。0 で X、1.25 ns で 0、3.25 ns で X、3.75 ns で 1、5.25 ns で X、7.25 ns で 0。](diagrams/boundary-x.ja.svg)

## HDL への要件

### スコープ

`+ams_scope` の名前を `vpi_handle_by_name` で引き、その型がモジュール（`vpiModule`）であることを求めます。インターフェースなど、モジュール以外のインスタンスは使えません。

ブリッジは、スコープの直下にある次の種類のオブジェクトを集め、名前を ASCII の小文字にそろえて引けるようにします。

| VPI の種類 | 主な宣言 |
| --- | --- |
| `vpiReg` | `reg` と `logic`。`vpiLogicVar` は `vpiReg` と同じ値（kirimasim の `sv_vpi_user.h`） |
| `vpiNet` | `wire`、`tri` など |
| `vpiRealVar` | `real` |

ほかの種類（`bit`、`integer` など）は集めないので、`no signal` になります。大文字小文字だけが違う 2 つの名前があると、その名前を使うときに `ambiguous case-insensitive name` で終わります。

### つなげるオブジェクト

| 用途 | 求めるもの | 読み書きの方法 |
| --- | --- | --- |
| D/A の入力 | 1 ビットの `vpiReg` か `vpiNet` | `vpiScalarVal` で 0、1、X、Z を読む |
| A/D の出力 | 1 ビットの `vpiReg` | `vpi_put_value` で、遅延なしか伝送遅延（`vpiPureTransportDelay`）で書く |
| プローブ | `vpiRealVar`。1 本のプローブに 1 つの変数で、実数の駆動の変数は使えない | `vpiRealVal` を遅延なしで書く |
| 実数の駆動 | `vpiRealVar` | `vpiRealVal` で読む。値は有限でなければならない |

テストで境界素子とプローブにつないでいるのは、`reg`、`wire`、`logic`、`real` です。両ホストとも `logic` 変数を `vpiReg` として返します。`logic_vars` のケースが、D/A の入力と A/D の出力で確かめています。

## GPIO のヘルパーモジュール

`rtl/kirimasim_ams_gpio.sv` のモジュールです。

```systemverilog
module kirimasim_ams_gpio(inout wire pad, input wire output_enable);
```

| 中の信号 | 役割 |
| --- | --- |
| `drive` | D/A の入力にする。`output_enable` が 1 なら `pad` の値、0 なら Z |
| `sense` | A/D の出力を受ける `reg`。`(weak1, weak0)` の強度で `pad` を駆動する |

- `+ams_scope` にこのモジュールのインスタンスを指定し、ネットリストでは `drive` と `sense` の名前を使います。
- イネーブルは、`pad` を駆動するすべてのデジタルドライバを覆う必要があります。駆動中のドライバには、通常以上の駆動強度が要ります。
- モジュールは `timeunit 1s` と `timeprecision 1s` を宣言しているので、デザイン全体の時間精度を変えません。

## 時間と同期の規則

### 目盛り

ブリッジの時間の単位（目盛り）は、`vpi_get(vpiTimePrecision, NULL)` と、すべてのモジュールの時間精度のうち、いちばん細かいものです。アナログの時刻は目盛りの数に精度を掛けたものです。精度は計算せず、`1e-15`（1 fs）から `1e2`（100 s）までの 10 のべきの 10 進のリテラルで表します。

- アナログの確定点は、どれも丸めの範囲で目盛りの時刻にあるか、アナログの終了時刻にあります。
- アナログの時刻が目盛りから、時刻に対する相対値でマシンイプシロンの 4 倍（4〜8 ulp）以内で、目盛りの半分より近いときは、その目盛りとして扱います。そこで終わったステップは、目盛りの時刻で終わるように解き直します。そこにある A/D のイベントはその目盛りで書き、終了時刻がそこにあれば、その目盛りで実行を終えます。このため、`.tran` の刻みが目盛りの整数倍なら、点は刻みの格子の上に残ります。
- 1 つの目盛りまでに何回かアナログのステップを進めると、その和が目盛りにそれ以上届かないことがあります。2.5 ps のステップ 80 回は、2 × 10<sup>−10</sup> s の 10 ulp 手前で終わりました。目盛りまでの残りが、そこに着いたステップの 10<sup>−9</sup> 以下なら、その点を目盛りとして扱います。残りを進むステップは足しません。足すと、コンデンサやインダクタの微分が失われるからです。
- アナログの終了時刻は 2<sup>52</sup> 目盛り未満でなければなりません。1 ps の精度ではおよそ 4,503 秒です。超えると `time exceeds the range of distinguishable analog ticks` で終わります。

### 時刻 0

時刻 0 の書き込み可能なフェーズ（`cbReadWriteSynch`）で、HDL の D/A 入力と実数の駆動の値を読み、ネットリストを開いて動作点を解きます。A/D の値がその時点の HDL の値と違えば、遅延なしで書きます。その結果、D/A 入力か実数の駆動が変われば、同じ時刻でもう一度解きます。64 回解いても変わり続けると、`mixed-signal operating point did not settle in 64 iterations` で終わります。

### 1 回の同期

1. タイムスロット T0 の終わり（`cbReadOnlySynch`）で、ブリッジは落ち着いた D/A 入力と実数の駆動のうち、変わったものだけをアナログ側に渡します。
2. アナログ側を 1 ステップ仮に進め、着いた時刻を目盛りに切り上げて T1 とします。T1 まで仮に計算し、T1 − T0 後の `cbAfterDelay` を登録します。
3. T1 より前に D/A 入力か実数の駆動が変わらなければ、T1 でその区間を確定し、A/D のイベントを書き、プローブを更新します。
4. T1 より前の Tx で変わると、`cbValueChange` に続く Tx の `cbReadWriteSynch` で T1 のコールバックを外し、T0 まで巻き戻し、古い値で Tx まで解き直して確定します。新しい値は Tx の `cbReadOnlySynch` で渡します。

同じスロットの中で元の値に戻った変化は、解き直しを起こしません。

![HDL の時刻は T₀ から右に進む。cbReadOnlySynch でブリッジは落ち着いた値を与え、アナログセッションを T₁ まで仮に計算する。それより前の Tₓ で D/A 入力が変わると、cbReadWriteSynch が T₁ のコールバックを取り消し、T₀ から Tₓ までを古い駆動値で解き直して確定する。続く Tₓ の cbReadOnlySynch が新しい値を与える。](diagrams/bridge-sync.ja.svg)

### A/D のイベント

A/D の変化は、仮の計算の中で見つけ、確定したときに書きます。アナログ側は交差の時刻を `cross_tol` の幅まで絞り込み、そこでステップを終えます。書く目盛りは、交差時刻に `rise_delay` か `fall_delay` を足して目盛りに切り上げたものです。スロットが落ち着いたばかりの目盛りの後ろ、丸めの範囲に見つかった変化は、次の目盛りで書きます。

- その目盛りが確定した時刻より先なら、その差を伝送遅延にして書きます。
- 確定した時刻と同じなら、遅延なしで書きます。
- 確定した時刻をすでに過ぎていれば、遅延なしで書いて `late` に数えます。テストでは `late` は常に 0 です。

![アナログ電圧は 2 つの目盛りの間の tc で in_high を横切り、その時刻は cross_tol 以内に絞られる。アナログの点は次の目盛り T₁ で確定する。イベントの時刻は、tc に rise_delay を足して目盛りに切り上げた Tₑ。T₁ でブリッジは Tₑ − T₁ の伝送遅延を付けて書き、HDL は Tₑ で新しい値を見る。](diagrams/ad-event-timing.ja.svg)

### プローブの書き込み

プローブは、動作点を解くたびと、アナログの点を確定するたびに書きます。`+ams_delta` があると、確定時の書き込みは、前回書いた値との差の絶対値がその値を超えるときだけです。動作点では常に書きます。前回の値はプローブごとに持ちます。

### 終了

- アナログの終了時刻に達したスロットの `cbReadOnlySynch` で、`vpi_control(vpiFinish, 0)` を呼びます。
- HDL が先に終わると、`cbEndOfSimulation` で、仮の区間をその時刻まで解き直して確定し、プローブに書きます。このときの A/D のイベントは書きません。続いて `+ams_stats` の行を出し、セッションを閉じます。
- エラーのときは、`kirimasim-ams: error at tick <目盛り>: <メッセージ>` を出し、セッションを閉じて `vpi_control(vpiFinish, 1)` を呼びます。その後のコールバックは何もしません。ホストの終了コードは 0 になることがあります。
- 読み込まれたときに登録する 2 つのコールバックのどちらかをホストが断ると、`kirimasim-ams: error at startup: <メッセージ>` を出し、その実行ではブリッジのコールバックは何もしません。

## VPI コールバック

| コールバック | 時点 | ブリッジの処理 |
| --- | --- | --- |
| `cbStartOfSimulation` | 時刻 0 より前に 1 回 | plusarg を読み、スコープを探し、各 `+ams_drive` の変数を監視する |
| 時刻 0 の `cbReadWriteSynch` | HDL の駆動値が落ち着いた後 | D/A 入力を読んで監視し、動作点を解き、A/D の値を書き込む。駆動値が変われば最大 64 回まで解き直す |
| `cbReadOnlySynch` | 同期した各スロットの終わり | 落ち着いた D/A と実数の駆動値をアナログ側に渡して仮に進め、次のアナログ点の時刻に `cbAfterDelay` を登録する |
| `cbAfterDelay` | その時刻 | アナログの区間を確定し、A/D のイベントを伝送遅延で書き込み、プローブを更新する |
| `cbValueChange` に続く `cbReadWriteSynch` | その時刻より前に D/A 入力か実数の駆動値が変わったとき | `cbAfterDelay` を外して巻き戻し、古い駆動値で現在の時刻まで解き直して確定する |
| `cbEndOfSimulation` | HDL が終わったとき | 確定していない区間を終了時刻まで確定してプローブに反映し、`+ams_stats` を出し、セッションを閉じる |

## 統計の出力

`+ams_stats` を付けると、セッションを閉じるときに 1 行を出します。

```text
ams_stats syncs=<数> retakes=<数> late=<数> op=<数> callback_us=<µs>
```

| 項目 | 意味 |
| --- | --- |
| `syncs` | 確定したアナログの点の数 |
| `retakes` | 巻き戻したあとの[解き直し](GLOSSARY.ja.md#retake)の回数。次のアナログの点より前に入力が変わったときと、HDL が区間の途中で終わったとき。ステップを目盛りちょうどで終えるために解き直す巻き戻しは数えない |
| `late` | 確定した時点で、書くべき目盛りをすでに過ぎていた A/D のイベントの数 |
| `op` | 時刻 0 に動作点を解いた回数 |
| `callback_us` | ブリッジのコールバックの中で使った実時間の合計（µs）。アナログの求解、スケジューリング、初期化を含み、コールバックの間のホストの実行は含まない |

`callback_us` は実時間なので、同じ入力でも実行ごとに変わります。ほかの 4 つは入力だけで決まります。

## 診断メッセージ

ブリッジのエラーは、`kirimasim-ams: error at tick <目盛り>: <メッセージ>` の形で出ます。プラグインを読み込むときにコールバックを断られた場合だけは、`kirimasim-ams: error at startup: <メッセージ>` と出ます（変えたプラグインで手で確かめた。ホストに断らせるテストは作れない）。「テストなし」の行は、コードを読んだだけです。

### plusarg

| メッセージ | 原因 |
| --- | --- |
| `supply +ams_netlist=<path> and +ams_scope=<module>` | どちらかの plusarg がない |
| `supply +ams_probe=<analog-node>:<real-variable>` | `:` がない、または左右のどちらかが空 |
| `supply +ams_drive=<voltage-source>:<real-variable>` | 同上 |
| `multiple real drives for <電圧源>` | 同じ電圧源に 2 つの `+ams_drive` がある（大文字小文字を区別しない） |
| `+ams_delta requires a finite nonnegative voltage` | 数で始まらない、数の後に英字以外がある、負、有限でない |

### HDL

| メッセージ | 原因 |
| --- | --- |
| `module scope not found: <スコープ>` | スコープの名前が見つからないか、モジュールのインスタンスでない |
| `no signal <スコープ>.<名前>` | スコープの直下に、その名前の `reg`、ネット、`real` がない |
| `ambiguous case-insensitive name: <名前>` | 大文字小文字だけが違う名前が 2 つ以上ある |
| `bridge pin must be one bit: <名前>` | 境界素子の信号が `real` か、幅が 1 ビットでない |
| `A/D output must be a writable variable: <名前>` | A/D の出力先が `vpiReg` でない |
| `voltage drive requires a real variable: <変数>` | `+ams_drive` の変数が `real` でない |
| `voltage probe requires a real variable: <変数>` | `+ams_probe` の変数が `real` でない |
| `multiple voltage probes drive <変数>` | 2 本のプローブが同じ変数に書く |
| `voltage probe writes a real drive variable: <変数>` | プローブが `+ams_drive` の変数に書き、駆動が読む値を上書きしてしまう |
| `unknown analog probe node: <節点>` | ネットリストにその節点がない |
| `HDL source voltage must be finite` | 実数の駆動の値が NaN か無限大 |

### アナログ側

kirimaspice が返したメッセージは、そのまま出ます。ネットリストの素子 1 つに関するエラーは `Error parsing device '<素子>': ` で始まります。主なものです。

| メッセージ | 原因 |
| --- | --- |
| `a session requires one .TRAN without a sweep` | `.tran` がない、`.STEP` がある、温度が複数ある |
| `a session requires fixed-step integration` | kirimaspice の可変刻みが有効になっている。有効にできるのは C++ API だけで、ネットリストはこのメッセージに届かない（テストなし） |
| `transient step failed; rollback before retry` | kirimaspice がステップを進められなかった。ITL5 に達したときは、直前に kirimaspice の `[error] Transient analysis exceeded ITL5 limit (max_timesteps=<n>)` の行が出る |
| `a constant independent voltage source is required: <電圧源>` | `+ams_drive` の電圧源がないか、過渡解析の波形を持つ |
| `Error parsing device '<素子>': Undefined bridge model: <モデル>` | `A` 素子のモデルが定義されていない |
| `Error parsing device '<素子>': Expected Aname [inputs] [outputs] model` | `A` 素子の角かっこがないか空、または入力と出力の数が合わない |
| `Error parsing device '<素子>': <素子>: expected matching input and output vectors and a bridge model` | `A` 素子のモデルが `dac_bridge` でも `adc_bridge` でもない |
| `Error parsing device '<素子>': <素子>: duplicate bridge` | 大文字小文字を区別せずに同じ名前の境界素子が 2 つある |
| `multiple A/D drivers for <信号>` | 1 つのデジタル信号に 2 つの A/D 出力がある |
| `mixed-signal operating point did not settle in 64 iterations` | 時刻 0 で D/A と A/D の帰還が落ち着かない（ブリッジのメッセージ） |
| `time exceeds the range of distinguishable analog ticks` | アナログの時刻が 2<sup>52</sup> 目盛りを超える（ブリッジのメッセージ） |

### 内部の不整合

次のメッセージは、ホストかブリッジの不具合を示します。出たら、[問題の報告](USER_MANUAL.ja.md#問題を報告する)に書いたものを添えて報告してください。

- `VPI command line unavailable`
- `VPI refused callback <理由の番号>`
- `could not cancel pending analog callback`
- `invalid VPI scalar value`
- `analog session did not reach a valid next point`
- `analog callback fired at the wrong tick`
- `digital and analog time differ`
- `next analog point did not advance a tick`
- `session API failure`
- `could not locate the analog runtime`、`could not retain the analog runtime`（macOS のみ）
- `time precision outside 1 fs to 100 s: 1e<n> s`

## ビルドのオプション

| CMake の変数 | 既定 | 意味 |
| --- | --- | --- |
| `KIRIMASPICE_INCLUDE_DIR` | 探す（必須） | `kirimaspice/transient.h` を含むディレクトリ |
| `KIRIMASPICE_LIBRARY` | 探す（必須） | `kirimaspice_c` の共有ライブラリ |
| `VPI_INCLUDE_DIR` | 探す（必須） | `vpi_user.h` を含むディレクトリ |
| `CMAKE_CXX_STANDARD` | 23 | 23 か 26。ほかの値はエラー |
| `KIRIMASIM_AMS_WERROR` | OFF | このリポジトリのコードで、`-Wall -Wextra -Wpedantic` の警告をエラーにする。CI はこれを指定する。kirimaspice とホストのヘッダはシステムヘッダとして読む |
| `BUILD_TESTING` | ON | テスト用の `probe.vpi`、`shell_probe.vpi` などを作り、CTest のスイートを登録する |
| `KIRIMASIM_EXECUTABLE` | `PATH` から探す | テストで使う kirimasim |
| `IVERILOG_EXECUTABLE`、`VVP_EXECUTABLE` | `PATH` から探す | テストで使う Icarus Verilog |
| `FST_INCLUDE_DIR` | 探す | `fstapi.h` を含むディレクトリ |
| `FST_LIBRARY` | 探す | `fst` か `kirimasim_fstapi` のライブラリ |

macOS では、プラグインを `-undefined dynamic_lookup` でリンクし、VPI の関数をホストから受け取ります。

| CTest のスイート | 実行するもの | 登録の条件 |
| --- | --- | --- |
| `mixed_signal_comparison` | `tests/compare.py` | Python 3、`KIRIMASIM_EXECUTABLE`、`IVERILOG_EXECUTABLE`、`VVP_EXECUTABLE` |
| `mixed_signal_fst` | `tests/waveforms.py` | Python 3、`KIRIMASIM_EXECUTABLE`、`FST_INCLUDE_DIR`、`FST_LIBRARY`、zlib |

## テストのスクリプト

| スクリプト | オプション | 内容 |
| --- | --- | --- |
| `tests/compare.py` | `--plugin`（必須）、`--output`（必須）、`--kirimasim`、`--iverilog`、`--vvp`、`--repeat`（1 以上、既定 1） | 両ホストで各ケースを動かし、解析解と相手のホストに照らす。Icarus Verilog は 13.0 の安定版でなければ止まる |
| `tests/waveforms.py` | `--plugin`、`--kirimasim`、`--reader`、`--reference`、`--output`（すべて必須） | kirimasim の FST に記録された double を、C API で別に実行した値と比べる |

ケースの一覧は README の[ブリッジを検証する](../README.ja.md#ブリッジを検証する)にあります。

## ソースファイル

| パス | 内容 |
| --- | --- |
| `src/bridge.cpp` | ブリッジのすべて |
| `rtl/kirimasim_ams_gpio.sv` | 双方向 GPIO のヘルパーモジュール |
| `tests/*.sv`、`tests/*.cir` | テストのテストベンチとネットリスト |
| `tests/probe.c`、`tests/probe.sv` | ブリッジが使う VPI の操作を確かめるプローブ |
| `tests/shell_probe.c`、`tests/shell_probe.sv`、`tests/real_port_net.sv` | M7 の殻が頼る VPI の操作と `real` のポートを確かめるプローブ |
| `tests/compare.py` | ホスト間と解析解の比較 |
| `tests/waveforms.py`、`tests/fst_values.c`、`tests/wave_reference.c` | FST の値の比較 |
| `tests/wave.sucl` | Surfer のコマンドファイル |
| `.github/workflows/` | CI と Nightly |
| `docs/` | 文書と図 |
