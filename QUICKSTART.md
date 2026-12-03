# 🚀 クイックスタートガイド

## セットアップ（初回のみ）

```bash
# プロジェクトディレクトリに移動
cd /Users/jason/VRML

# 仮想環境の作成
python3 -m venv venv

# 仮想環境の有効化
source venv/bin/activate

# 必要なライブラリをインストール
pip install numpy scipy
```

## 実行方法

```bash
# 仮想環境の有効化（毎回必要）
source venv/bin/activate

# メインスクリプト実行
python combine_main.py
```

## 出力

処理が完了すると `sikii_3_1.wrl` という VRML ファイルが生成されます。

## パラメータカスタマイズ

`config.py` を編集してパラメータを調整できます：

```python
# 曲率の閾値（大きいほど点が削減される）
GROUND_SIKII = 3        # 地面の曲率閾値
BUILDING_SIKII = 1      # 建物の曲率閾値

# 地面判定（0.3 = 低い方から30%の点を初期地面とする）
GROUND_RATE = 0.3

# 平滑化回数
SMOOTH_ROUNDS = 3
```

変更後は、メインスクリプトを再実行するだけで反映されます。

---

## 📚 詳しくは

- **ファイル構成の詳細**: [FILE_STRUCTURE.md](FILE_STRUCTURE.md)
- **開発ガイド**: [MODULES_README.md](MODULES_README.md)

## 🔧 トラブルシューティング

### エラー：`ModuleNotFoundError: No module named 'numpy'`
→ `pip install numpy scipy` を実行してください

### エラー：`ファイルが見つかりません`
→ 入力ファイル（`53394610_dsm_1m.dat` など）が `/Users/jason/VRML/` に存在することを確認してください

### パフォーマンスが遅い
→ `config.py` の `SMOOTH_ROUNDS` を減らすか、`GROUND_SIKII`/`BUILDING_SIKII` の値を大きくしてください
