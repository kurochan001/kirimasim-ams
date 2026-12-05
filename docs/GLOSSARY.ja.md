# 用語集

[English](GLOSSARY.md) · [文書の案内](README.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

kirimasim-ams の [README](../README.ja.md)、[ユーザーマニュアル](USER_MANUAL.ja.md)、[リファレンスマニュアル](REFERENCE_MANUAL.ja.md)などの文書で使う用語と、その意味です。2026-12-05 にコミット `df22dc8` に合わせて書き、2026-12-06 にコミット `8a3a80d` と照らし直しました。実際的な疑問は [FAQ](FAQ.ja.md) を見てください。

- [全体の構成](#全体の構成) · [つなぎ方](#つなぎ方) · [時間と同期](#時間と同期) · [出力と検証](#出力と検証)

## 全体の構成

| 用語 | 意味 |
| --- | --- |
| <a id="mixed-signal"></a>混在シミュレーション | デジタル回路とアナログ回路を、同じ時間軸の上で一緒に動かすシミュレーション。デジタル・アナログ混在、ミックスドシグナルとも言う |
| <a id="co-simulation"></a>協調シミュレーション | 別々のシミュレータを、互いに同期させながら一緒に動かす方式。kirimasim-ams では、HDL のシミュレータと kirimaspice を同期させる |
| <a id="bridge"></a>ブリッジ | 2 つのシミュレータの間で値と時刻をやり取りする部品。このリポジトリの `kirimasim_ams.vpi` のこと。両方のシミュレータを知っているのはブリッジだけ |
| <a id="vpi"></a>VPI | Verilog Procedural Interface。C のプログラムが SystemVerilog のシミュレータの中の信号を読み書きし、時刻や値の変化でコールバックを受けるための、IEEE 1800 の API |
| <a id="plugin"></a>プラグイン | ホストが起動時に読み込む VPI のライブラリ。`vlog_startup_routines` を公開する |
| <a id="host"></a>ホスト | プラグインを読み込んで HDL を実行するシミュレータ。kirimasim か Icarus Verilog 13.0（`vvp`） |
| kirimasim | SystemVerilog シミュレータ。ホストの 1 つ（[リポジトリ](https://github.com/kurochan001/kirimasim)） |
| kirimaspice | SPICE シミュレータ。ブリッジはその C API を通して過渡解析を進める（[リポジトリ](https://github.com/kurochan001/kirimaspice)） |
| Icarus Verilog | オープンソースの Verilog シミュレータ。もう 1 つのホストで、比較の相手にも使う。版は 13.0 の安定版 |
| <a id="session"></a>セッション | kirimaspice の C API が返す、1 つの過渡解析のハンドル。区切って進め、最後の確定点まで巻き戻せる |
| C API | kirimaspice の `include/kirimaspice/transient.h` にある C の関数群。`kirimaspice_transient_` で始まる |

## つなぎ方

| 用語 | 意味 |
| --- | --- |
| <a id="netlist"></a>ネットリスト | アナログ回路と解析を書いた SPICE のテキストファイル。`+ams_netlist` で渡す |
| <a id="plusarg"></a>plusarg | `+` で始まるシミュレーションの実行時引数。ブリッジの設定はすべて `+ams_` で始まる plusarg で渡す |
| <a id="scope"></a>スコープ | `+ams_scope` で指定するモジュールのインスタンス。ネットリストのデジタル信号の名前は、その直下の名前と照合する |
| <a id="boundary-element"></a>境界素子 | デジタルとアナログの境目に置く、ネットリストの `A` 素子。`dac_bridge` か `adc_bridge` のモデルを使う |
| <a id="dac"></a>D/A | デジタル → アナログの境界素子（`dac_bridge`）。0、1、X、Z をそれぞれの電圧にする。Z では高い抵抗を通して節点を放す |
| <a id="adc"></a>A/D | アナログ → デジタルの境界素子（`adc_bridge`）。節点の電圧をしきい値と比べて 0、1、X にする |
| <a id="analog-node"></a>アナログ節点 | ネットリストの素子がつながる点。名前は大文字小文字を区別しない。`0` と `gnd` はグラウンド |
| <a id="digital-signal"></a>デジタル信号 | 境界素子の角かっこに書く、HDL 側の 1 ビットの信号の名前。アナログ節点とは別の名前空間 |
| <a id="threshold"></a>しきい値 | A/D が 0 と 1 を決める電圧。`in_low` と `in_high` |
| <a id="hysteresis"></a>ヒステリシス | `in_low` を `in_high` より大きくしたときの A/D の振る舞い。2 つのしきい値の間では直前の値を保つ |
| <a id="crossing"></a>交差 | アナログの電圧がしきい値を横切ること。kirimaspice は交差の時刻を `cross_tol` の幅まで絞り込み、そこでステップを終える |
| <a id="propagation-delay"></a>伝搬遅延 | A/D の交差から、HDL の値が変わるまでの時間。`rise_delay` と `fall_delay` |
| <a id="probe"></a>プローブ | アナログ節点の電圧を HDL の `real` 変数に書く仕組み。`+ams_probe` で指定する |
| <a id="real-drive"></a>実数の駆動 | HDL の `real` 変数の値で、独立 DC 電圧源の電圧を決める仕組み。`+ams_drive` で指定する |
| <a id="gpio-helper"></a>GPIO のヘルパー | `rtl/kirimasim_ams_gpio.sv` のモジュール。`inout` のピンを、出力イネーブルで D/A の駆動とアナログの読み戻しに分ける |
| <a id="four-state"></a>4 値 | HDL の論理値 0、1、X（不定）、Z（ハイインピーダンス） |

## 時間と同期

| 用語 | 意味 |
| --- | --- |
| <a id="tick"></a>目盛り | ブリッジの時間の単位。デザイン全体でいちばん細かい時間精度。アナログの確定点はすべて目盛りの時刻か、アナログの終了時刻にある |
| <a id="time-slot"></a>タイムスロット | HDL のシミュレーションで、同じ時刻のイベントをすべて処理するまでの区切り。IEEE 1800 の time slot |
| <a id="settled-value"></a>落ち着いた値 | タイムスロットの終わり（`cbReadOnlySynch`）での信号の値。ブリッジがアナログ側に渡すのはこの値だけ |
| <a id="sync"></a>同期 | アナログの点を 1 つ確定し、ホストと時刻をそろえること。その点はアナログの 1 ステップ先、時間精度がステップより粗いときは数ステップ先にある。`+ams_stats` の `syncs` が数える |
| <a id="tentative"></a>仮の計算 | まだ確定していないアナログの計算。ホストがその時刻に着くまでに入力が変われば捨てる |
| <a id="commit"></a>確定 | 仮の計算を正式な結果にすること。確定した点より前には戻らない |
| <a id="rollback"></a>巻き戻し | 仮の計算を捨てて、最後の確定点に戻ること。素子の履歴も戻る |
| <a id="retake"></a>解き直し | 巻き戻したあと、古い入力で、入力が変わった時刻まで解いて確定すること。`+ams_stats` の `retakes` が数える |
| <a id="pacing"></a>歩調合わせ | 次のアナログ点の時刻に `cbAfterDelay` を登録し、ホストをそこまで進ませること |
| <a id="operating-point"></a>動作点 | 時刻 0 の回路の直流の解。D/A の入力が要り、A/D の値はそこから決まるので、時刻 0 では落ち着くまで最大 64 回解く |
| <a id="fixed-step"></a>固定ステップ | `.tran` の刻みでアナログを進める積分。ブリッジのセッションは固定ステップだけ |
| <a id="step-grid"></a>刻みの格子 | 時刻 0 から `.tran` の刻みの整数倍だけ進んだ時刻の並び。刻みが目盛りの整数倍なら、D/A の変化、A/D の交差、電源のブレークポイントで点が加わるところを除いて、アナログの点はこの上に残る |
| <a id="itl5"></a>ITL5 | kirimaspice が 1 回の過渡解析で進めるアナログのステップ数の上限。既定は 100,000 回で、`.options itl5=<n>` で変える |
| <a id="late-write"></a>遅れた書き込み | 確定した時点で、書くべき目盛りをすでに過ぎていた A/D のイベント。`+ams_stats` の `late` が数える。0 であるべき |
| `cbReadWriteSynch` | 値を書き込めるフェーズで呼ばれる VPI のコールバック。時刻 0 の動作点と解き直しに使う |
| `cbReadOnlySynch` | タイムスロットの終わりの、読むだけのフェーズで呼ばれるコールバック。落ち着いた値を読む |
| `cbAfterDelay` | 指定した時間の後に呼ばれるコールバック。歩調合わせに使う |
| `cbValueChange` | 信号の値が変わったときに呼ばれるコールバック。D/A 入力と実数の駆動の変化を知る |

## 出力と検証

| 用語 | 意味 |
| --- | --- |
| <a id="waveform"></a>波形ファイル | ホストが書く VCD か FST のファイル。プローブの `real` 変数も入る |
| FST | GTKWave の圧縮した波形の形式。kirimasim は `--wave` の拡張子が `.fst` のときに書く |
| Surfer | オープンソースの波形ビューア。デジタルとアナログの信号を同じ画面に並べられる |
| <a id="analytic-solution"></a>解析解 | 式で求めた正しい答え。テストはシミュレーションの結果をこれと比べる |
| <a id="host-comparison"></a>ホスト間の比較 | 同じプラグインを kirimasim と Icarus Verilog で動かし、観測が完全に一致するかを見るテスト（`tests/compare.py`） |
| <a id="vpi-probe"></a>VPI プローブ | ブリッジが使う VPI の操作を、ホストが期待どおりに行うかを確かめる小さなプラグイン（`tests/probe.c`。M7 の殻が頼る操作は `tests/shell_probe.c`） |
| CI、Nightly | GitHub Actions のワークフロー。CI は固定したリビジョンの kirimasim と kirimaspice で両方のテストを走らせ、文書と C と C++ のソースの整形も確かめる。Nightly はそれぞれの最新の `main` でテストを走らせる |
| <a id="milestone"></a>マイルストーン | 開発の区切り。M1〜M5 は kirimaspice の[混在シミュレーションの計画](https://github.com/kurochan001/kirimaspice/blob/main/docs/notes/mixed-signal-cosim-plan.ja.md)、M6〜M16 はこのリポジトリの[拡張計画](notes/extension-plan.ja.md) |
