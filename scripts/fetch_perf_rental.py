"""공연정보(KSCperf)·대관정보(getKSCD0803) 전체 받기 → data/raw/perf/*.xml, data/raw/rental/*.xml
description(HTML 본문)이 커서 원본 XML은 data/raw 에만 둔다.
"""
import math
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

APIS = [
    ("perf", "https://api.kcisa.kr/openapi/service/rest/meta/KSCperf", "PERFORMANCE_SERVICE_KEY"),
    ("rental", "https://api.kcisa.kr/openapi/service/rest/meta12/getKSCD0803", "RENTAL_SERVICE_KEY"),
]
ROWS = 500
WAIT = 6


def get(url, key, page):
    for attempt in range(5):
        time.sleep(WAIT)
        res = requests.get(url, params={"serviceKey": key, "numOfRows": ROWS, "pageNo": page}, timeout=120)
        if res.status_code == 200 and "<resultCode>0000" in res.text:
            return res.text
        print(f"  page {page} 시도 {attempt + 1}: {res.status_code} {res.text[:80]}")
    return None


for name, url, keyname in APIS:
    key = os.getenv(keyname)
    out = Path(f"data/raw/{name}")
    out.mkdir(parents=True, exist_ok=True)
    first = get(url, key, 1)
    if first is None:
        print(f"{name}: 1페이지 실패")
        continue
    total = int(re.search(r"<totalCount>(\d+)</totalCount>", first).group(1))
    pages = math.ceil(total / ROWS)
    print(f"{name}: 전체 {total}건, {pages}페이지")
    for page in range(1, pages + 1):
        path = out / f"page_{page:03d}.xml"
        if path.exists():
            continue
        text = first if page == 1 else get(url, key, page)
        if text:
            path.write_text(text, encoding="utf-8")
            print(f"  page {page} 저장")
