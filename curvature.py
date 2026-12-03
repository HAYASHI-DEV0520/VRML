# ==============================
# 曲率計算・点削減
# ==============================

import numpy as np


def calc_curvs(points, grid, target_grid, height_grid):
    """指定された点について曲率を計算する."""
    curvs = [-1] * len(points)

    dx = 1.0
    dy = 1.0

    for i in range(1, len(height_grid) - 1):
        for j in range(1, len(height_grid[i]) - 1):
            point_id = grid[i, j]

            if point_id < 0 or not target_grid[i, j]:
                continue

            area = height_grid[i-1:i+2, j-1:j+2]

            if not np.isfinite(area).all():
                continue

            Dxx = (
                height_grid[i, j+1]
                - 2 * height_grid[i, j]
                + height_grid[i, j-1]
            ) / dx**2

            Dyy = (
                height_grid[i+1, j]
                - 2 * height_grid[i, j]
                + height_grid[i-1, j]
            ) / dy**2

            Dxy = (
                height_grid[i+1, j+1]
                - height_grid[i+1, j-1]
                - height_grid[i-1, j+1]
                + height_grid[i-1, j-1]
            ) / (4 * dx * dy)

            curv = np.sqrt(Dxx**2 + 2 * Dxy**2 + Dyy**2)
            curvs[point_id] = curv

    return curvs


def reduce_points(points, curvs, threshold, target_grid):
    """曲率の閾値に基づいて点を削減する."""
    keep = np.zeros(len(points), dtype=bool)

    for i in range(len(points)):
        if target_grid[i] and (curvs[i] == -1 or curvs[i] >= threshold):
            keep[i] = True

    return keep
