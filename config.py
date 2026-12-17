# ==============================
# パラメータ管理
# ==============================

# 曲率の閾値
GROUND_SIKII =  3 #3
BUILDING_SIKII = 1 #1

# 地面と建物のcreaseAngle（単位：ラジアン）
GROUND_CREASE_ANGLE = 2
BUILDING_CREASE_ANGLE = 1.5

# 地面判定
GROUND_RATE = 0.3
GROUND_BORDER = 0.7

# 地面の平滑化
SMOOTH_ROUNDS = 0 #1
SMOOTH_BORDER = 0.7

# 点数が少ない建物を除外する閾値
MIN_BUILDING_POINTS = 100

# グリッド作成時の許容誤差
EPS_X = 0.3
EPS_Y = 0.3

# 出力ファイル
OUTPUT_FILE = f"sikii_{GROUND_SIKII}_{BUILDING_SIKII}.wrl"

# 入力ファイルリスト
INPUT_FILES = [
    "53394610_dsm_1m.dat",
    "53394611_dsm_1m.dat",
    "53394620_dsm_1m.dat",
    "53394621_dsm_1m.dat",
    "53394630_dsm_1m.dat",
    "53394631_dsm_1m.dat",
    "53394640_dsm_1m.dat",
    "53394641_dsm_1m.dat",
]
