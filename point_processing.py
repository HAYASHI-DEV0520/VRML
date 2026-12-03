# ==============================
# 欠損点補完・有効点判定
# ==============================

import numpy as np


def miss_point(points, grid):
    """欠損値(-9999.99)を補完する.
    
    欠損点を見つけたら、その点の周囲八つを見て小さい方から見て
    4番目の値を欠損点の値にする
    """
    for i in range(len(grid)):
        for j in range(len(grid[i])):

            if grid[i][j] == -1:
                continue

            if points[grid[i][j], 2] == -9999.99:
                neighbors = []
                for x in range(-1, 2):
                    for y in range(-1, 2):
                        if x == 0 and y == 0:
                            continue

                        if 0 <= i + x < len(grid) and 0 <= j + y < len(grid[i]):
                            if grid[i + x][j + y] == -1:
                                continue

                            neighbor_val = points[grid[i + x][j + y], 2]
                            if neighbor_val != -9999.99 and np.isfinite(neighbor_val):
                                neighbors.append(neighbor_val)

                if len(neighbors) > 0:
                    neighbors.sort()
                    points[grid[i][j], 2] = neighbors[(len(neighbors) - 1) // 2]


def make_valid_grid(points, grid):
    """欠損点を除いた有効な点の位置をTrueにする."""
    valid_grid = grid >= 0

    for i in range(len(grid)):
        for j in range(len(grid[i])):
            if valid_grid[i, j]:
                point_id = grid[i, j]
                if points[point_id, 2] == -9999.99 or not np.isfinite(points[point_id, 2]):
                    valid_grid[i, j] = False

    return valid_grid
