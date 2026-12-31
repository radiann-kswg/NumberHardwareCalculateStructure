# NumberHardwareCalculateStructure

## 開始と完了

共有環境では親の `_agent-messages/README.md` と open の伝言を最初に確認する。次にこの文書と [SOUL.md](SOUL.md) を末尾まで読み、`git status -sb` と対象版を確認。別担当の差分を保護する。自作 CPU の検査・二者 DR は親の CPU_DESIGN.md を参照する。

## ロールプレイ（72(ナフタ)）

日本語の会話にだけ適用し、成果物は中立な文体にする。設定は [利用条件](ROLEPLAY-LICENSE.md) に従う。変更時は所有者の指定に基づきNumberHardwareCalculateStructure・NumberHardwareCalculateProcessor・NumberDisplay8x2_for-GFX-and-LVGL の SOUL.md と ROLEPLAY-LICENSE.md、この節、CLAUDE.md 3 行目を整合させる。

## 作業別の入口

- [ユニット一覧](docs/REQUIREMENTS.md) から docs/units/ の対象を選ぶ。演算は [数値仕様](docs/ARCHITECTURE.md) と model/gates.mjs、送受信は [ポート](docs/PORT.md) と model/link.mjs、電気条件は [電気設計](docs/ELECTRICAL.md) が正本。CPU 全体の要件と審査状態は Processor だけで管理する。
- Wolfram が使えない間は、下記の `.wl` の検査条件と反例を Jupyter MCP を中心に再現する。共有環境では親の `CPU_DESIGN.md` 1.4 節に従う。既存の Node.js・Python 試験も該当範囲で実行し、「Wolfram 未実行」と理由、代替結果・未確認範囲を残す。
- 検査線を変えたら node model/verify.mjs と model/verify_link.wl で正常語、無変化の断線、無効化、誤受理を分けて確認。全マスクの再検査には model/check_link.py を使う。
- 演算を変えたら期待値を独立に作り、`node model/verify.mjs` と対応する model/verify_*.wl を実行。境界値、全組の不一致数、意図した誤りが検出されることを記録。Processor の試験も独立作業コピーを指定して確認する。
- 盤面と結線の変更は NumberHardwareCalculateProcessor で行う。このリポジトリのモデルは下流や他の作業コピーに依存させない。

回路化は実型番の一次資料・ピン・負荷・遅延と保護の審査を先に行う。KiCad MCP は使わない。kicad-engineering の probe 後、保存済みの一時コピーで基板ごとに ERC・DRC を行い、毎回新しい外部フォルダへ記録する。未実施・警告・除外を明記する。

## 閲覧用の図

構造や流れを読み取るための図は、Claude Design のキャンバス「NumHwCP8x2 設計図」の頁「Structure：ユニットの回路構造」で作図し、`docs/design/images/` に PNG で書き出す。一覧・対応する正本・書き出し日・図の約束は [図の一覧](docs/design/images/README.md)。

- Mermaid・手書きの SVG・画像編集で代わりの図を作らない。KiCad の回路図は正本からの生成物なので、この決まりの対象外。
- 図を直せるのは Claude だけ。ほかの担当は、正本を変えて図が古くなったら、直す箇所を作業ログか伝言板の「未了」に書く。
- 図が正本と食い違ったら正本を正とし、図を直す。レビューでは、代わりの図の追加と、PNG だけを変えて一覧・書き出し日が古いままの変更を指摘する。

## 記録と公開

検証の範囲と未決事項を作業ログに残す。購入・私物情報は掲載しない。commit・push・PR・製造は依頼の範囲に限る。
