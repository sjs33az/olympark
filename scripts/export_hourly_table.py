"""그래프용 시간대별 검증 표 만들기 (Colab 업로드용 작은 CSV)

입출차 원본(data/raw/entry_exit, 약 137MB)은 Colab에 올리기 무거우므로,
verify_parking_meaning.py와 같은 방식으로 매시 입차·출차·재차 수를 계산해
연계 데이터(data/kcisa_2025.csv)의 컬럼과 한 줄씩 붙인 표를 만든다.

출력: data/hourly_verify_2025.csv
사용: python scripts/export_hourly_table.py
"""
import bisect
import csv
import glob
import sys
from collections import Counter
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding="utf-8")
FMT = "%Y-%m-%d %H:%M:%S"
OUT = "data/hourly_verify_2025.csv"

entries, exits, delta = Counter(), Counter(), Counter()
first_in = last_in = None
for path in sorted(glob.glob("data/raw/entry_exit/page_*.csv")):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        t_in, t_out = r["입차시간"], r["출차시간"]
        if not t_in:
            continue
        entries[t_in[:13]] += 1
        first_in = min(first_in or t_in, t_in)
        last_in = max(last_in or t_in, t_in)
        # 재차: 입차한 다음 정각부터 출차한 다음 정각 전까지 '안에 있음'
        delta[datetime.strptime(t_in[:13], "%Y-%m-%d %H") + timedelta(hours=1)] += 1
        if t_out:
            exits[t_out[:13]] += 1
            delta[datetime.strptime(t_out[:13], "%Y-%m-%d %H") + timedelta(hours=1)] -= 1

occ, running = {}, 0
for t in sorted(delta):
    running += delta[t]
    occ[t] = running
keys = sorted(occ)


def occ_at(dt):
    i = bisect.bisect_right(keys, dt) - 1
    return occ[keys[i]] if i >= 0 else 0


cols = ["datetime", "주차대수", "입차수", "출차수", "재차수", "방문객", "공연관람객수",
        "공연여부", "기온", "풍향", "강수량", "습도", "휴일여부", "공연명"]
n = 0
with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for r in csv.DictReader(open("data/kcisa_2025.csv", encoding="utf-8-sig")):
        dt_s = r["datetime"]
        k = dt_s[:13]
        w.writerow([
            dt_s, r["주차대수"], entries[k], exits[k], occ_at(datetime.strptime(dt_s, FMT)),
            r["방문객"], r["공연관람객수"] or 0, 1 if r["공연명"] else 0,
            r["기온"], r["풍향"], r["강수량"] or 0, r["습도"], 1 if r["휴일"] else 0, r["공연명"],
        ])
        n += 1
print(f"{OUT}: {n}행 저장 (입출차 기록 입차 범위 {first_in} ~ {last_in})")
