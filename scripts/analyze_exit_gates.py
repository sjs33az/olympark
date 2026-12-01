"""공연이 끝난 뒤 어느 출구로 많이 나가는지 + 공연 전 어느 입구로 많이 들어오는지 분석 → 출차·도착 안내용

- 2025년 큰 공연날(KOPIS 회차)마다 기준 공연의 종료 시각부터 120분 동안 출차를 출구별로 센다
- 공연장 묶음: KSPO DOME / 티켓링크 라이브 아레나 / 올림픽홀
- 비교용: 공연 없는 날 저녁(17~22시) 출구 비율
- 8·9·11·12월은 65,534건에서 잘린 자료라 제외

북2·동2·남2문은 서로 연결된 중앙 주차장(P1~P7, P11)의 출입문이라
들어온 문과 나간 문이 다른 차가 많다(약 36%). 그래서 '어느 출구로 나가는지'를 따로 본다.
결과: web/public/data/exit_gates.json
"""
import csv
import glob
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8")

FMT = "%Y-%m-%d %H:%M"
TRUNCATED = {"2025-08", "2025-09", "2025-11", "2025-12"}
WINDOW = (0, 120)  # 종료 후 0~120분
ENTRY_WINDOW = (-180, 0)  # 첫 공연 시작 전 3시간
OUT = Path("web/public/data/exit_gates.json")


def hall_group(hall):
    if "KSPO" in hall or "체조" in hall:
        return "KSPO DOME"
    if "핸드볼" in hall or "티켓링크" in hall:
        return "티켓링크 라이브 아레나"
    if "올림픽홀" in hall:
        return "올림픽홀"
    return None


def gate_of(name):
    """'동2문출구#1' → '동2문'. 사전정산기 등은 '기타'"""
    return name.split("문")[0] + "문" if "문" in name else "기타"


# 날짜별 기준 공연(좌석 최대, 같으면 늦게 끝나는 회차)
by_date = defaultdict(list)
for r in csv.DictReader(open("data/kopis_2025_sessions.csv", encoding="utf-8-sig")):
    by_date[r["date"]].append(r)
anchor = {}
for d, rows in by_date.items():
    if d[:7] in TRUNCATED:
        continue
    main = max(rows, key=lambda r: (int(r["seats"]), r["end"]))
    g = hall_group(main["hall"])
    if g:
        anchor[d] = (datetime.strptime(f"{d} {main['end']}", FMT), g,
                     datetime.strptime(f"{d} {min(r['start'] for r in rows)}", FMT))  # 첫 공연 시작

after = defaultdict(Counter)  # 공연장 묶음 → 출구별 대수 (종료 후 0~120분)
before = defaultdict(Counter)  # 공연장 묶음 → 입구별 대수 (첫 공연 시작 전 3시간)
days = defaultdict(set)
normal = Counter()
for path in glob.glob("data/raw/entry_exit/page_*.csv"):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        ti = r["입차시간"]
        if ti and ti[:10] in anchor:
            _, group, start = anchor[ti[:10]]
            m = (datetime.strptime(ti[:16], FMT) - start).total_seconds() / 60
            if ENTRY_WINDOW[0] <= m < ENTRY_WINDOW[1]:
                before[group][gate_of(r["입구"])] += 1
        t = r["출차시간"]
        d = t[:10]
        if not t or d[:7] in TRUNCATED:
            continue
        gate = gate_of(r["출구"])
        if d in anchor:
            end, group, _ = anchor[d]
            m = (datetime.strptime(t[:16], FMT) - end).total_seconds() / 60
            if WINDOW[0] <= m <= WINDOW[1]:
                after[group][gate] += 1
                days[group].add(d)
        elif "17" <= t[11:13] <= "22":
            normal[gate] += 1


def shares(counter):
    total = sum(counter.values())
    return {g: round(c / total, 3) for g, c in counter.most_common()}, total


result = {
    "source": "한국체육산업개발(주) 올림픽공원 2025 입출차정보 + KOPIS 2025 공연 시각",
    "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "windowMin": list(WINDOW),
    "entryWindowMin": list(ENTRY_WINDOW),
    "afterShow": {},
    "beforeShow": {},
    "normalEvening": None,
}
for group, c in after.items():
    s, total = shares(c)
    result["afterShow"][group] = {"days": len(days[group]), "cars": total, "share": s}
for group, c in before.items():
    s, total = shares(c)
    result["beforeShow"][group] = {"cars": total, "share": s}
s, total = shares(normal)
result["normalEvening"] = {"cars": total, "share": s}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

for group, v in result["afterShow"].items():
    print(f"{group} ({v['days']}일, {v['cars']:,}대):", " ".join(f"{g} {p:.0%}" for g, p in v["share"].items()))
for group, v in result["beforeShow"].items():
    print(f"[공연 전 입구] {group} ({v['cars']:,}대):", " ".join(f"{g} {p:.0%}" for g, p in v["share"].items()))
print("공연 없는 날 저녁:", " ".join(f"{g} {p:.0%}" for g, p in result["normalEvening"]["share"].items()))
print(f"→ {OUT}")
