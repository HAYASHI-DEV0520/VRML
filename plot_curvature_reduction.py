
import numpy as np
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Meiryo"

# 画像出力の設定
IMAGE_OUTPUT = True

# 高さデータ（あらかじめ0.9下げた値）
height = np.array([
    0.1, 0.2, 0.0, 0.1, 0.1,
    2.1, 2.1, 2.3, 2.8, 3.6,
    4.4, 4.9, 5.1, 4.9, 4.4,
    3.6, 2.8, 2.3, 2.1,
    2.1, 2.1, 2.1, 2.1, 2.1, 2.1, 2.1, 2.1,
    2.1, 2.3, 2.8, 3.6, 4.4,
    4.9, 5.1, 4.9, 4.4, 3.6,
    2.8, 2.3, 2.1,
    0.1, 0.1, 0.0, 0.2, 0.1
])

x = np.arange(len(height))

# 閾値
GROUND_THRESHOLD = 0.7
CURVATURE_THRESHOLD = 0.2


# 地面と建物を分類
building_mask = height >= GROUND_THRESHOLD
ground_mask = ~building_mask


# 地面を線形補間して建物の下もつなぐ
ground = np.interp(
    x,
    x[ground_mask],
    height[ground_mask]
)


# 地面の処理：スムージングしてから曲率を計算
def reduce_ground(values):
    n = len(values)

    # 3点平均によるスムージング
    smooth = values.copy()

    if n > 2:
        smooth[1:-1] = (
            values[:-2] + values[1:-1] + values[2:]
        ) / 3

    # 曲率の計算
    curvature = np.zeros(n)

    if n > 2:
        curvature[1:-1] = (
            smooth[:-2] - 2 * smooth[1:-1] + smooth[2:]
        )

    # 曲率の絶対値が閾値以上の点を残す
    keep = np.abs(curvature) >= CURVATURE_THRESHOLD

    # 両端を必ず残す
    if n > 0:
        keep[0] = True
        keep[-1] = True

    return smooth, curvature, keep


# 建物の処理：スムージングせずに曲率を計算
def reduce_building(values):
    n = len(values)

    # 元の高さをそのまま使用
    curvature = np.zeros(n)

    if n > 2:
        curvature[1:-1] = (
            values[:-2] - 2 * values[1:-1] + values[2:]
        )

    # 曲率の絶対値が閾値以上の点を残す
    keep = np.abs(curvature) >= CURVATURE_THRESHOLD

    # 両端を必ず残す
    if n > 0:
        keep[0] = True
        keep[-1] = True

    return values.copy(), curvature, keep


# 地面の点を削減
ground_smooth, ground_curvature, ground_keep = reduce_ground(ground)


# 建物の点を取り出す
building_x = x[building_mask]
building = height[building_mask]

# 建物の点を削減
building_values, building_curvature, building_keep = reduce_building(building)


# 削減数と削減率を計算
ground_total = len(ground)
ground_removed = ground_total - np.sum(ground_keep)

building_total = len(building)
building_removed = building_total - np.sum(building_keep)

total = ground_total + building_total
total_removed = ground_removed + building_removed


# 削減結果を表示
print("【削減結果】")

print(
    f"地面：{ground_removed}/{ground_total}点削減 "
    f"（{ground_removed / ground_total * 100:.1f}%）"
)

print(
    f"建物：{building_removed}/{building_total}点削減 "
    f"（{building_removed / building_total * 100:.1f}%）"
)

print(
    f"全体：{total_removed}/{total}点削減 "
    f"（{total_removed / total * 100:.1f}%）"
)


# グラフを作成
plt.figure(figsize=(16, 8))

# 元の高さ
plt.scatter(
    x, height,
    color="lightgray",
    marker=".",
    alpha=0.65,
    label="Original height",
    zorder=1
)

# 地面の補間結果
plt.plot(
    x, ground,
    color="green",
    alpha=0.18,
    linewidth=1,
    label="Interpolated ground",
    zorder=2
)

# 削減後の地面（残した点を線で接続）
plt.plot(
    x[ground_keep],
    ground_smooth[ground_keep],
    color="green",
    marker="o",
    markersize=5,
    linewidth=1.8,
    label="Reduced ground",
    zorder=4
)

# 削減後の建物（残した点を線で接続）
plt.plot(
    building_x[building_keep],
    building_values[building_keep],
    color="darkorange",
    marker="o",
    markersize=5,
    linewidth=1.8,
    label="Reduced building",
    zorder=5
)

# 削除された建物の点
plt.scatter(
    building_x[~building_keep],
    building_values[~building_keep],
    color="gray",
    marker="x",
    s=38,
    label="Removed building points",
    zorder=3
)


# 地面の点に曲率を表示
for i in range(len(x)):
    if ground_keep[i]:

        # 両端は「端は残す」と表示
        if i == 0 or i == len(x) - 1:
            label = "端は残す"
        else:
            label = f"{ground_curvature[i]:.2f}"

        plt.annotate(
            label,
            (x[i], ground_smooth[i]),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=7,
            color="green"
        )


# 建物の点に曲率を表示
for i in range(len(building_x)):

    # 両端は「端は残す」と表示
    if i == 0 or i == len(building_x) - 1:
        label = "端は残す"
    else:
        label = f"{building_curvature[i]:.2f}"

    plt.annotate(
        label,
        (building_x[i], building_values[i]),
        textcoords="offset points",
        xytext=(0, 8),
        ha="center",
        fontsize=7,
        color="darkorange"
    )


# 建物の左右の端を地面までつなぐ
if len(building_x) > 0:
    plt.plot(
        [building_x[0], building_x[0]],
        [ground[building_x[0]], height[building_x[0]]],
        color="black",
        linewidth=1
    )

    plt.plot(
        [building_x[-1], building_x[-1]],
        [ground[building_x[-1]], height[building_x[-1]]],
        color="black",
        linewidth=1
    )


# 削減率をグラフに表示
result_text = (
    f"Ground: {ground_removed}/{ground_total} "
    f"({ground_removed / ground_total * 100:.1f}%)\n"
    f"Building: {building_removed}/{building_total} "
    f"({building_removed / building_total * 100:.1f}%)\n"
    f"Total: {total_removed}/{total} "
    f"({total_removed / total * 100:.1f}%)\n"
    f"Classification threshold: 0.7\n"
    f"Curvature threshold: 0.2"
)

plt.text(
    0.02, 0.97,
    result_text,
    transform=plt.gca().transAxes,
    verticalalignment="top",
    bbox=dict(facecolor="white", alpha=0.85)
)

plt.xlabel("Point number")
plt.ylabel("Height (0.9 already subtracted)")
plt.title("Point Reduction: Ground Smoothed, Building Not Smoothed")
plt.grid()
plt.legend()
plt.tight_layout()


# 画像を保存
if IMAGE_OUTPUT:
    plt.savefig(
        "point_reduction_result.png",
        dpi=200,
        bbox_inches="tight"
    )
    print("画像を保存しました：point_reduction_result.png")


plt.show()
