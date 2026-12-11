import sys
import numpy as np
from collections import deque
from scipy.spatial import Delaunay, QhullError
from scipy.ndimage import label
import time

# 今のところベスト
"""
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
実行時間: 594.69秒
実行時間: 483.31秒
"""
# ==============================
# パラメータ
# ==============================

# 曲率の閾値
ground_sikii = 3
building_sikii = 1

# 地面と建物のcreaseAngle（単位：ラジアン）
ground_crease_angle = 2 #1.0
building_crease_angle = 1.5 #1.0

# 地面判定
GROUND_RATE = 0.3
GROUND_BORDER = 0.7

# 地面の平滑化
SMOOTH_ROUNDS = 3
SMOOTH_BORDER = 0.7

# 点数が少ない建物を除外する閾値
MIN_BUILDING_POINTS = 100

output_file = f"sikii_{ground_sikii}_{building_sikii}.wrl"


files = [
    "53394610_dsm_1m.dat",
    "53394611_dsm_1m.dat",
    "53394620_dsm_1m.dat",
    "53394621_dsm_1m.dat",
    "53394630_dsm_1m.dat",
    "53394631_dsm_1m.dat",
    "53394640_dsm_1m.dat",
    "53394641_dsm_1m.dat",
]


# ==============================
# データ読み込み
# ==============================

def read_dad():
    """グリッド作成に使うX座標と符号反転したY座標を読み込む."""
    coordinate_parts = []

    for filename in files:
        with open(filename) as f:
            coordinate_parts.append(
                np.loadtxt(f, usecols=(0, 1, 2), dtype=np.float32, ndmin=2)
            )

    points = np.concatenate(coordinate_parts, axis=0)
    points[:, 1] *= -1
    return points


# ==============================
# 座標のグループ化
# ==============================

def align_axis(values, eps):
    """近い値を同じ座標としてグループ化する."""
    if not np.isfinite(values).all():
        raise ValueError("座標に有限でない値が含まれています")

    order = np.argsort(values)
    sorted_values = values[order]
    starts = np.r_[0, np.flatnonzero(np.diff(sorted_values) > eps) + 1]
    ends = np.r_[starts[1:], values.size]
    centers = np.add.reduceat(sorted_values, starts) / (ends - starts)

    indices = np.empty(values.size, dtype=np.int32)
    for index, (start, end) in enumerate(zip(starts, ends)):
        indices[order[start:end]] = index

    return indices, centers


# ==============================
# 欠損点の補完
# ==============================

def miss_point(points, grid):#ここを自分で作る＃二次元配列のgridを受け取り、欠損値を補完する関数を作る
    #欠損値(-9999.99)を補完する.

    L = []
    #欠損点を見つけたら、その点の周囲八つを見て小さい方から見て4番目の値を欠損点の値にする

    #すべての点で欠損点を探す
    for i in range(len(grid)):
        for j in range(len(grid[i])):

            if grid[i][j] == -1: #変更：点が存在しないマスを除外
                continue

            if points[grid[i][j], 2] == -9999.99:
                #周囲八つの点を見て小さい方から見て4番目の値を欠損点の値にする
                neighbors = []
                for x in range(-1, 2):
                    for y in range(-1, 2):
                        if x == 0 and y == 0:#自分自身の点は除外する
                            continue

                        if 0 <= i + x < len(grid) and 0 <= j + y < len(grid[i]): # 変更：列数の確認先を修正
                            if grid[i + x][j + y] == -1: # 変更：周囲に点がない場合を除外
                                continue

                            if points[grid[i + x][j + y], 2] != -9999.99 and np.isfinite(points[grid[i + x][j + y], 2]): # 変更：無限大やnanも除外
                                neighbors.append(points[grid[i + x][j + y], 2])

                if len(neighbors) > 0: # 変更：周囲に有効な点がある場合だけ補完
                    neighbors.sort()
                    points[grid[i][j], 2] = neighbors[(len(neighbors) - 1) // 2]#小さい方から見て4番目の値を欠損点の値にする

# ==============================
# 有効な点の判定
# ==============================

def make_valid_grid(points, grid):
    """欠損点を除いた有効な点の位置をTrueにする."""

    valid_grid = grid >= 0

    for i in range(len(grid)):
        for j in range(len(grid[i])):

            if valid_grid[i, j]:

                point_id = grid[i, j]

                if points[point_id, 2] == -9999.99 or not np.isfinite(points[point_id, 2]):
                    valid_grid[i, j] = False # 変更：無効な点の場所をFalseにする

    return valid_grid


# ==============================
# 地面と建物の分離
# ==============================

def judge_field(points, grid, valid_grid):
    """低い点を基準にして、隣接する地面の点を判定する."""

    ground_grid = np.zeros(grid.shape, dtype=bool)

    valid_ids = grid[valid_grid]    #有効点のみ
    heights = points[valid_ids, 2]  #Z座標を.

    if len(heights) == 0:
        return ground_grid

    # 高さが低い方から GROUND_RATE（一旦30）%の点を開始地点にする
    border = np.percentile(heights, GROUND_RATE * 100)

    seeds = valid_grid & (points[np.maximum(grid, 0), 2] <= border)

    queue = deque()

    for i, j in zip(*np.where(seeds)):
        ground_grid[i, j] = True
        queue.append((i, j))

    # 地面の点から上下左右に探索する
    while queue:

        i, j = queue.popleft()
        current_id = grid[i, j]
        current_z = points[current_id, 2]

        for x, y in [(0, 1), (0, -1), (1, 0), (-1, 0)]:

            ni = i + x
            nj = j + y
            # gridの範囲外なら飛ばす
            if not (0 <= ni < len(grid) and 0 <= nj < len(grid[i])):
                continue

            # 有効な点がない場合、すでに地面なら飛ばす
            if not valid_grid[ni, nj] or ground_grid[ni, nj]:
                continue

            neighbor_id = grid[ni, nj]
            neighbor_z = points[neighbor_id, 2]

            # 隣の点の高さの差がGROUND_BORDER(0.7？)以下なら地面にする
            if neighbor_z - current_z <= GROUND_BORDER:
                ground_grid[ni, nj] = True
                queue.append((ni, nj))

    return ground_grid


# ==============================
# 地面の補完
# ==============================

def fill_ground_holes(points, grid, ground_grid):
    """地面の高さを行ごと（？でいいのか）に補間する."""

    ground_surface = np.full(grid.shape, np.nan)

    #行ごと
    for i in range(len(grid)):

        # その行にある地面の点を取得
        ground_cols = np.where(ground_grid[i])[0]

        if len(ground_cols) == 0:
            continue

        ground_ids = grid[i, ground_cols]
        ground_heights = points[ground_ids, 2]

        # 地面の点が1つだけの場合
        if len(ground_cols) == 1:
            ground_surface[i, :] = ground_heights[0]
        else:
            ground_surface[i, :] = np.interp(
                np.arange(len(x_grid)), #補完したいとこ含め、列全体.
                ground_cols,    #地面のある列.
                ground_heights  #地面のある列の高さ.
            )
        #↑直線で補完的な
    return ground_surface


# ==============================
# 地面の平滑化
# ==============================

def smoothing_field(ground_surface):
    """地面の高さを四近傍平均で平滑化(Z座標変更のみ 削減はしない)."""
    #SMOOTH_ROUNDS 平滑化回数(かりに３)
    for _ in range(SMOOTH_ROUNDS):

        new_surface = ground_surface.copy()
        # 端を除いて調べる
        for i in range(1, len(ground_surface) - 1):
            for j in range(1, len(ground_surface[i]) - 1):

                #最後に更新するために コピー.
                current_z = ground_surface[i, j]

                #ないなら飛ばす
                if not np.isfinite(current_z):
                    continue

                neighbors = []

                for x, y in [(0, 1), (0, -1), (1, 0), (-1, 0)]:

                    neighbor_z = ground_surface[i + x, j + y]

                    if not np.isfinite(neighbor_z):
                        continue

                    if abs(neighbor_z - current_z) <= SMOOTH_BORDER:
                        neighbors.append(neighbor_z)

                if len(neighbors) > 0:
                    new_surface[i, j] = (
                        current_z + sum(neighbors)
                    ) / (len(neighbors) + 1)
        #更新
        ground_surface = new_surface

    return ground_surface


# ==============================
# 曲率計算
# ==============================

def calc_curvs(points, grid, target_grid, height_grid):
    """指定された点について曲率を計算する."""

    curvs = [-1] * len(points)

    dx = 1.0
    dy = 1.0
    #橋除く.
    for i in range(1, len(y_grid) - 1):
        for j in range(1, len(x_grid) - 1):

            point_id = grid[i, j]

            if point_id < 0 or not target_grid[i, j]:
                continue

            # 周囲3×3に高さがない場合は計算しない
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

    valid_curvs = [c for c in curvs if c >= 0]
    """ 
    もう消していいかも
    if len(valid_curvs) > 0:
        print("曲率最大:", max(valid_curvs))
        print("曲率最小:", min(valid_curvs))
    """
    return curvs


# ==============================
# 点群の削減
# ==============================

def reduce_points2(points, curvs, sikii, target_grid):
    """曲率の閾値に基づいて点を削減する."""

    keep = np.zeros(len(points), dtype=bool)

    for i in range(len(points)):
        if target_grid[i] and (curvs[i] == -1 or curvs[i] >= sikii):
            keep[i] = True

    return keep


# ==============================
# 建物のグループ分け
# ==============================

def divide_buildings(building_grid):
    """隣接する建物の点をグループ分けする."""

    structure = np.array([
        [0, 1, 0],
        [1, 1, 1],
        [0, 1, 0]
    ])

    labels, count = label(building_grid, structure)
    #labelsは各マスがどのグループか番号が入る countは建物の数
    return labels, count


# ==============================
# 三角形分割
# ==============================

def triangulate(points):
    """XY平面でドロネー三角形分割する."""

    if len(points) < 3:
        return np.empty((0, 3), dtype=int)

    xy_points = points[:, :2]

    #追加 うまくいかないときある。
    try:
        triangles = Delaunay(xy_points).simplices
    except QhullError:
        print("三角形分割できない点群がありました")
        return np.empty((0, 3), dtype=int)

    # 三角形の頂点を反時計回りに統一
    for triangle in triangles:

        a = points[triangle[0]]
        b = points[triangle[1]]
        c = points[triangle[2]]

        cross = (
            (b[0] - a[0]) * (c[1] - a[1])
            - (b[1] - a[1]) * (c[0] - a[0])
        )

        if cross < 0:
            triangle[1], triangle[2] = triangle[2], triangle[1]

    return triangles


# ==============================
# VRML出力
# ==============================

def write_shape(f, points, triangles, color, crease_angle):
    """1つのShapeをVRMLに出力する."""

    if len(points) < 3 or len(triangles) == 0:
        return

    # VRMLの座標: x=X, y=Z(高さ), z=-Y
    vrml_points = np.column_stack([
        points[:, 0],
        points[:, 2],
        points[:, 1]
    ])

    f.write("Shape {\n")
    f.write(
        "  appearance Appearance { material Material { "
        f"diffuseColor {color[0]} {color[1]} {color[2]} "
        "ambientIntensity 0.25 "
        "} }\n"
    )

    f.write("  geometry IndexedFaceSet {\n")
    f.write("    solid FALSE\n")
    f.write(f"    creaseAngle {crease_angle}\n")
    f.write("    coord Coordinate {\n")
    f.write("      point [\n")

    for point in vrml_points:
        f.write(
            f"        {point[0]} {point[1]} {point[2]},\n"
        )

    f.write("      ]\n")
    f.write("    }\n")
    f.write("    coordIndex [\n")

    for triangle in triangles:
        f.write(
            f"        {triangle[0]},"
            f"{triangle[1]},"
            f"{triangle[2]},-1,\n"
        )

    f.write("    ]\n")
    f.write("  }\n")
    f.write("}\n")


def write_vrml(path, ground_points, ground_triangles, building_groups):
    """地面と建物を別々のShapeとしてVRMLに出力する."""

    with open(path, "w") as f:

        f.write("#VRML V2.0 utf8\n")

        # 地面（緑色）
        write_shape(
            f,
            ground_points,
            ground_triangles,
            (0.3, 0.5, 0.3),
            ground_crease_angle
        )

        # 建物（灰色）
        for building_points, building_triangles in building_groups:

            write_shape(
                f,
                building_points,
                building_triangles,
                (0.7, 0.7, 0.7),
                building_crease_angle
            )


"""
ここからメイン
"""
start_time = time.perf_counter()

try:
    points = read_dad()

except FileNotFoundError as error:
    print(f"ファイルが見つかりません: {error.filename}")
    sys.exit(1)


print("読み込み点数:", len(points))


# グリッド作成
EPS_X = 0.3
EPS_Y = 0.3

cols, x_grid = align_axis(points[:, 0], EPS_X)
rows, y_grid = align_axis(points[:, 1], EPS_Y)

print("X方向の列数:", len(x_grid))
print("Y方向の行数:", len(y_grid))


grid = np.full(
    (len(y_grid), len(x_grid)),
    -1,
    dtype=int
)

grid[rows, cols] = np.arange(len(rows))


# 欠損点の補完
miss_point(points, grid)

# 有効な点を判定
valid_grid = make_valid_grid(points, grid)


# 地面と建物の分離
ground_grid = judge_field(points, grid, valid_grid)
building_grid = valid_grid & ~ground_grid


ground_before = np.count_nonzero(ground_grid)
building_before = np.count_nonzero(building_grid)

print("\n地面の処理前:", ground_before)
print("建物の処理前:", building_before)


# ==============================
# 地面の処理
# ==============================

# 地面の高さを補完
ground_surface = fill_ground_holes(
    points,
    grid,
    ground_grid
)

# 地面を平滑化
ground_surface = smoothing_field(ground_surface)

# 地面の点の高さを更新
for i, j in zip(*np.where(ground_grid)):
    point_id = grid[i, j]
    points[point_id, 2] = ground_surface[i, j]


# 地面の曲率計算
ground_curvs = calc_curvs(
    points,
    grid,
    ground_grid,
    ground_surface
)

# 地面の削減
ground_keep = reduce_points2(
    points,
    ground_curvs,
    ground_sikii,
    np.isin(np.arange(len(points)), grid[ground_grid])
)

ground_points = points[ground_keep]


# ==============================
# 建物の処理
# ==============================

# 地面の平滑化前の高さを使うため、建物の高さを保存
building_height_grid = np.full(grid.shape, np.nan)

for i, j in zip(*np.where(building_grid)):
    point_id = grid[i, j]
    building_height_grid[i, j] = points[point_id, 2]


# 建物の曲率計算
building_curvs = calc_curvs(
    points,
    grid,
    building_grid,
    building_height_grid
)

# 建物の削減判定
building_keep = reduce_points2(
    points,
    building_curvs,
    building_sikii,
    np.isin(np.arange(len(points)), grid[building_grid])
)


# 建物をグループ分け
building_labels, building_count = divide_buildings(building_grid)

building_groups = []
building_after = 0

for group_id in range(1, building_count + 1):

    group_grid = building_labels == group_id
    group_ids = grid[group_grid]

    # 点数が少ない建物は除外
    if len(group_ids) < MIN_BUILDING_POINTS:
        continue

    # 曲率によって点を削減
    selected_ids = group_ids[building_keep[group_ids]]

    if len(selected_ids) < 3:
        continue

    group_points = points[selected_ids]

    # 三角形分割
    group_triangles = triangulate(group_points)

    if len(group_triangles) == 0:
        continue

    building_groups.append(
        (group_points, group_triangles)
    )

    building_after += len(group_points)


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
# VRML出力
# ==============================

print("\n地面の三角形数:", len(ground_triangles))

building_triangle_count = sum(
    len(triangles) for _, triangles in building_groups
)

print("建物の三角形数:", building_triangle_count)

write_vrml(
    output_file,
    ground_points,
    ground_triangles,
    building_groups
)

print("VRML出力:", output_file)

end_time = time.perf_counter()
print("実行時間:", f"{end_time - start_time:.2f}秒")