# ==============================
# メインスクリプト
# ==============================

import sys
import time
import numpy as np

from config import (
    OUTPUT_FILE, GROUND_SIKII, BUILDING_SIKII,
    EPS_X, EPS_Y
)
from data_loader import read_dad
from grid import create_grid
from point_processing import miss_point, make_valid_grid
from ground_processing import judge_field, process_ground
from curvature import calc_curvs, reduce_points
from building_processing import divide_buildings, extract_building_groups
from triangulation import triangulate
from vrml_output import write_vrml
from rmse import calculate_rmse

start_time = time.perf_counter()

try:
    points = read_dad()
except FileNotFoundError as error:
    print(f"ファイルが見つかりません: {error.filename}")
    sys.exit(1)

print("読み込み点数:", len(points))

# グリッド作成
grid, x_grid, y_grid = create_grid(points, EPS_X, EPS_Y)

print("X方向の列数:", len(x_grid))
print("Y方向の行数:", len(y_grid))

# 欠損点の補完
miss_point(points, grid)

# 有効な点を判定
valid_grid = make_valid_grid(points, grid)

# 地面と建物の分離
ground_grid = judge_field(points, grid, valid_grid)
building_grid = valid_grid & ~ground_grid   #有効点と地面の差集合が建物と森

ground_before = np.count_nonzero(ground_grid)
building_before = np.count_nonzero(building_grid)

print("\n地面の処理前:", ground_before)
print("建物の処理前:", building_before)

# ==============================
# 地面の処理
# ==============================

ground_surface = process_ground(points, grid, ground_grid, x_grid)

ground_curvs = calc_curvs(points, grid, ground_grid, ground_surface)

ground_keep = reduce_points(
    points,
    ground_curvs,
    GROUND_SIKII,
    np.isin(np.arange(len(points)), grid[ground_grid])
)

ground_points = points[ground_keep]

# ==============================
# 建物の処理
# ==============================

# 建物のZ座標を取り出す
building_height_grid = np.full(grid.shape, np.nan)  #gridと同じ形 nanで初期化
building_height_grid[building_grid] = points[grid[building_grid], 2]    #building_grid が True の場所だけを取りだし、Z座標を取得.

building_curvs = calc_curvs(
    points, grid, building_grid, building_height_grid
)

building_keep = reduce_points(
    points,
    building_curvs,
    BUILDING_SIKII,
    np.isin(np.arange(len(points)), grid[building_grid])
)

building_labels, building_count = divide_buildings(building_grid)
"""グループ分けした建物で3角形分割を行う."""
building_groups, building_after = extract_building_groups(
    points, grid, building_grid, building_labels, building_count,
    building_keep, triangulate
)

# ==============================
# 地面の三角形分割
# ==============================

ground_triangles = triangulate(ground_points)

# ==============================
# 削減結果
# ==============================

ground_after = len(ground_points)
total_before = ground_before + building_before
total_after = ground_after + building_after

print("\n---------- 削減結果 ----------")

print("地面")
print("処理前:", ground_before)
print("処理後:", ground_after)
if ground_before > 0:
    print("削減率:", f"{(1 - ground_after / ground_before) * 100:.2f}%")

print("\n建物")
print("処理前:", building_before)
print("処理後:", building_after)
if building_before > 0:
    print("削減率:", f"{(1 - building_after / building_before) * 100:.2f}%")

print("\n全体")
print("処理前:", total_before)
print("処理後:", total_after)
if total_before > 0:
    print("削減率:", f"{(1 - total_after / total_before) * 100:.2f}%")

# ==============================
# RMSEによる形状の誤差評価
# ==============================

# 元の地面と建物の点群
ground_original = points[grid[ground_grid]]
building_original = points[grid[building_grid]]

# 削減後の建物点群をまとめる
if len(building_groups) > 0:
    building_reduced = np.vstack(
        [group_points for group_points, triangles in building_groups]
    )
else:
    building_reduced = np.empty((0, 3))

print("\n---------- RMSEによる誤差評価 ----------")

ground_rmse = calculate_rmse(
    ground_original, ground_points
)

building_rmse = calculate_rmse(
    building_original, building_reduced
)

print("地面のRMSE:", f"{ground_rmse:.4f}" if ground_rmse is not None else "計算不可")
print("建物のRMSE:", f"{building_rmse:.4f}" if building_rmse is not None else "計算不可")

# 全体のRMSE
all_original = np.vstack([ground_original, building_original])
all_reduced = np.vstack([ground_points, building_reduced])

total_rmse = calculate_rmse(all_original, all_reduced)

print("全体のRMSE:", f"{total_rmse:.4f}" if total_rmse is None else "計算不可")
# ==============================
# VRML出力
# ==============================

print("\n地面の三角形数:", len(ground_triangles))

building_triangle_count = sum(
    len(triangles) for _, triangles in building_groups
)

print("建物の三角形数:", building_triangle_count)

write_vrml(output_file := OUTPUT_FILE, ground_points, ground_triangles, building_groups)

print("VRML出力:", output_file)

end_time = time.perf_counter()
print("実行時間:", f"{end_time - start_time:.2f}秒")
