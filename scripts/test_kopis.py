"""KOPIS 시험 호출: 올림픽공원 공연시설 코드 찾기 → 이번 달 공연 목록 → 공연 상세(시각·길이)"""
import os
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()
KEY = os.getenv("KOPIS_SERVICE_KEY")
BASE = "https://www.kopis.or.kr/openApi/restful"
# KOPIS는 User-Agent가 없는(파이썬 기본) 요청을 "Request Blocked"로 막는다
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) olympark-parking-forecast"}


def call(path, **params):
    time.sleep(1)
    res = requests.get(f"{BASE}/{path}", params={"service": KEY, **params}, headers=HEADERS, timeout=60)
    print(f"[{path}] 상태 {res.status_code}")
    if res.status_code != 200 or not res.text.lstrip().startswith("<"):
        print(res.text[:300])
        return None
    return ET.fromstring(res.content)


# ① 공연시설 찾기
root = call("prfplc", cpage=1, rows=50, shprfnmfct="올림픽")
facilities = []
if root is not None:
    for db in root.iter("db"):
        row = {ch.tag: (ch.text or "").strip() for ch in db}
        facilities.append(row)
        print("  ", row)

# ② 시설 상세 (공연장 목록)
for f in facilities:
    if "올림픽공원" in f.get("fcltynm", "") or "KSPO" in f.get("fcltynm", ""):
        d = call(f"prfplc/{f['mt10id']}")
        if d is not None:
            for hall in d.iter("mt13"):
                print("    공연장:", {ch.tag: (ch.text or "").strip() for ch in hall})

# ③ 이번 기간 공연 목록 (시설 코드로)
today = date.today()
st, ed = today.strftime("%Y%m%d"), (today + timedelta(days=30)).strftime("%Y%m%d")
shows = []
for f in facilities:
    root = call("pblprfr", stdate=st, eddate=ed, cpage=1, rows=50, prfplccd=f["mt10id"])
    if root is None:
        continue
    for db in root.iter("db"):
        row = {ch.tag: (ch.text or "").strip() for ch in db}
        shows.append(row)
        print("  ", row.get("prfpdfrom"), "~", row.get("prfpdto"), "|", row.get("prfnm"), "|", row.get("fcltynm"), "|", row.get("mt20id"))

# ④ 공연 상세 3건
for s in shows[:3]:
    d = call(f"pblprfr/{s['mt20id']}")
    if d is not None:
        db = d.find("db")
        info = {ch.tag: (ch.text or "").strip() for ch in db if ch.tag in
                ("prfnm", "prfpdfrom", "prfpdto", "fcltynm", "prfruntime", "dtguidance", "prfstate")}
        print("  상세:", info)
