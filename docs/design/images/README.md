# 閲覧用の図

NumHwCP8x2 の図は Claude Design のキャンバス「NumHwCP8x2 設計図」（https://claude.ai/artifact/CBX4hCA3PnfswzwAC3qnyA ）が編集元。PNG は 2 倍の解像度で書き出したもの。

| ファイル | アートボード | 示すこと |
|---|---|---|
| [sign-extension-add8.png](sign-extension-add8.png) | `Main` | 16 本の線での INT8 の運び方（D7 を D15〜D8 へ写す）、4 ビット加算器 2 段、C と OV の違い |
| [open-wire-check.png](open-wire-check.png) | `LinkCheck` | D0 が切れて 3 が 2 に見える例と、検査の線 P・OK で表示を止める案（N2、審査前） |

- 図は論理だけを示す。IC の型番、電気の条件、遅れ、基板は含まない。
- 値の正本は `model/gates.mjs` と、`LinkCheck` は `model/link.mjs`。食い違いがあれば、図を直す。
- 図を直すときは、先にキャンバスを直してから PNG を書き出し直す。既存の CPU（7400sCCP・X5Y2DP）の図には書き足さない。
- 色: 黄 = D7 の写し（符号拡張）、緑 = 桁上がり C、橙 = OV。色だけに頼らず、値を文字でも書く。
