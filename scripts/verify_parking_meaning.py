"""연계 데이터의 '주차대수'가 무엇인지 입출차 기록으로 검증

입출차 기록(차 한 대 = 한 줄)으로 매시 두 가지 숫자를 직접 만든다.
  - 입차 수: 그 1시간 동안 들어온 차
  - 재차 수: 그 시각(정각)에 주차장 안에 있던 차
그리고 연계 데이터(data/kcisa_2025.csv)의 주차대수와 상관계수·평균 차이를 비교한다.

사용: python scripts/verify_parking_meaning.py [시작월] [끝월]   (기본 2025-03 ~ 2025-07)
"""
import bisect
import csv
import glob
import sys
from collections import Counter
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding="utf-8")
START = sys.argv[1] if len(sys.argv) > 1 else "2025-03"
END = sys.argv[2] if len(sys.argv) > 2 else "2025-07"
FMT = "%Y-%m-%d %H:%M:%S"


def hour_of(ts):
    return ts[:13]  # '2025-03-01 14'


entries = Counter()  # 시각별 입차 수
exits = Counter()  # 시각별 출차 수
stays = []  # (입차, 출차) — 재차 계산용
bad = 0
for path in sorted(glob.glob("data/raw/entry_exit/page_*.csv")):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        t_in, t_out = r["입차시간"], r["출차시간"]
        if not t_in:
            bad += 1
            continue
        entries[hour_of(t_in)] += 1
        if t_out:
            exits[hour_of(t_out)] += 1
        stays.append((t_in, t_out))

# 재차 수: 정각 시각 T에 '입차 <= T < 출차'인 차의 수
# 입차 +1, 출차 -1 이벤트를 시간순으로 누적하는 방식
delta = Counter()
for t_in, t_out in stays:
    hin = datetime.strptime(t_in[:13], "%Y-%m-%d %H") + timedelta(hours=1)  # 그다음 정각부터 '안에 있음'
    delta[hin] += 1
    if t_out:
        hout = datetime.strptime(t_out[:13], "%Y-%m-%d %H") + timedelta(hours=1)
        delta[hout] -= 1
occupancy = {}
running = 0
for t in sorted(delta):
    running += delta[t]
    occupancy[t] = running
occ_sorted = sorted(occupancy)


def occ_at(dt):
    """정각 dt에 주차장 안에 있던 차 수 (dt 이전 마지막 변화 시점의 누적값)"""
    i = bisect.bisect_right(occ_sorted, dt) - 1
    return occupancy[occ_sorted[i]] if i >= 0 else 0


# 연계 데이터와 맞추기
pairs = []  # (주차대수, 입차, 출차, 재차)
for r in csv.DictReader(open("data/kcisa_2025.csv", encoding="utf-8-sig")):
    dt_s = r["datetime"]
    if not (START <= dt_s[:7] <= END) or not r["주차대수"]:
        continue
    dt = datetime.strptime(dt_s, FMT)
    key = dt_s[:13]
    pairs.append((int(r["주차대수"]), entries[key], exits[key], occ_at(dt)))


def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else float("nan")


park = [p[0] for p in pairs]
print(f"비교 기간 {START} ~ {END}, {len(pairs)}시간 (입차시간 없는 기록 {bad}건 제외)")
print(f"주차대수 평균 {sum(park) / len(park):.0f}")
for name, idx in [("입차 수", 1), ("출차 수", 2), ("재차 수(정각)", 3)]:
    vals = [p[idx] for p in pairs]
    print(f"  {name:12s} 평균 {sum(vals) / len(vals):7.0f}  상관계수 {corr(park, vals):.3f}")

print("\n예시 하루 (시각, 주차대수, 입차, 출차, 재차):")
sample_day = sys.argv[3] if len(sys.argv) > 3 else "2025-05-03"
for r in csv.DictReader(open("data/kcisa_2025.csv", encoding="utf-8-sig")):
    if r["datetime"].startswith(sample_day):
        dt = datetime.strptime(r["datetime"], FMT)
        k = r["datetime"][:13]
        print(f"  {r['datetime'][11:13]}시  {r['주차대수']:>5}  {entries[k]:>5}  {exits[k]:>5}  {occ_at(dt):>5}  {r['공연명'][:20]}")
