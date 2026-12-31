# NumberHardwareCalculateStructure

[NumHwCP8x2 本体](https://github.com/radiann-kswg/NumberHardwareCalculateProcessor) のブロック単体を定義する。16 本の数値線に INT8 を載せ、加算・乗算の結果と桁あふれを観察するための設計案。段階 1 の回路図は下書きで、基板・実機は未検証。

![100＋50の各ビットと上下の加算器。折り返しは−106、Cは0、OVは1](docs/design/images/sign-extension-add8.png)

| 調べること | 入口 |
|---|---|
| 演算子 1 ユニットの内部構成と合否条件 | [単体要件](docs/REQUIREMENTS.md) |
| 数字表示ブロック | [入力検査と表示許可](docs/units/DISPLAY16.md) ・ [GFX・LVGL の独立リポジトリ](https://github.com/radiann-kswg/NumberDisplay8x2_for-GFX-and-LVGL) |
| 単線断線で誤値を通さない回路案 | [送受信の論理・2 語の点検](docs/PORT.md) ・ [モデル](model/link.mjs) |
| 同じ値のまま切れた線の常時監視案 | [窓比較の回路・電圧余裕・応答時間](docs/WINDOW.md) ・ [モデル](model/window.mjs) |
| D7 の扱い、ADD8 と MUL8 | [数値仕様](docs/ARCHITECTURE.md) ・ [演算モデル](model/gates.mjs) |
| 接続と回路の検討 | [電気設計](docs/ELECTRICAL.md) |
| 段階 1 の回路図（下書き）と検査結果 | [CONST8・ADD8・DISPLAY16](hw/stage1/README.md) |
| 断線と端子の取り違え | [4 語の検査](model/verify_port.mjs) ・ [全断線パターン](model/check_opens.py) |

## 単体試験

Node.js 24 で `node model/verify.mjs` を実行する。追加パッケージは不要。16 ビットの全語のうち受理する INT8 は 256 語。各演算は 65,536 組を検査する。OV は加算で 16,384 組、乗算で 62,463 組。

Wolfram Language で `Get["model/verify_add8.wl"]` と `Get["model/verify_mul8.wl"]` を別々に評価する。加算の先頭 2 項は試験数と不一致数。乗算は試験数の次に全積・INT8 出力・OV の不一致数が並ぶ。最後は誤った式を見分けられるかの対照試験。

同じ試験で符号検査だけの 16 線と、経路 OV・P・OK を含む 19 線を比較する。独立計算は `Get["model/verify_port.wl"]` と `Get["model/verify_link.wl"]`。全断線マスクの試験は PyTorch と CUDA がある環境で `python model/check_opens.py` と `python model/check_link.py` を実行する。

[MIT](LICENSE) ・ [会話用設定の利用条件](ROLEPLAY-LICENSE.md)
