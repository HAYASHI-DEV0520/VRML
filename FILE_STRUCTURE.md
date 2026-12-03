# VRML 処理スクリプト - ファイル構成概要

## 📁 プロジェクト構成

```
VRML/
├── 【メインスクリプト】
│   ├── combine.py              # 元の一体型スクリプト（参考用）
│   └── combine_main.py         # 新しいモジュール統合版 ★メイン
│
├── 【設定・パラメータ】
│   └── config.py               # 全プロジェクトの定数・パラメータ管理
│
├── 【データ入出力】
│   ├── data_loader.py          # DAT ファイル読み込み
│   └── vrml_output.py          # VRML ファイル出力
│
├── 【グリッド・座標処理】
│   └── grid.py                 # グリッド生成、座標グループ化
│
├── 【ポイント処理】
│   └── point_processing.py     # 欠損補完、有効性判定
│
├── 【地面処理】
│   └── ground_processing.py    # 地面抽出、補完、平滑化
│
├── 【建物処理】
│   └── building_processing.py  # 建物抽出、グループ分け
│
├── 【曲率計算・削減】
│   └── curvature.py            # 曲率計算、点削減
│
├── 【三角形分割】
│   └── triangulation.py        # Delaunay 三角形分割
│
├── 【テスト】
│   └── test_modules.py         # モジュール単体テスト
│
├── 【ドキュメント】
│   ├── MODULES_README.md       # 詳細ガイド
│   └── FILE_STRUCTURE.md       # このファイル
│
├── venv/                       # Python 仮想環境
│
└── 【出力・入力ファイル】
    ├── 53394610_dsm_1m.dat     # 入力ファイル
    ├── 53394611_dsm_1m.dat
    ├── ...
    └── sikii_3_1.wrl           # 出力ファイル
```

## 🎯 各モジュールの役割

| ファイル | 役割 | 編集者 |
|---------|------|--------|
| `config.py` | パラメータ管理（曲率閾値など） | パラメータ調整担当 |
| `data_loader.py` | ファイル読み込み処理 | I/O 担当 |
| `grid.py` | グリッド生成と座標変換 | グリッド処理担当 |
| `point_processing.py` | 欠損補完・有効性判定 | ポイント処理担当 |
| `ground_processing.py` | 地面分離・平滑化処理 | 地面処理担当 |
| `building_processing.py` | 建物分離・グループ化 | 建物処理担当 |
| `curvature.py` | 曲率計算・点削減 | 曲率処理担当 |
| `triangulation.py` | 三角形分割処理 | 3D処理担当 |
| `vrml_output.py` | VRML ファイル出力 | 出力処理担当 |
| `combine_main.py` | 全処理の統合・制御 | システム統合担当 |

## 🔄 処理フロー

```
                       config.py（全部で使用）
                           ↓
   data_loader.py ← 入力ファイル ← grid.py ← point_processing.py
         ↓                                           ↓
    points                                     valid_grid
         ↓                                           ↓
   ground_processing.py ←─────────────── building_processing.py
    (地面抽出・平滑化)              (建物抽出・グループ化)
         ↓                                           ↓
   ground_surface                           building_grid
         ↓                                           ↓
   curvature.py（地面曲率） ───── curvature.py（建物曲率）
         ↓                                           ↓
   ground_keep                            building_keep
         ↓                                           ↓
   triangulation.py ← ─── ─── ─── ─── ─→ triangulation.py
   (地面三角形)                        (建物三角形)
         ↓                                           ↓
   ground_triangles                    building_groups
         ↓                                           ↓
   ───────────────── vrml_output.py ─────────────
                      (VRML 出力)
                           ↓
                      sikii_*.wrl
```

## 📊 実行結果例

```
読み込み点数: 8365751
X方向の列数: 2265
Y方向の行数: 3699

地面の処理前: 3708394
建物の処理前: 4657357

---------- 削減結果 ----------
地面
処理前: 3708394
処理後: 257841
削減率: 93.05%

建物
処理前: 4657357
処理後: 3262764
削減率: 29.94%

全体
処理前: 8365751
処理後: 3520605
削減率: 57.92%

地面の三角形数: 514278
建物の三角形数: 6481430
VRML出力: sikii_3_1.wrl
実行時間: 111.96秒
```

## 💡 編集のポイント

### パラメータ調整
→ `config.py` のみ編集

### 地面処理の改善
→ `ground_processing.py` を編集

### 建物処理の改善
→ `building_processing.py` を編集

### 曲率計算の最適化
→ `curvature.py` を編集

### 新しい機能追加
→ 新しいモジュール作成 → `combine_main.py` で呼び出し

## 🧪 テスト実行

```bash
source venv/bin/activate
python test_modules.py
```

## ✅ 利点

✨ **責任の分離** - 各モジュールが単一の責任を持つ
✨ **保守性向上** - 修正・改善が容易
✨ **並行開発** - 複数人で異なるモジュールを同時編集可能
✨ **テスト容易** - 各モジュールを独立してテスト可能
✨ **再利用性** - 他のプロジェクトでモジュール再利用可能
