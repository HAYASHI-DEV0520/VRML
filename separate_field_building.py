import os
import sys
import numpy as np
from scipy.spatial import Delaunay, QhullError
from scipy import ndimage as ndi


# 以下に閾値を設定
sikii = 1
output_file = f"sikii_{sikii}.wrl"

# 地面判定の閾値（古いjudge_field.pyと同じ）
GROUND_BORDER = 0.7
GROUND_RATE = 0.3

# 地面平滑化の設定（古いsmoothing_field.pyと同じ）
SMOOTH_BORDER = 0.7
SMOOTH_ROUNDS = 3

# 建物の最小点数（古いcompression_building.pyを参考）
MIN_BUILDING_POINTS = 100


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


def read_dad():
    """グリッド作成に使うX座標と符号反転したY座標を読み込む."""
    coordinate_parts = []

    for filename in files:
        with open(filename) as f:
            coordinate_parts.append(
                np.loadtxt(f, usecols=(0, 1, 2),
                           dtype=np.float32, ndmin=2)
            )

    points = np.concatenate(coordinate_parts, axis=0)
    points[:, 1] *= -1

    return points


# 近い値でグループ化
def align_axis(values, eps):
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


# 欠損値(-9999.99)を補完する
def miss_point(points, grid):

    updates = []

    for i in range(len(grid)):
        for j in range(grid.shape[1]):

            point_id = grid[i, j]

            # 格子に点が存在しない場合
            if point_id < 0:
                continue

            if points[point_id, 2] != -9999.99:
                continue

            # 周囲8点の高さを調べる
            neighbors = []

            for x in range(-1, 2):
                for y in range(-1, 2):

                    if x == 0 and y == 0:
                        continue

                    ni = i + x
                    nj = j + y

                    if not (0 <= ni < grid.shape[0]
                            and 0 <= nj < grid.shape[1]):
                        continue

                    neighbor_id = grid[ni, nj]

                    if neighbor_id < 0:
                        continue

                    z = points[neighbor_id, 2]

                    if z != -9999.99 and np.isfinite(z):
                        neighbors.append(z)

            if len(neighbors) > 0:
                neighbors.sort()

                # 小さい方から中央の値を採用
                value = neighbors[(len(neighbors) - 1) // 2]
                updates.append((point_id, value))

    # 補完値をまとめて反映する
    for point_id, value in updates:
        points[point_id, 2] = value


# 曲率計算
def calc_curvs(points, grid, z_grid=None):
    """
    曲率を計算しpointsのインデックス順にcurvsに格納する。
    必ず残す点（外周など）は-1を返す。
    """

    if z_grid is None:
        z_grid = np.full(grid.shape, np.nan, dtype=np.float32)

        valid = grid >= 0
        z_grid[valid] = points[grid[valid], 2]

    curvs = np.full(len(points), -1, dtype=np.float32)

    dx = 1.0
    dy = 1.0

    # 3×3の範囲がすべて有効な点だけ計算する
    center = grid[1:-1, 1:-1]

    valid = (
        (grid[:-2, :-2] >= 0) &
        (grid[:-2, 1:-1] >= 0) &
        (grid[:-2, 2:] >= 0) &
        (grid[1:-1, :-2] >= 0) &
        (grid[1:-1, 1:-1] >= 0) &
        (grid[1:-1, 2:] >= 0) &
        (grid[2:, :-2] >= 0) &
        (grid[2:, 1:-1] >= 0) &
        (grid[2:, 2:] >= 0)
    )

    valid &= (
        np.isfinite(z_grid[:-2, :-2]) &
        np.isfinite(z_grid[:-2, 1:-1]) &
        np.isfinite(z_grid[:-2, 2:]) &
        np.isfinite(z_grid[1:-1, :-2]) &
        np.isfinite(z_grid[1:-1, 1:-1]) &
        np.isfinite(z_grid[1:-1, 2:]) &
        np.isfinite(z_grid[2:, :-2]) &
        np.isfinite(z_grid[2:, 1:-1]) &
        np.isfinite(z_grid[2:, 2:])
    )

    # X方向の2階微分
    Dxx = (
        z_grid[1:-1, 2:]
        - 2 * z_grid[1:-1, 1:-1]
        + z_grid[1:-1, :-2]
    ) / dx**2

    # Y方向の2階微分
    Dyy = (
        z_grid[2:, 1:-1]
        - 2 * z_grid[1:-1, 1:-1]
        + z_grid[:-2, 1:-1]
    ) / dy**2

    # XY方向の2階微分
    Dxy = (
        z_grid[2:, 2:]
        - z_grid[2:, :-2]
        - z_grid[:-2, 2:]
        + z_grid[:-2, :-2]
    ) / (4 * dx * dy)

    curv = np.sqrt(Dxx**2 + 2 * Dxy**2 + Dyy**2)

    # 元のpointsのインデックスに対応させる
    curvs[center[valid]] = curv[valid]

    return curvs


# 曲率による点の削減
def reduce_points2(points, curvs, sikii):
    """
    曲率が閾値以上の点と、曲率が計算されなかった点を残す。
    """

    keep = (curvs == -1) | (curvs >= sikii)

    return points[keep]



# 地面判定
def judge_field(points, grid):
    """
    古いjudge_field.pyと同じ考え方で地面を判定する。
    低い方から30%をseedとして、上下左右に探索する。
    """

    rows, cols = grid.shape
    flat_grid = grid.ravel()

    # 有効な点の位置を取得
    valid_positions = np.flatnonzero(flat_grid >= 0)
    point_ids = flat_grid[valid_positions]

    valid_points = (
        (points[point_ids, 2] != -9999.99) &
        np.isfinite(points[point_ids, 2])
    )

    valid_positions = valid_positions[valid_points]
    point_ids = point_ids[valid_points]

    if len(valid_positions) == 0:
        return np.zeros(grid.shape, dtype=bool)

    heights = points[point_ids, 2]

    # 高さの低い方から30%をseedにする
    seed_count = max(1, int(len(valid_positions) * GROUND_RATE))

    seed_order = np.argpartition(
        heights, seed_count - 1
    )[:seed_count]

    seed_positions = valid_positions[seed_order]

    # 地面判定済みかどうか
    ground = np.zeros(grid.size, dtype=bool)

    # DFS用のキュー
    queue = np.empty(len(valid_positions), dtype=np.int32)

    ground[seed_positions] = True

    queue[:seed_count] = seed_positions

    head = 0
    tail = seed_count

    # 上下左右の4方向
    directions = [
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1)
    ]

    while head < tail:

        current = queue[head]
        head += 1

        i = current // cols
        j = current % cols

        current_id = flat_grid[current]
        current_z = points[current_id, 2]

        for di, dj in directions:

            ni = i + di
            nj = j + dj

            if not (0 <= ni < rows and 0 <= nj < cols):
                continue

            neighbor_pos = ni * cols + nj

            if ground[neighbor_pos]:
                continue

            neighbor_id = flat_grid[neighbor_pos]

            if neighbor_id < 0:
                continue

            neighbor_z = points[neighbor_id, 2]

            if neighbor_z == -9999.99 or not np.isfinite(neighbor_z):
                continue

            # 古い処理と同じく、一方向の高さ差で判定
            if neighbor_z - current_z <= GROUND_BORDER:

                ground[neighbor_pos] = True
                queue[tail] = neighbor_pos
                tail += 1

    print("地面点数:", np.count_nonzero(ground))

    return ground.reshape(grid.shape)


# 地面の穴を補完する
def fill_ground_holes(points, grid, ground_grid):

    z_grid = np.full(grid.shape, np.nan, dtype=np.float32)

    valid = grid >= 0
    ground_ids = grid[ground_grid]

    z_grid[ground_grid] = points[ground_ids, 2]

    # 各行について地面の高さを線形補間する
    for i in range(len(grid)):

        ground_cols = np.flatnonzero(
            ground_grid[i]
        )

        if len(ground_cols) == 0:
            continue

        # 行方向に補間
        interpolated = np.interp(
            np.arange(grid.shape[1]),
            ground_cols,
            z_grid[i, ground_cols]
        )

        # 元の点が存在する場所だけ補完する
        row_valid = valid[i]

        z_grid[i, row_valid] = interpolated[row_valid]

    return z_grid


# 地面の平滑化
def smoothing_field(z_grid, grid):

    z_grid = z_grid.copy()

    for l in range(SMOOTH_ROUNDS):

        print(f"地面平滑化ラウンド: {l + 1}")

        for i in range(grid.shape[0]):
            for j in range(grid.shape[1]):

                if grid[i, j] < 0 or not np.isfinite(z_grid[i, j]):
                    continue

                nums = []
                current_z = z_grid[i, j]

                # 左隣
                if j > 0 and np.isfinite(z_grid[i, j-1]):
                    if abs(z_grid[i, j-1] - current_z) <= SMOOTH_BORDER:
                        nums.append(z_grid[i, j-1])

                # 上隣
                if i > 0 and np.isfinite(z_grid[i-1, j]):
                    if abs(z_grid[i-1, j] - current_z) <= SMOOTH_BORDER:
                        nums.append(z_grid[i-1, j])

                # 下隣
                if i + 1 < grid.shape[0] and np.isfinite(z_grid[i+1, j]):
                    if abs(z_grid[i+1, j] - current_z) <= SMOOTH_BORDER:
                        nums.append(z_grid[i+1, j])

                # 右隣
                if j + 1 < grid.shape[1] and np.isfinite(z_grid[i, j+1]):
                    if abs(z_grid[i, j+1] - current_z) <= SMOOTH_BORDER:
                        nums.append(z_grid[i, j+1])

                # 周囲の点の平均に書き換える
                if len(nums) > 0:
                    z_grid[i, j] = sum(nums) / len(nums)

    return z_grid


# XY平面でドロネー三角形分割する
def triangulate(points):

    if len(points) < 3:
        return None

    triangles = Delaunay(points[:, :2]).simplices

    # 三角形の頂点を反時計回りに統一
    a = points[triangles[:, 0], :2]
    b = points[triangles[:, 1], :2]
    c = points[triangles[:, 2], :2]

    cross = (
        (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
        - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    )

    flip = cross < 0

    triangles[flip] = triangles[flip][:, [0, 2, 1]]

    return triangles


# VRMLのShapeを1つ書き込む
def write_shape(f, points, triangles, color):

    if triangles is None:
        return

    f.write("Shape {\n")

    f.write(
        "  appearance Appearance { material Material { "
        f"diffuseColor {color[0]} {color[1]} {color[2]} "
        "ambientIntensity 0.25 } }\n"
    )

    f.write("  geometry IndexedFaceSet {\n")
    f.write("    solid FALSE\n")
    f.write("    coord Coordinate {\n")
    f.write("      point [\n")

    # VRMLの座標: x=X, y=Z(高さ), z=-Y
    for point in points:

        f.write(
            f"        {point[0]} {point[2]} {point[1]},\n"
        )

    f.write("      ]\n")
    f.write("    }\n")

    f.write("    coordIndex [\n")

    for triangle in triangles:

        f.write(
            f"      {triangle[0]},"
            f"{triangle[1]},"
            f"{triangle[2]},-1,\n"
        )

    f.write("    ]\n")
    f.write("  }\n")
    f.write("}\n")


# 地面と建物を1つのWRLファイルに出力する
def write_vrml(path, ground_points, building_groups):

    print("地面の三角形分割開始")

    try:
        ground_triangles = triangulate(ground_points)
    except QhullError as error:
        print("地面の三角形分割に失敗:", error)
        ground_triangles = None

    with open(path, "w") as f:

        f.write("#VRML V2.0 utf8\n")

        # 地面を緑色で出力
        if ground_triangles is not None:
            write_shape(
                f,
                ground_points,
                ground_triangles,
                (0.35, 0.65, 0.35)
            )

        del ground_triangles

        # 建物を1棟ずつ別のShapeとして出力
        for i, building_points in enumerate(building_groups):

            print(f"建物{i + 1} 三角形分割")

            try:
                triangles = triangulate(building_points)

            except QhullError:
                print(f"建物{i + 1} の三角形分割に失敗")
                continue

            if triangles is not None:

                # 建物を茶色系で出力
                write_shape(
                    f,
                    building_points,
                    triangles,
                    (0.75, 0.45, 0.25)
                )

            del triangles

    print("VRML出力:", path)


# --------------------------------------------------
# メイン処理
# --------------------------------------------------

current_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(current_dir)


# ファイル読み込み
try:
    points = read_dad()

except FileNotFoundError as error:
    print(f"ファイルが見つかりません: {error.filename}")
    sys.exit(1)


print("元の点数:", len(points))


# 調整するパラメータ 同じグループにまとめる許容幅
EPS_X = 0.3
EPS_Y = 0.3

cols, x_grid = align_axis(points[:, 0], EPS_X)
rows, y_grid = align_axis(points[:, 1], EPS_Y)

print("X方向の列数:", len(x_grid))
print("Y方向の行数:", len(y_grid))


# 2次元配列を作成（-1は点が存在しない場所）
grid = np.full(
    (len(y_grid), len(x_grid)),
    -1,
    dtype=np.int32
)

# 格子に元の点の番号を格納
grid[rows, cols] = np.arange(len(rows))


# 欠損値を補完
print("欠損値補完開始")
miss_point(points, grid)
print("欠損値補完終了")


# --------------------------------------------------
# 曲率計算（元のDSMデータ）
# --------------------------------------------------

print("元のDSMの曲率計算開始")

if input("ENTERでcurvs.txtを読み込み、文字を入力すると再計算: "):

    curvs = calc_curvs(points, grid)

    with open("curvs.txt", "wt") as f:
        f.write("\n".join(map(str, curvs)))

else:

    try:
        with open("curvs.txt", "rt") as f:
            curvs = np.array(
                [float(line) for line in f.read().splitlines()],
                dtype=np.float32
            )

        if len(curvs) != len(points):
            print("曲率データの点数が異なるため再計算します")
            curvs = calc_curvs(points, grid)

    except FileNotFoundError:
        curvs = calc_curvs(points, grid)

print("元のDSMの曲率計算終了")


# --------------------------------------------------
# 地面と建物に分割
# --------------------------------------------------

print("地面判定開始")

ground_grid = judge_field(points, grid)

valid_grid = grid >= 0

# 地面以外を建物候補とする
building_grid = valid_grid & ~ground_grid

print("地面判定終了")
print("建物候補点数:", np.count_nonzero(building_grid))


# --------------------------------------------------
# 地面処理
# --------------------------------------------------

print("地面の穴補完開始")

ground_z_grid = fill_ground_holes(
    points,
    grid,
    ground_grid
)

print("地面の穴補完終了")


print("地面平滑化開始")

ground_z_grid = smoothing_field(
    ground_z_grid,
    grid
)

print("地面平滑化終了")


# 地面の高さを使って曲率を再計算
print("地面の曲率計算開始")

ground_curvs = calc_curvs(
    points,
    grid,
    ground_z_grid
)

print("地面の曲率計算終了")


# 地面の点を取り出す
ground_surface_mask = (
    valid_grid & np.isfinite(ground_z_grid)
)

ground_ids = grid[ground_surface_mask]

ground_points = points[ground_ids].copy()

# 補完・平滑化した地面の高さを反映
ground_points[:, 2] = ground_z_grid[ground_surface_mask]


# 曲率1以上と曲率が計算できなかった点を残す
ground_keep = (
    (ground_curvs[ground_ids] == -1) |
    (ground_curvs[ground_ids] >= sikii)
)

ground_points = ground_points[ground_keep]

print("地面の点数:", len(ground_points))


# --------------------------------------------------
# 建物処理
# --------------------------------------------------

print("建物の連結成分分割開始")

# 上下左右でつながった点を同じ建物グループにする
structure = np.array([
    [0, 1, 0],
    [1, 1, 1],
    [0, 1, 0]
], dtype=bool)

labels, num_buildings = ndi.label(
    building_grid,
    structure=structure
)

building_slices = ndi.find_objects(labels)

print("建物候補グループ数:", num_buildings)


building_groups = []

for building_id, area_slice in enumerate(building_slices, start=1):

    if area_slice is None:
        continue

    # 該当する建物の点を取得
    local_mask = labels[area_slice] == building_id

    if np.count_nonzero(local_mask) < MIN_BUILDING_POINTS:
        continue

    building_ids = grid[area_slice][local_mask]

    # 曲率1以上と曲率が計算できなかった点を残す
    building_curvs = curvs[building_ids]

    keep = (
        (building_curvs == -1) |
        (building_curvs >= sikii)
    )

    reduced_ids = building_ids[keep]

    if len(reduced_ids) < MIN_BUILDING_POINTS:
        continue

    building_points = points[reduced_ids].copy()

    building_groups.append(building_points)

    print(
        f"建物{len(building_groups)}:",
        "圧縮前", len(building_ids),
        "圧縮後", len(building_points)
    )


print("建物分割終了")
print("出力する建物数:", len(building_groups))


# --------------------------------------------------
# VRML出力
# --------------------------------------------------

print("VRML出力開始")

write_vrml(
    output_file,
    ground_points,
    building_groups
)

# --------------------------------------------------
# データ削減率の表示
# --------------------------------------------------

# 処理前の点数
before_ground = np.count_nonzero(ground_grid)
before_building = np.count_nonzero(building_grid)
before_total = len(points)

# 処理後の点数
after_ground = len(ground_points)
after_building = sum(len(group) for group in building_groups)
after_total = after_ground + after_building

# 削減率
ground_rate = (before_ground - after_ground) / before_ground * 100
building_rate = (before_building - after_building) / before_building * 100
total_rate = (before_total - after_total) / before_total * 100

# 結果表示
print()
print("========== データ削減結果 ==========")

print("【地面】")
print(f"処理前：{before_ground:,} 点")
print(f"処理後：{after_ground:,} 点")
print(f"削減率：{ground_rate:.2f} %")
print()

print("【建物】")
print(f"処理前：{before_building:,} 点")
print(f"処理後：{after_building:,} 点")
print(f"削減率：{building_rate:.2f} %")
print()

print("【全体】")
print(f"処理前：{before_total:,} 点")
print(f"処理後：{after_total:,} 点")
print(f"削減率：{total_rate:.2f} %")

print("====================================")
print("処理終了")