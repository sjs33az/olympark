"""2025년 북2·동2·남2문의 '날짜 유형별 시간대 주차대수 패턴'을 만들어 웹용 JSON으로 저장

실시간 API(parking_sum)가 북2·동2·남2문 합계라서, 평소값도 같은 세 문으로 맞춘다.
  - 주차대수: 입출차 기록에서 세 문으로 들어온 차의 재차 대수 (그 시간이 끝나는 정각 기준)
  - 공연·휴일 정보: 연계 데이터(kcisa_2025.csv). 이 파일의 주차대수는 공원 전체 문이라 쓰지 않는다
  - 같은 방식으로 전체 문을 계산하면 연계 데이터 주차대수와 일치한다(실행할 때 확인 출력)
  - 8·9·11·12월은 입출차 기록이 65,534건에서 잘려 제외

날짜 유형 = 요일 구분(평일 / 주말·공휴일) × 공연 규모(없음 / 중소형 / 대형 / 초대형)
  - 공연 규모는 그날 공연관람객수(동시간대 합계)의 최댓값으로 나눈다
    중소형 < 8,000 ≤ 대형 < 16,000 ≤ 초대형
  - 예측할 때는 KOPIS 좌석 수 합계를 같은 기준에 넣는다 (KSPO DOME 1곳 = 대형, KSPO DOME + 다른 공연장 = 초대형)
혼잡 단계 = 2025년 전체 시간대 주차대수의 분위수(50/75/90%) 기준

결과: web/public/data/patterns.json
"""
import bisect
import csv
import glob
import json
import re
import statistics as st
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8")

SRC = Path("data/kcisa_2025.csv")
PERF = "data/raw/perf/page_*.xml"
OUT = Path("web/public/data/patterns.json")
SCALES = [("none", "공연 없음", 0), ("small", "중소형 공연", 1), ("large", "대형 공연", 8000), ("xlarge", "초대형 공연", 16000)]
DAYTYPES = {"weekday": "평일", "weekend": "주말·공휴일"}
GATES = {"북2", "동2", "남2"}  # 실시간 API와 같은 범위
TRUNCATED_MONTHS = {"2025-08", "2025-09", "2025-11", "2025-12"}
FMT = "%Y-%m-%d %H:%M:%S"
MIN_DAYS = 5  # 이보다 적으면 요일 구분 없이 합쳐서 사용


def scale_of(audience):
    key = "none"
    for k, _, threshold in SCALES:
        if audience >= threshold:
            key = k
    return key


def pct(values, q):
    s = sorted(values)
    return s[min(len(s) - 1, int(len(s) * q))]


# ── 0. 입출차 기록 → 정각 재차 대수 (전체 문 / 세 문) ──
def next_hour(text):
    t = datetime.strptime(text, FMT)
    floor = t.replace(minute=0, second=0)
    return floor if t == floor else floor + timedelta(hours=1)


def running_total(delta):
    keys, total, values = sorted(delta), 0, []
    for k in keys:
        total += delta[k]
        values.append(total)

    def at(t):
        i = bisect.bisect_right(keys, t) - 1
        return values[i] if i >= 0 else 0

    return at


delta_all, delta_gates = Counter(), Counter()
for path in glob.glob("data/raw/entry_exit/page_*.csv"):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        t_in, t_out = next_hour(r["입차시간"]), next_hour(r["출차시간"])
        delta_all[t_in] += 1
        delta_all[t_out] -= 1
        if r["입구"].split("문")[0] in GATES:
            delta_gates[t_in] += 1
            delta_gates[t_out] -= 1
occ_all, occ_gates = running_total(delta_all), running_total(delta_gates)
check = []  # (재구성한 전체 문, 연계 데이터 주차대수)

# ── 1. 하루 단위로 묶기 ──
days = defaultdict(lambda: {"hours": {}, "aud": 0, "holiday": False, "shows": set()})
for r in csv.DictReader(open(SRC, encoding="utf-8-sig")):
    if not r["주차대수"] or r["datetime"][:7] in TRUNCATED_MONTHS:
        continue
    d, h = r["datetime"][:10], int(r["datetime"][11:13])
    day = days[d]
    t = datetime.strptime(r["datetime"], FMT) + timedelta(hours=1)  # 그 시간이 끝나는 정각
    day["hours"][h] = occ_gates(t)
    check.append((occ_all(t), int(r["주차대수"])))
    day["aud"] = max(day["aud"], int(r["공연관람객수"] or 0))
    day["holiday"] |= bool(r["휴일"])
    if r["공연명"]:
        day["shows"].update(s.strip() for s in r["공연명"].split(", "))

complete = {d: v for d, v in days.items() if len(v["hours"]) >= 22}  # 결측이 많은 날 제외
print(f"확인: 전체 문 재구성 vs 연계 데이터 상관 {st.correlation(*zip(*check)):.4f}, 오차 중앙값 {st.median(abs(a - b) for a, b in check)}")
print(f"전체 {len(days)}일 중 22시간 이상 기록된 날 {len(complete)}일 사용")

# ── 2. 날짜 유형별 시간대 평균 ──
groups = defaultdict(list)
for d, v in complete.items():
    wd = datetime.strptime(d, "%Y-%m-%d").weekday()
    daytype = "weekend" if (wd >= 5 or v["holiday"]) else "weekday"
    v["daytype"], v["scale"] = daytype, scale_of(v["aud"])
    groups[(daytype, v["scale"])].append(v)


def profile(day_list):
    out = {"days": len(day_list), "mean": [], "p75": []}
    for h in range(24):
        vals = [v["hours"][h] for v in day_list if h in v["hours"]]
        out["mean"].append(round(st.mean(vals)) if vals else None)
        out["p75"].append(pct(vals, 0.75) if vals else None)
    return out


profiles = {}
for daytype in DAYTYPES:
    for scale, _, _ in SCALES:
        lst = groups[(daytype, scale)]
        merged = False
        if len(lst) < MIN_DAYS:  # 표본이 적으면 요일 구분 없이
            lst = groups[("weekday", scale)] + groups[("weekend", scale)]
            merged = True
        p = profile(lst)
        p["merged"] = merged
        profiles[f"{daytype}_{scale}"] = p

# ── 3. 혼잡 단계 기준 (전체 시간대 분포) ──
all_vals = [x for v in complete.values() for x in v["hours"].values()]
levels = {"p50": pct(all_vals, 0.5), "p75": pct(all_vals, 0.75), "p90": pct(all_vals, 0.9)}

# ── 4. 공연장별 평균 공연 길이 (한체산 공연정보 2010~2024) → 종료 시각 추정용 ──
runtimes = defaultdict(list)
for p in glob.glob(PERF):
    for it in ET.parse(p).getroot().iter("item"):
        e = it.findtext("extent") or ""
        h, m = re.search(r"(\d+)\s*시간", e), re.search(r"(\d+)\s*분", e)
        if not h and not m:
            continue
        mins = (int(h.group(1)) * 60 if h else 0) + (int(m.group(1)) if m else 0)
        if not 30 <= mins <= 300:
            continue
        sp = it.findtext("spatial") or ""
        hall = ("KSPO DOME" if ("체조" in sp or "KSPO" in sp) else "핸드볼경기장" if "핸드볼" in sp
                else "올림픽홀" if "올림픽홀" in sp else "우리금융아트홀" if ("우리금융" in sp or "역도" in sp) else "기타")
        runtimes[hall].append(mins)
runtime_by_hall = {k: int(round(st.mean(v) / 5) * 5) for k, v in runtimes.items()}

# ── 5. 기획서용 주요 숫자 ──
def peak(p):
    vals = [(x, h) for h, x in enumerate(p["mean"]) if x is not None]
    return max(vals) if vals else (None, None)


summary = {}
for key, p in profiles.items():
    val, hour = peak(p)
    summary[key] = {"days": p["days"], "peakMean": val, "peakHour": hour, "eveningMean_19_21": round(st.mean(p["mean"][19:22]))}
busiest = max(complete.items(), key=lambda kv: max(kv[1]["hours"].values()))

result = {
    "source": "한국체육산업개발(주) 올림픽공원 2025 입출차정보(북2·동2·남2문), 공연·휴일은 2025 연계 데이터",
    "gates": ["북2문", "동2문", "남2문"],
    "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "daysUsed": len(complete),
    "scales": [{"key": k, "label": l, "minAudience": t} for k, l, t in SCALES],
    "dayTypes": DAYTYPES,
    "levels": levels,
    "profiles": profiles,
    "runtimeByHall": runtime_by_hall,
    "summary": summary,
    "busiestDay": {"date": busiest[0], "max": max(busiest[1]["hours"].values()),
                   "audience": busiest[1]["aud"], "shows": sorted(busiest[1]["shows"])},
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"혼잡 기준(주차대수): 보통 {levels['p50']} / 혼잡 {levels['p75']} / 매우 혼잡 {levels['p90']}")
print("공연 길이(공연장별 평균, 분):", runtime_by_hall)
for key, s in summary.items():
    merged = " (요일 합침)" if profiles[key]["merged"] else ""
    print(f"  {key:16s} {s['days']:3d}일{merged:10s} 최고 {s['peakMean']}대 @{s['peakHour']}시, 19~21시 평균 {s['eveningMean_19_21']}대")
print("가장 붐빈 날:", result["busiestDay"])
print(f"→ {OUT}")
