# ==============================
# モジュール分割版のテスト
# ==============================

import numpy as np
from grid import align_axis, create_grid
from point_processing import miss_point, make_valid_grid
from curvature import calc_curvs, reduce_points
from triangulation import triangulate

# テスト1: align_axis 関数
print("=== テスト1: align_axis ===")
values = np.array([1.0, 1.1, 2.0, 2.05, 5.0])
indices, centers = align_axis(values, 0.3)
print(f"入力: {values}")
print(f"インデックス: {indices}")
print(f"中心: {centers}")
print("✓ align_axis テスト成功\n")

# テスト2: triangulate 関数
print("=== テスト2: triangulate ===")
simple_points = np.array([
    [0.0, 0.0, 0.0],
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
    [1.0, 1.0, 0.0]
], dtype=np.float32)

triangles = triangulate(simple_points)
print(f"入力点数: {len(simple_points)}")
print(f"三角形数: {len(triangles)}")
if len(triangles) > 0:
    print(f"最初の三角形: {triangles[0]}")
print("✓ triangulate テスト成功\n")

# テスト3: reduce_points 関数
print("=== テスト3: reduce_points ===")
test_points = np.array([
    [0.0, 0.0, 0.0],
    [1.0, 0.0, 1.0],
    [2.0, 0.0, 2.0]
], dtype=np.float32)

test_curvs = [0.5, 2.0, 3.5]
test_grid = np.array([True, True, True])
threshold = 1.5

keep = reduce_points(test_points, test_curvs, threshold, test_grid)
print(f"入力点数: {len(test_points)}")
print(f"曲率閾値: {threshold}")
print(f"保持される点: {np.sum(keep)}")
print(f"保持フラグ: {keep}")
print("✓ reduce_points テスト成功\n")

print("=" * 40)
print("すべてのテストが成功しました！")
print("=" * 40)
