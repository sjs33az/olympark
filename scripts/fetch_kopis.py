"""KOPIS에서 올림픽공원 공연 일정을 받아 웹용 JSON으로 저장

결과: web/public/data/shows.json
  - shows: 공연별 정보 (이름, 공연장, 좌석 수, 기간, 공연 길이, 요일별 시각 원문)
  - sessions: 날짜별 회차 (date, start, end, 공연장, 좌석 수) — 웹 화면은 이것만 보면 됨

GitHub Actions에서 하루 1회 실행해 최신 일정으로 갱신한다.
"""
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv

if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()
KEY = os.getenv("KOPIS_SERVICE_KEY")
BASE = "https://www.kopis.or.kr/openApi/restful"
HEADERS = {"User-Agent": "schedule-client/1.0"}
FACILITY = "FC001247"  # 올림픽공원
DAYS_AHEAD = 30
OUT = Path("web/public/data/shows.json")

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def call(path, **params):
    for attempt in range(5):
        time.sleep(1.0 + attempt * 3)  # 너무 빨리 연달아 요청하면 'Request Blocked' → 점점 오래 쉬며 재시도
        try:
            res = requests.get(f"{BASE}/{path}", params={"service": KEY, **params}, headers=HEADERS, timeout=60)
            if res.status_code == 200 and res.text.lstrip().startswith("<"):
                return ET.fromstring(res.content)
            print(f"  {path} 시도 {attempt + 1}: {res.status_code} {res.text[:80]}")
        except requests.RequestException as e:
            print(f"  {path} 시도 {attempt + 1}: {e}")
    return None


def row_of(elem):
    return {ch.tag: (ch.text or "").strip() for ch in elem}


def parse_runtime(text):
    """'1시간 30분' / '120분' / '2시간' → 분. 모르면 None"""
    h = re.search(r"(\d+)\s*시간", text or "")
    m = re.search(r"(\d+)\s*분", text or "")
    if not h and not m:
        return None
    return (int(h.group(1)) * 60 if h else 0) + (int(m.group(1)) if m else 0)


def parse_dtguidance(text):
    """'화요일 ~ 금요일(19:30), 토요일(15:00,19:00)' → {1: ['19:30'], 2: [...], ..., 5: ['15:00','19:00']}
    (월=0 … 일=6). HOL(공휴일) 표기는 무시한다."""
    schedule = {}
    for days_part, times_part in re.findall(r"([^()]*?)\(([^)]*)\)", text or ""):
        times = re.findall(r"\d{1,2}:\d{2}", times_part)
        names = re.findall(r"([월화수목금토일])요일", days_part)
        if not times or not names:
            continue
        if "~" in days_part and len(names) == 2:
            a, b = WEEKDAYS.index(names[0]), WEEKDAYS.index(names[1])
            idxs = list(range(a, b + 1)) if a <= b else list(range(a, 7)) + list(range(0, b + 1))
        else:
            idxs = [WEEKDAYS.index(n) for n in names]
        for i in idxs:
            schedule.setdefault(i, [])
            schedule[i] += [t.zfill(5) for t in times if t.zfill(5) not in schedule[i]]
    return schedule


PATTERNS = Path("web/public/data/patterns.json")
DEFAULT_RUNTIME = 130


def fallback_runtime(hall):
    """KOPIS에 공연 길이가 없으면 한체산 공연정보(2010~2024)의 공연장별 평균 길이로 추정"""
    by_hall = {}
    if PATTERNS.exists():
        by_hall = json.loads(PATTERNS.read_text(encoding="utf-8")).get("runtimeByHall", {})
    for keyword, name in [("KSPO", "KSPO DOME"), ("체조", "KSPO DOME"), ("핸드볼", "핸드볼경기장"),
                          ("올림픽홀", "올림픽홀"), ("우리금융", "우리금융아트홀"), ("역도", "우리금융아트홀")]:
        if keyword in hall and name in by_hall:
            return by_hall[name]
    return by_hall.get("기타", DEFAULT_RUNTIME)


def main():
    if not KEY:
        sys.exit("KOPIS_SERVICE_KEY 없음")
    today = date.today()
    end = today + timedelta(days=DAYS_AHEAD)

    # 공연장별 좌석 수 (규모 판단용)
    seats = {}
    fac = call(f"prfplc/{FACILITY}")
    if fac is not None:
        for hall in fac.iter("mt13"):
            h = row_of(hall)
            seats[h["prfplcnm"]] = int(h["seatscale"].replace(",", "") or 0)

    # 공연 목록 (기간 안에 하루라도 걸치는 공연)
    listing = []
    page = 1
    while True:
        root = call("pblprfr", stdate=today.strftime("%Y%m%d"), eddate=end.strftime("%Y%m%d"),
                    cpage=page, rows=100, prfplccd=FACILITY)
        if root is None:
            sys.exit("KOPIS 목록 조회 실패 → 기존 shows.json 유지")
        rows = [row_of(db) for db in root.iter("db")]
        listing += rows
        if len(rows) < 100:
            break
        page += 1

    if not listing:
        sys.exit("공연 목록이 비어 있음 → 기존 shows.json 유지")

    shows, sessions = [], []
    for item in listing:
        d = call(f"pblprfr/{item['mt20id']}")
        if d is None or d.find("db") is None:
            sys.exit(f"KOPIS 상세 조회 실패({item['mt20id']}) → 기존 shows.json 유지")
        info = row_of(d.find("db"))
        # 공연장 이름: '올림픽공원 (KSPO DOME(체조경기장))' → 괄호 안
        m = re.match(r"올림픽공원\s*\((.*)\)\s*$", info.get("fcltynm", ""))
        hall = m.group(1) if m else info.get("fcltynm", "")
        runtime = parse_runtime(info.get("prfruntime"))
        runtime_estimated = runtime is None
        if runtime is None:
            runtime = fallback_runtime(hall)
        schedule = parse_dtguidance(info.get("dtguidance"))
        show = {
            "id": info["mt20id"],
            "name": info["prfnm"],
            "hall": hall,
            "seats": seats.get(hall),
            "from": info["prfpdfrom"].replace(".", "-"),
            "to": info["prfpdto"].replace(".", "-"),
            "runtimeMin": runtime,
            "runtimeEstimated": runtime_estimated,
            "timesText": info.get("dtguidance", ""),
            "state": info.get("prfstate", ""),
            "poster": info.get("poster", ""),
        }
        shows.append(show)

        # 날짜별 회차 펼치기
        d0 = max(datetime.strptime(show["from"], "%Y-%m-%d").date(), today)
        d1 = min(datetime.strptime(show["to"], "%Y-%m-%d").date(), end)
        day = d0
        while day <= d1:
            for start in schedule.get(day.weekday(), []):
                st = datetime.combine(day, datetime.strptime(start, "%H:%M").time())
                en = st + timedelta(minutes=runtime) if runtime else None
                sessions.append({
                    "date": day.isoformat(),
                    "start": start,
                    "end": en.strftime("%H:%M") if en else None,
                    "endEstimated": runtime_estimated,
                    "showId": show["id"],
                    "name": show["name"],
                    "hall": hall,
                    "seats": show["seats"],
                })
            day += timedelta(days=1)

    sessions.sort(key=lambda s: (s["date"], s["start"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "updatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source": "KOPIS 공연예술통합전산망",
        "range": [today.isoformat(), end.isoformat()],
        "shows": shows,
        "sessions": sessions,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"공연 {len(shows)}건, 회차 {len(sessions)}개 → {OUT}")
    for s in shows:
        print(f"  {s['from']}~{s['to']} | {s['hall']} ({s['seats']}석) | {s['runtimeMin']}분 | {s['timesText']} | {s['name']}")


if __name__ == "__main__":
    main()
