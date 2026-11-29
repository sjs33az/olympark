"""공연 종료 시각 기준으로 출차가 언제 몰리고 언제 풀리는지 분석 (+ 시작 기준 입차)

1) data/kopis_2025_sessions.csv : 2025년 큰 공연장(2,000석+) 회차의 시작·종료 시각
2) data/raw/entry_exit/*.csv     : 차량별 입차·출차 시각(분 단위)
→ 공연날마다 '기준 공연'(좌석이 가장 많은 공연장, 같으면 늦게 끝나는 회차)의 종료 시각을 0분으로 놓고
  출차를 10분 단위로 센 뒤 여러 공연날을 평균한다. 입차는 시작 시각 기준으로 같은 방식.

입출차 기록은 전체 차량의 일부만 담고 있으므로 절대 대수가 아니라 '비율·모양'으로 해석한다.
결과: web/public/data/exit_pattern.json
"""
import csv
import glob
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8")

SESSIONS = Path("data/kopis_2025_sessions.csv")
OUT = Path("web/public/data/exit_pattern.json")
BIN = 10  # 분
EXIT_WIN = (-120, 180)  # 종료 기준 -2시간 ~ +3시간
ENTRY_WIN = (-480, 60)  # 시작 기준 -8시간 ~ +1시간
FMT = "%Y-%m-%d %H:%M"
MIN_RECORDS_PER_DAY = 2000  # 이보다 기록이 적은 날은 데이터 누락으로 보고 제외
# 8·9·11·12월은 모두 정확히 65,534건 → 엑셀 행 제한으로 잘린 자료라 제외 (다른 달은 19만~30만 건)
TRUNCATED_MONTHS = {"2025-08", "2025-09", "2025-11", "2025-12"}

# ── 1. 날짜별 기준 공연 ──
by_date = defaultdict(list)
for r in csv.DictReader(open(SESSIONS, encoding="utf-8-sig")):
    by_date[r["date"]].append(r)
anchor = {}
for d, rows in by_date.items():
    main = max(rows, key=lambda r: (int(r["seats"]), r["end"]))
    first_start = min(r["start"] for r in rows)
    anchor[d] = {
        "end": datetime.strptime(f"{d} {main['end']}", FMT),
        "start": datetime.strptime(f"{d} {first_start}", FMT),
        "hall": main["hall"], "seats": int(main["seats"]), "name": main["name"],
        "n_sessions": len(rows),
    }

# ── 2. 입출차 기록을 기준 시각 상대값으로 ──
exit_bins = defaultdict(Counter)  # date → {bin: count}
entry_bins = defaultdict(Counter)
records_per_day = Counter()
for path in sorted(glob.glob("data/raw/entry_exit/page_*.csv")):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        t_in, t_out = r["입차시간"], r["출차시간"]
        if t_in:
            records_per_day[t_in[:10]] += 1
        if t_out and t_out[:10] in anchor:
            dt = datetime.strptime(t_out[:16], FMT)
            m = (dt - anchor[t_out[:10]]["end"]).total_seconds() / 60
            if EXIT_WIN[0] <= m < EXIT_WIN[1]:
                exit_bins[t_out[:10]][int(m // BIN) * BIN] += 1
        if t_in and t_in[:10] in anchor:
            dt = datetime.strptime(t_in[:16], FMT)
            m = (dt - anchor[t_in[:10]]["start"]).total_seconds() / 60
            if ENTRY_WIN[0] <= m < ENTRY_WIN[1]:
                entry_bins[t_in[:10]][int(m // BIN) * BIN] += 1

days = sorted(d for d in anchor if records_per_day[d] >= MIN_RECORDS_PER_DAY and d[:7] not in TRUNCATED_MONTHS)
print(f"2025 큰 공연날 {len(anchor)}일 중 입출차 기록이 충분한 날 {len(days)}일 분석")


# ── 3. 평균 곡선 (각 날을 그날 '종료 전 1~2시간 평균'으로 나눠 규모 차이를 없앤 뒤 평균) ──
def curve(bins_by_day, win, base_range):
    out = []
    for b in range(win[0], win[1], BIN):
        vals = []
        for d in days:
            base = st.mean(bins_by_day[d][x] for x in range(base_range[0], base_range[1], BIN)) or 1
            vals.append(bins_by_day[d][b] / base)
        out.append({"min": b, "ratio": round(st.mean(vals), 2), "median": round(st.median(vals), 2)})
    return out


exit_curve = curve(exit_bins, EXIT_WIN, (-120, -60))
entry_curve = curve(entry_bins, ENTRY_WIN, (-480, -420))


# ── 3-1. 공연장별 출차 패턴 (공연장마다 끝나고 빠져나가는 시간이 다름) ──
def hall_group(hall):
    if "KSPO" in hall or "체조" in hall:
        return "KSPO DOME"
    if "핸드볼" in hall or "티켓링크" in hall:
        return "티켓링크 라이브 아레나"
    if "올림픽홀" in hall:
        return "올림픽홀"
    return None  # 야외 페스티벌 등은 종료 시각이 불분명해 제외


def day_peak_offset(d):
    c = exit_bins[d]
    return max(range(-60, EXIT_WIN[1], BIN), key=lambda b: c[b])


halls = {}
for group in ["KSPO DOME", "티켓링크 라이브 아레나", "올림픽홀"]:
    gdays = [d for d in days if hall_group(anchor[d]["hall"]) == group]
    if not gdays:
        continue
    offs = sorted(day_peak_offset(d) for d in gdays)
    # 날짜별 곡선을 평균해서 '붐비는 구간'(최고의 75% 이상)과 '풀리는 시점'(최고 이후 절반 아래)
    rows = []
    for b in range(0, EXIT_WIN[1], BIN):
        vals = []
        for d in gdays:
            base = st.mean(exit_bins[d][x] for x in range(-120, -60, BIN)) or 1
            vals.append(exit_bins[d][b] / base)
        rows.append((b, st.mean(vals)))
    pk_b, pk_v = max(rows, key=lambda x: x[1])
    busy = [b for b, v in rows if v >= pk_v * 0.75]
    clear = next((b for b, v in rows if b > pk_b and v < pk_v / 2), None)
    halls[group] = {
        "days": len(gdays),
        "peakMin": pk_b, "peakRatio": round(pk_v, 2),
        "busyFromMin": min(busy), "busyToMin": max(busy) + BIN,
        "clearMin": clear,
        "dayPeakMedian": offs[len(offs) // 2], "dayPeakQ1": offs[len(offs) // 4], "dayPeakQ3": offs[3 * len(offs) // 4],
    }

# ── 4. 해석용 숫자 ──
after = [c for c in exit_curve if c["min"] >= 0]
peak = max(after, key=lambda c: c["ratio"])
# 피크 이후 처음으로 피크의 절반 아래로 떨어지는 시점
half = next((c for c in after if c["min"] > peak["min"] and c["ratio"] < peak["ratio"] / 2), None)
# 종료 후 3시간 출차 중 첫 30분 / 60분 비중
tot = sum(sum(exit_bins[d][b] for b in range(0, 180, BIN)) for d in days)
first30 = sum(sum(exit_bins[d][b] for b in range(0, 30, BIN)) for d in days)
first60 = sum(sum(exit_bins[d][b] for b in range(0, 60, BIN)) for d in days)
entry_peak = max(entry_curve, key=lambda c: c["ratio"])
# 입차가 평소의 2배를 처음 넘는 시점 (시작 기준)
entry_rise = next((c for c in entry_curve if c["ratio"] >= 2), None)

result = {
    "source": "한국체육산업개발(주) 올림픽공원 2025 입출차정보 + KOPIS 2025 공연 시각",
    "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "daysUsed": len(days),
    "binMinutes": BIN,
    "exitByHall": halls,
    "exitCurve": exit_curve,
    "entryCurve": entry_curve,
    "summary": {
        "exitPeakMin": peak["min"], "exitPeakRatio": peak["ratio"],
        "exitHalfMin": half["min"] if half else None,
        "exitShareFirst30": round(first30 / tot, 3) if tot else None,
        "exitShareFirst60": round(first60 / tot, 3) if tot else None,
        "entryPeakMin": entry_peak["min"], "entryPeakRatio": entry_peak["ratio"],
        "entryRiseMin": entry_rise["min"] if entry_rise else None,
    },
}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

s = result["summary"]
print(f"출차: 종료 후 {s['exitPeakMin']}~{s['exitPeakMin'] + BIN}분이 최고(평소의 {s['exitPeakRatio']}배), "
      f"종료 후 {s['exitHalfMin']}분부터 최고의 절반 아래")
print(f"출차: 종료 후 3시간 출차 중 첫 30분 {s['exitShareFirst30']:.0%}, 첫 60분 {s['exitShareFirst60']:.0%}")
print(f"입차: 시작 {-s['entryRiseMin'] if s['entryRiseMin'] is not None else '?'}분 전부터 평소 2배 이상, "
      f"최고는 시작 {-s['entryPeakMin']}분 전(평소의 {s['entryPeakRatio']}배)")
print("출차 곡선(종료 기준 분: 평소 대비 배수):")
print("  " + "  ".join(f"{c['min']:+d}:{c['ratio']}" for c in exit_curve if -60 <= c["min"] <= 120))
print("입차 곡선(시작 기준 분: 평소 대비 배수):")
print("  " + "  ".join(f"{c['min']:+d}:{c['ratio']}" for c in entry_curve if c["min"] % 30 == 0))
print("공연장별 출차 (표기 종료 기준 분):")
for g, h in halls.items():
    print(f"  {g}: {h['days']}일, 최고 +{h['peakMin']}분(평소의 {h['peakRatio']}배), "
          f"붐빔 +{h['busyFromMin']}~+{h['busyToMin']}분, +{h['clearMin']}분부터 절반 아래 "
          f"| 날짜별 최고 중앙값 +{h['dayPeakMedian']} (사분위 +{h['dayPeakQ1']}~+{h['dayPeakQ3']})")
print(f"→ {OUT}")
