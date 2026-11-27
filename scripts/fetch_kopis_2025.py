"""KOPIS에서 2025년 올림픽공원 공연의 회차(날짜·시작·종료)를 받아 저장

출차·입차 분석에서 '공연 종료 기준 몇 분 후' 를 계산하려면 실제 종료 시각이 필요하다.
결과: data/kopis_2025_sessions.csv (date, start, end, runtime, hall, seats, name, id)

KOPIS 목록 조회는 한 번에 최대 31일 → 월별로 나눠 조회한다.
fetch_kopis.py 의 파싱 함수를 그대로 쓴다.
"""
import csv
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch_kopis import FACILITY, call, fallback_runtime, parse_dtguidance, parse_runtime, row_of  # noqa: E402

OUT = Path("data/kopis_2025_sessions.csv")
BIG_SEATS = 2000

# 공연장 좌석 수
seats = {}
fac = call(f"prfplc/{FACILITY}")
for hall in fac.iter("mt13"):
    h = row_of(hall)
    seats[h["prfplcnm"]] = int(h["seatscale"].replace(",", "") or 0)

# 월별 목록
listing = {}
for month in range(1, 13):
    st = date(2025, month, 1)
    ed = (date(2025, month + 1, 1) if month < 12 else date(2026, 1, 1)) - timedelta(days=1)
    page = 1
    while True:
        root = call("pblprfr", stdate=st.strftime("%Y%m%d"), eddate=ed.strftime("%Y%m%d"),
                    cpage=page, rows=100, prfplccd=FACILITY)
        rows = [row_of(db) for db in root.iter("db")] if root is not None else []
        for r in rows:
            listing[r["mt20id"]] = r
        if len(rows) < 100:
            break
        page += 1
    print(f"2025-{month:02d}: 누적 {len(listing)}건")

sessions = []
for i, sid in enumerate(listing):
    d = call(f"pblprfr/{sid}")
    if d is None or d.find("db") is None:
        continue
    info = row_of(d.find("db"))
    import re
    m = re.match(r"올림픽공원\s*\((.*)\)\s*$", info.get("fcltynm", ""))
    hall = m.group(1) if m else info.get("fcltynm", "")
    seat = seats.get(hall, 0)
    if seat < BIG_SEATS:  # 주차에 영향이 큰 공연장만
        continue
    runtime = parse_runtime(info.get("prfruntime")) or fallback_runtime(hall)
    schedule = parse_dtguidance(info.get("dtguidance"))
    d0 = max(datetime.strptime(info["prfpdfrom"], "%Y.%m.%d").date(), date(2025, 1, 1))
    d1 = min(datetime.strptime(info["prfpdto"], "%Y.%m.%d").date(), date(2025, 12, 31))
    day = d0
    while day <= d1:
        for start in schedule.get(day.weekday(), []):
            stt = datetime.combine(day, datetime.strptime(start, "%H:%M").time())
            sessions.append({
                "date": day.isoformat(), "start": start,
                "end": (stt + timedelta(minutes=runtime)).strftime("%H:%M"),
                "runtime": runtime, "hall": hall, "seats": seat, "name": info["prfnm"], "id": sid,
            })
        day += timedelta(days=1)
    if i % 20 == 0:
        print(f"  상세 {i + 1}/{len(listing)}")

sessions.sort(key=lambda s: (s["date"], s["start"]))
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(sessions[0].keys()))
    w.writeheader()
    w.writerows(sessions)
print(f"큰 공연장 회차 {len(sessions)}개 → {OUT}")
