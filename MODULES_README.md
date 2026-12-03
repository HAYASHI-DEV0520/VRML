# VRML処理スクリプト - モジュール化ガイド

このプロジェクトは、DSMデータを処理して VRML ファイルを生成するスクリプトを、機能ごとに複数のモジュールに分割しています。

## ファイル構成

### 設定・パラメータ
- **`config.py`** - 全プロジェクトで使用する定数とパラメータを管理
  - 曲率閾値、平滑化パラメータ、ファイルパス等
  - パラメータ調整時はこのファイルを編集

### データ入出力
- **`data_loader.py`** - DAT ファイルからの点群データ読み込み
  - 複数ファイルの統合読み込み
  - 座標系の変換（Y軸反転）

- **`vrml_output.py`** - 処理結果を VRML ファイルに出力
  - Shape（形状）の VRML 形式での記述
  - 地面（緑）と建物（灰色）の色分け出力

### グリッド・座標処理
- **`grid.py`** - グリッド生成と座標のグループ化
  - `align_axis()` - 近い座標値をグループ化
  - `create_grid()` - 2D グリッド作成と点のマッピング

### ポイント処理
- **`point_processing.py`** - 点群の基本処理
  - `miss_point()` - 欠損値の補完
  - `make_valid_grid()` - 有効な点の判定

### 地面処理
- **`ground_processing.py`** - 地面の抽出から出力まで
  - `judge_field()` - 地面と建物の分離（領域成長法）
  - `fill_ground_holes()` - 地面の欠損補完
  - `smoothing_field()` - 地面の平滑化
  - `process_ground()` - 地面の一括処理

### 建物処理
- **`building_processing.py`** - 建物の分離とグループ化
  - `divide_buildings()` - 隣接する建物をグループ分け
  - `extract_building_groups()` - 建物ごとの点抽出と三角形分割

### 曲率処理
- **`curvature.py`** - 曲率計算と点削減
  - `calc_curvs()` - 曲率の計算（2次微分ベース）
  - `reduce_points()` - 曲率閾値による点の削減

### 三角形分割
- **`triangulation.py`** - Delaunay 三角形分割
  - `triangulate()` - XY 平面でのドロネー分割
  - 反時計回りの頂点順序を統一

### メインスクリプト
- **`combine_main.py`** - 全処理の流れをコントロール
  - 各モジュールを呼び出して処理を実行
  - 統計情報の表示

## 実行方法

```bash
# 仮想環境の作成と有効化
python3 -m venv venv
source venv/bin/activate

# 依存ライブラリのインストール
pip install numpy scipy

# メインスクリプト実行
python combine_main.py
```

## モジュール間の依存関係

```
config.py （全モジュールで使用）
    ↑
    ├── data_loader.py
    ├── grid.py
    ├── point_processing.py
    ├── ground_processing.py
    ├── building_processing.py
    ├── curvature.py
    ├── triangulation.py
    └── vrml_output.py
         ↑
    combine_main.py （全モジュールを統合）
```

## 開発ガイド

### パラメータの追加・変更
1. `config.py` に定数を追加
2. 該当するモジュールでインポート
3. 必要に応じて `combine_main.py` を更新

### 新しい処理機能の追加
1. 機能に応じて新しいモジュール `feature_name.py` を作成
2. 関連する関数を実装
3. `combine_main.py` で呼び出し

### モジュールの編集
- 各モジュールは独立して編集可能
- インポート依存関係を確認してから変更
- テストは `test_modules.py` で実行可能

## 処理フロー

```
1. データ読み込み (data_loader.py)
         ↓
2. グリッド生成 (grid.py)
         ↓
3. ポイント処理 (point_processing.py)
   - 欠損補完
   - 有効性判定
         ↓
4. 地面処理 (ground_processing.py)
   - 地面抽出
   - 欠損補完
   - 平滑化
         ↓
5. 建物処理 (building_processing.py)
   - 建物抽出
   - グループ分け
         ↓
6. 曲率計算・点削減 (curvature.py)
   - 地面の曲率計算
   - 建物の曲率計算
   - 点の選別
         ↓
7. 三角形分割 (triangulation.py)
         ↓
8. VRML 出力 (vrml_output.py)
```

## テスト

単体テストを実行するには：

```bash
source venv/bin/activate
python test_modules.py
```

## 旧版との互換性

`combine.py` は元の実装版です。モジュール化版 `combine_main.py` と同じ結果を出力します。
