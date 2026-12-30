# 閲覧用の図

構造や流れを人が読み取るための図。Claude Design のキャンバス「[NumHwCP8x2 設計図](https://claude.ai/artifact/CBX4hCA3PnfswzwAC3qnyA)」（所有者の非公開キャンバス）の頁「Structure：ユニットの回路構造」が編集元で、ここの PNG はその書き出し。

- 正本ではない。内容の正本は表の「対応する正本」。食い違ったら正本を正とし、図を直す。
- 直すときは、先にキャンバスのアートボードを直し、PNG を書き出し直して、下の表と書き出し日を合わせる。PNG を画像編集で直さない。
- 盤面・結線・CPU 全体の図は [NumberHardwareCalculateProcessor](https://github.com/radiann-kswg/NumberHardwareCalculateProcessor)、数値の書式と画面の図は [NumberDisplay8x2_for-GFX-and-LVGL](https://github.com/radiann-kswg/NumberDisplay8x2_for-GFX-and-LVGL) の `docs/design/images/` に置く。ここには写しを置かない。
- 回路図は KiCad の生成物で、ここには置かない。既存の CPU（7400sCCP・X5Y2DP）の図には書き足さない。
- `window-check.png` は電圧で見分ける方式の図なので、「図の約束」の「書くのは論理だけ」の例外として、設計仮定の電圧を計算例と明記して書く。段階 1 の設計に入れるのは `open-wire-check.png` の P・OK で、窓比較は 1 線の試験まで。全線に広げるかが決まったら、この図を見直す。

| ファイル | アートボード | 内容 | 対応する正本 |
|---|---|---|---|
| [unit-structure.png](unit-structure.png) | `UnitFlow` | 1 ユニットの中の流れ（受信検査、演算、送信、合否）と、5 種のユニットの違い | docs/REQUIREMENTS.md「単体ごとの構成と合否」、docs/PORT.md、docs/units/ |
| [sign-extension-add8.png](sign-extension-add8.png) | `Main` | INT8 の符号拡張、4 ビット加算器 2 段、C と OV の違い。README の冒頭 | docs/ARCHITECTURE.md、docs/units/ADD8.md、model/gates.mjs |
| [open-wire-check.png](open-wire-check.png) | `LinkCheck` | D0 が切れて 3 が 2 に見える例と、P・OK で表示を止める方式（議題 N2 の答え。段階 1 の設計に入れる） | docs/PORT.md、model/link.mjs。Processor の docs/FAULTS.md からも参照 |
| [window-check.png](window-check.png) | `WindowCheck` | 同じ 0 でも、つながった 0 と切れた線を電圧で見分ける窓比較。P・OK との違い、5 V のときの帯、気づけない数（1 線で試験。全線への採否は未決） | docs/WINDOW.md、model/window.mjs |

書き出し: 2026-12-30（議題 N2 の答えに合わせて、unit-structure・open-wire-check・window-check の表示を更新）。

## 図の約束

Structure・Processor・表示器の三つのリポジトリで同じ約束を使う。変えるときは三つともこの節を直す。

- 体裁: 白地に青い枠と青い線の図面風（2026-12-30 の所有者の指定）。外側に細線と太線の図面枠、右下に表題欄（機種・図名・対応する正本・作図日）を置く。幅 1600 px、2 倍で書き出し、96 色に減色する。
- 色: 地 `#FFFFFF`、箱の面 `#F2F7FC`、線と枠 `#1F5C99`、文字 `#12304F`、補足の文字 `#47647F`。朱 `#C8320B` は OV と異常。黄土 `#8A6400` は D7 の写し（盤面の図では定数 3）。緑 `#0B7355` は桁上がり C・検査の線・合格（盤面の図では定数 5）。文字に使う色は、地と箱の面のどちらに対しても 4.5:1 以上のコントラストを保つ。
- 色だけで区別しない。値・端子名・状態を文字でも書く。
- 線: 箱の枠は 1.5〜3 px、値の流れは 2〜6 px。1 px の線は図面枠の外側だけに使う。
- 数値の書体（2026-12-30 の所有者の指定）: 計算の値と式は[ヘッドアップデイジー](https://hicchicc.github.io/00ff/)を 24・48・72 px で、ビット・16 進の語・C と OV と OK の旗・表示器の画面は[でんきチップ](https://github.com/hicchicc/x8y12pxDenkiChip)を 12 の倍数の px で書く。ドットの形が崩れるので、ほかの大きさと太字の合成は使わない。16 進の `0x` だけは B612 Mono にする（でんきチップの x は % と見分けにくい）。
- 説明の書体: 和文 Zen Kaku Gothic New、端子名・型番・関数名 B612 Mono。13 px 以上（表題欄の見出しだけ 13 px、図の中は 14 px 以上）。
- 書体の利用条件: Zen Kaku Gothic New・B612 Mono・でんきチップは SIL Open Font License 1.1、ヘッドアップデイジーは作者の利用規約。図のための書体ファイルはリポジトリに置かない。
- 表示器の画面: 地 `#0B2238`、文字 `#8BFFDD`、OV のとき `#FFC764`、ERR のとき `#FF9A82`。1 文字を 8 ドットのますに置き、表示器の [panel.h](https://github.com/radiann-kswg/NumberDisplay8x2_for-GFX-and-LVGL/blob/main/panel.h) が描く 1 bit の画面とドットを一致させる。盤面の図の小さい窓は、字間を詰めるか十進値だけにした略図でよい。
- 書くのは論理だけ。型番・電気の条件・遅れ・基板は、決まるまで書かない。審査前の案には「案」「審査前」と書く。
- NumberWorks と学研の電子ブロックの画像・意匠・資料の図は写さない。
