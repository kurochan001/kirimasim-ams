# M7 の準備：殻の目印と real ポートの確認

[English](m7-shell-probe.md) · [拡張計画](extension-plan.ja.md) · この文書は英語版を正とします。日本語版はその訳で、両者が食い違う場合は英語版に従います。

[拡張計画](extension-plan.ja.md)の M7 は、生成した殻を目印の変数で見つけ、`real` 型のポートで実数をやり取りします。その前に確かめると決めた 2 点を、2026-12-05 に kirimasim と Icarus Verilog 13.0 の両方で確かめました。どちらも使えることが分かりました。ただし、殻の変数には初期値が要ります。また、Icarus Verilog には `real` のポートの受け渡しに 1 つ制限があります。

## 環境

| 項目 | 内容 |
| --- | --- |
| OS とハードウェア | Ubuntu 24.04.5 LTS、x86-64、2 コア、メモリ 7 GiB（クラウドの Linux 作業環境） |
| コンパイラ | GCC 13.3.0 |
| kirimasim | 0.4.1（コミット `81e6e9f2`）。release プリセットに `-DKIRIMASIM_WITH_Z3=OFF -DKIRIMASIM_WITH_DPI=OFF` を付けてビルド |
| Icarus Verilog | 13.0 (stable)。CI と同じタグ `v13_0`（`dfeee909`）からビルド |
| プローブ | [`shell_probe.c`](m7-shell-probe/shell_probe.c) を、kirimasim の `src/kernel/include/vpi_user.h` に対して GCC 13.3.0 でビルド |

macOS では実行していません。

## 確かめたこと

テストデザインは [`shell.sv`](m7-shell-probe/shell.sv) です。殻の形のモジュールを 2 つ置き、1 つは 2 階層下（`top.u_mid.u_a`）、もう 1 つはトップの直下（`top.u_b`）にあります。プローブは、開始時にモジュールを再帰的に反復し、`ams__cell` という `reg` を持つモジュールを殻として扱います。そのあと、`real` のポートと変数を読み書きします。

| # | 確かめたこと | kirimasim | Icarus Verilog 13.0 | M7 での扱い |
| --- | --- | --- | --- | --- |
| 1 | 参照のない目印 `reg ams__cell = 0;` で殻を見つける | 見つかる | 見つかる | このまま使える |
| 2 | 参照のある目印で殻を見つける | 見つかる | 見つかる | — |
| 3 | モジュールを反復する順 | `top.u_mid.u_a`、`top.u_b` | `top.u_b`、`top.u_mid.u_a` | ホストで違う。M9 の処理順は階層名で決める |
| 4 | `input var real` の入力ポートを、殻のスコープの `vpiRealVar` として監視して読む | 0 ps と 5 ps に変化を通知し、7 ps に 0.5 を読めた | 同じ | 使える |
| 5 | `output real` の出力ポートに書く | 2 ps と 12 ps に書いた値がトップに届き、10 ps で 1.5、15 ps で 2.5 | 同じ | 使える |
| 6 | 殻の中のビットごとの `wire` を読み、`reg` に書く | `ams__d_1`=1、`ams__d_0`=0 を読め、`ams__q` に書いた 1 がトップの `q` に届いた | 同じ | 使える |
| 7 | 初期値も参照もない `real ams__v_bare;` | 残る。VPI で見え、VCD に入る | 消える。VPI で見えず、VCD にもない | 殻の変数にはすべて初期値を付ける |
| 8 | 初期値付きで参照のない `real ams__v_init = 0.0;` | 残る。2 ps に書いた 3.25 が VCD に入る | 同じ | 記録用の `real` はこの形にする |
| 9 | `var` のない `input real` のポートを、さらに下のモジュールのポートへ渡す（[`real_port_net.sv`](m7-shell-probe/real_port_net.sv)） | 動く | エラー：`input port vin is coerced to inout`、`No support for connecting real inout ports` | 殻の `real` 入力は `input var real` で宣言する。利用者の階層の中での受け渡しの制限として文書に書く |

ほかに、ポートの書き方を変えた小さな試験もしました。殻自身の `input real`（`var` なし）は、親が変数か `input var real` のポートなら、両ホストで動きました。`input wire real` は Icarus Verilog の拡張で、kirimasim は規格どおりエラーにしました。

## 計画への反映

- M7 の作業 3：殻の変数（目印と記録用の `real`）にはすべて初期値を付け、`real` の入力ポートは `input var real` で宣言する。
- リスクの表：目印と `real` のポートの 2 行を、この結果に書き換えた。
- M9 の作業 4：インスタンスの処理順を階層名で決める理由として、反復の順がホストで違うことを書いた。

## 再現の手順

kirimasim をビルドし、Icarus Verilog 13.0 を用意してから、このリポジトリで次を実行します。パスは手元のものに置き換えてください。macOS では `PLUGIN_LDFLAGS="-undefined dynamic_lookup"` も渡します。

```sh
VPI_INCLUDE_DIR="$PWD/../kirimasim/src/kernel/include" \
KIRIMASIM="$PWD/../kirimasim/build/release/src/driver/kirimasim" \
ICARUS_BIN=/path/to/icarus/bin \
sh docs/notes/m7-shell-probe/run.sh build/m7-shell-probe
```

[`run.sh`](m7-shell-probe/run.sh) はプローブをビルドし、両ホストで `shell.sv` を動かし、`real_port_net.sv` を kirimasim で動かして Icarus Verilog の `iverilog` でコンパイルし、ログを表示します。VCD は出力ディレクトリに残ります。
