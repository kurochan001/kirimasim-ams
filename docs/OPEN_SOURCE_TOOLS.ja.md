# kirimasim-ams が認めているオープンソースツールと用途

[English](OPEN_SOURCE_TOOLS.md) · [README](../README.ja.md) · [AI 開発方針](../AI_POLICY.ja.md)

ブリッジの各ケースを解析解または独立した実行と照合し、許容誤差の理由を示します。デジタル側の両ホストが一致しても、アナログソルバーの正しさまでは確認できません。

表では最低要件（≥）、固定版、動作確認例を区別します。ツールは記載した用途に限って使います。

| ツール | 認められている用途 | 利用条件と制限 | 根拠 |
| --- | --- | --- | --- |
| kirimasim、Icarus Verilog 13.0 | 両ホストに VPI ブリッジを読み込み、観測値を照合します。 | 両ホストの試験手順に従い、時間刻み、単位、遷移時刻を記録します。 | [手引き](USER_MANUAL.ja.md) · [開発規則](../CLAUDE.ja.md) |
| kirimaspice | C API 経由でアナログ側の過渡解析を行います。 | 回路と参照波形を記録します。どちらのホストも同じソルバーを使います。 | [README](../README.ja.md) · [CMakeLists.txt](../CMakeLists.txt) |
| libfst、Surfer | FST データの読み戻しと混在信号の波形表示に使います。 | 照合には記録した値と時間単位を使います。画面は目視確認用です。 | [README](../README.ja.md) · [CMakeLists.txt](../CMakeLists.txt) |
| CMake、Ninja、CTest、Python ≥ 3.12、clang-format | プラグインのビルド、テスト、文書と書式の検査に使います。 | 両方の CTest 試験群を実行し、それぞれの結果を報告します。 | [開発規則](../CLAUDE.ja.md) · [ci.yml](../.github/workflows/ci.yml) |

## 一覧にない用途とソースコードの扱い

一覧にないツールや用途は、名前、版、目的、根拠にしたい情報を添えて事前に[保守者に確認](https://github.com/kurochan001/kirimasim-ams/issues/new/choose)してください。CI で使用した実績だけで、出力を期待値の根拠にはできません。

ツールの実行許可はソースの閲覧や移植の許可を含みません。実装担当には GPL・LGPL のソースを渡しません。[商用 EDA ツールの制限と承認手順](../AI_POLICY.ja.md)に従ってください。
