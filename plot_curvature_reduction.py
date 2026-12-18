
import numpy as np
import matplotlib.pyplot as plt

# 日本語フォントの設定
plt.rcParams["font.family"] = "Meiryo"

# 文字サイズの設定
FONT_SIZE = 14
TITLE_SIZE = 20
LABEL_SIZE = 17
LEGEND_SIZE = 14
ANNOTATION_SIZE = 9
RESULT_SIZE = 14
TICK_SIZE = 13

# 画像出力の設定
IMAGE_OUTPUT = True

height = np.array([
    0.1, 0.2, 0.0, 0.1, 0.1,
    2.1, 2.1, 2.3, 2.8, 3.68,
    4.4, 4.9, 5.1, 4.9, 4.4,
    3.6, 2.8, 2.3, 2.11,
    2.1, 2.11, 2.08, 2.1, 2.16, 2.17, 2.1, 2.08,
    2.1, 2.3, 2.8, 3.61, 4.4,
    4.9, 5.1, 4.9, 4.4, 3.51,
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

# 建物の下も線形補間で地面をつなぐ
ground = np.interp(x, x[ground_mask], height[ground_mask])


# 地面の削減（平滑化あり）
def reduce_ground(values):
    n = len(values)

    # 3点平均で平滑化
    smooth = values.copy()

    if n > 2:
        smooth[1:-1] = (
            values[:-2] + values[1:-1] + values[2:]
        ) / 3

    # 曲率を計算
    curvature = np.zeros(n)

    if n > 2:
        curvature[1:-1] = (
            smooth[:-2] - 2 * smooth[1:-1] + smooth[2:]
        )

    # 曲率が閾値以上の点を残す
    keep = np.abs(curvature) >= CURVATURE_THRESHOLD

    # 両端は必ず残す
    if n > 0:
        keep[0] = True
        keep[-1] = True

    return smooth, curvature, keep


# 建物の削減（平滑化なし）
def reduce_building(values):
    n = len(values)

    # 元の高さから曲率を計算
    curvature = np.zeros(n)

    if n > 2:
        curvature[1:-1] = (
            values[:-2] - 2 * values[1:-1] + values[2:]
        )

    # 曲率が閾値以上の点を残す
    keep = np.abs(curvature) >= CURVATURE_THRESHOLD

    # 両端は必ず残す
    if n > 0:
        keep[0] = True
        keep[-1] = True

    return values.copy(), curvature, keep


# 地面の点を削減
ground_smooth, ground_curvature, ground_keep = reduce_ground(ground)

# 建物の点を取り出して削減
building_x = x[building_mask]
building = height[building_mask]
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
    label="元の点",
    zorder=1
)

# 補間した地面
plt.plot(
    x, ground,
    color="green",
    alpha=0.18,
    linewidth=1.5,
    label="補間した地面",
    zorder=2
)

# 削減後の地面
plt.plot(
    x[ground_keep],
    ground_smooth[ground_keep],
    color="green",
    marker="o",
    markersize=6,
    linewidth=2,
    label="削減後の地面",
    zorder=4
)

# 削減後の建物
plt.plot(
    building_x[building_keep],
    building_values[building_keep],
    color="darkorange",
    marker="o",
    markersize=6,
    linewidth=2,
    label="削減後の建物",
    zorder=5
)

# 削除した建物の点
plt.scatter(
    building_x[~building_keep],
    building_values[~building_keep],
    color="gray",
    marker="x",
    s=45,
    label="削除した建物の点",
    zorder=3
)


# 地面の曲率を表示
for i in range(len(x)):
    if ground_keep[i]:
        if i == 0 or i == len(x) - 1:
            label = "端点保護"
        else:
            label = f"{ground_curvature[i]:.2f}"

        plt.annotate(
            label,
            (x[i], ground_smooth[i]),
            textcoords="offset points",
            xytext=(0, 10),
            ha="center",
            fontsize=ANNOTATION_SIZE,
            color="darkgreen"
        )


# 建物の曲率を表示
for i in range(len(building_x)):
    if i == 0 or i == len(building_x) - 1:
        label = "端点保護"
    else:
        label = f"{building_curvature[i]:.2f}"

    plt.annotate(
        label,
        (building_x[i], building_values[i]),
        textcoords="offset points",
        xytext=(0, 10),
        ha="center",
        fontsize=ANNOTATION_SIZE,
        color="red"
    )


# 建物の左右の端を地面までつなぐ
if len(building_x) > 0:
    plt.plot(
        [building_x[0], building_x[0]],
        [ground[building_x[0]], height[building_x[0]]],
        color="black",
        linewidth=1.5
    )

    plt.plot(
        [building_x[-1], building_x[-1]],
        [ground[building_x[-1]], height[building_x[-1]]],
        color="black",
        linewidth=1.5
    )


# 削減結果をグラフに表示
result_text = (
    f"地面：{ground_removed}/{ground_total}点 "
    f"（{ground_removed / ground_total * 100:.1f}%）\n"
    f"建物：{building_removed}/{building_total}点 "
    f"（{building_removed / building_total * 100:.1f}%）\n"
    f"全体：{total_removed}/{total}点 "
    f"（{total_removed / total * 100:.1f}%）\n"
    f"地面・建物の判定閾値：{GROUND_THRESHOLD}\n"
    f"曲率の閾値：{CURVATURE_THRESHOLD}"
)

plt.text(
    0.02, 0.97,
    result_text,
    transform=plt.gca().transAxes,
    verticalalignment="top",
    fontsize=RESULT_SIZE,
    bbox=dict(facecolor="white", alpha=0.85)
)

# グラフの設定
plt.xlabel("点の番号", fontsize=LABEL_SIZE)
plt.ylabel("高さ", fontsize=LABEL_SIZE)
plt.title("地面と建物の点群削減結果", fontsize=TITLE_SIZE)
plt.xticks(fontsize=TICK_SIZE)
plt.yticks(fontsize=TICK_SIZE)
plt.grid()
plt.legend(fontsize=LEGEND_SIZE)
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
