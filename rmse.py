
# rmse.py

import numpy as np
from scipy.spatial import cKDTree


def calculate_rmse(original_points, reduced_points):
    # 削減後の点がない場合
    if len(reduced_points) == 0:
        return None

    # 削減後の点群からXY座標の検索用ツリーを作成
    tree = cKDTree(reduced_points[:, :2])

    sum_squared_error = 0
    count = 0

    # 一度に処理する点数
    batch_size = 100000

    # 元の点群を分割して処理
    for start in range(0, len(original_points), batch_size):
        original_batch = original_points[start:start + batch_size]

        # XY座標が最も近い削減後の点を探す
        distances, indices = tree.query(original_batch[:, :2])

        # Z座標の差を計算
        errors = original_batch[:, 2] - reduced_points[indices, 2]

        # 誤差の二乗を合計
        sum_squared_error += np.sum(errors ** 2)
        count += len(errors)

    # RMSEを計算
    rmse = np.sqrt(sum_squared_error / count)

    return rmse
