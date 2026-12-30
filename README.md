# NumberHardwareCalculateStructure

[NumHwCP8x2 本体](https://github.com/radiann-kswg/NumberHardwareCalculateProcessor) のブロック単体を定義する。16 本の数値線に INT8 を載せ、加算・乗算の結果と桁あふれを観察するための設計案。回路図・実機は未検証。

![100＋50の各ビットと上下の加算器。折り返しは−106、Cは0、OVは1](docs/design/images/sign-extension-add8.png)

| 調べること | 入口 |
|---|---|
| 段階と未決事項 | [要件案](docs/REQUIREMENTS.md) |
| D7 の扱い、ADD8 と MUL8 | [数値仕様](docs/ARCHITECTURE.md) ・ [演算モデル](model/gates.mjs) |
| 接続と回路の検討 | [電気設計](docs/ELECTRICAL.md) |
| 断線と端子の取り違え | [4 語の検査](model/verify_port.mjs) ・ [全断線パターン](model/check_opens.py) |

## 単体試験

Node.js 24 で `node model/verify.mjs` を実行する。追加パッケージは不要。16 ビットの全語のうち受理する INT8 は 256 語。各演算は 65,536 組を検査する。OV は加算で 16,384 組、乗算で 62,463 組。

Wolfram Language で `Get["model/verify_add8.wl"]` と `Get["model/verify_mul8.wl"]` を別々に評価する。加算の先頭 2 項は試験数と不一致数。乗算は試験数の次に全積・INT8 出力・OV の不一致数が並ぶ。最後は誤った式を見分けられるかの対照試験。

単線の断線検査も `node model/verify.mjs` に含む。独立に `Get["model/verify_port.wl"]` で照合できる。複数断線を含む追加試験は PyTorch と CUDA がある環境で `python model/check_opens.py` を実行する。

[MIT](LICENSE) ・ [会話用設定の利用条件](ROLEPLAY-LICENSE.md)
