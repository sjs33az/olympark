"""올림픽공원 2025 입출차정보(API_CPM_008) 전체 받기

- 약 241만 건 → 10,000건씩 242페이지, 5초에 1회 제한이라 약 30분
- XML(페이지당 4.4MB)은 저장하지 않고 필요한 값만 뽑아 페이지별 CSV로 저장
  → data/raw/entry_exit/page_0001.csv ...
- 중간에 끊겨도 다시 실행하면 받은 페이지는 건너뜀
"""
import csv
import math
import os
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
from dotenv import load_dotenv

LOG = Path("data/raw/entry_exit_log.txt")


def say(msg):
    """진행 상황을 기록 파일에 남김 (화면이 없는 백그라운드 실행에서도 동작)"""
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    if sys.stdout:
        print(msg, flush=True)


load_dotenv()
key = os.getenv("ENTRY_EXIT_SERVICE_KEY")
url = "https://api.kcisa.kr/openapi/API_CPM_008/request"
ROWS = 10000
WAIT = 6          # 5초에 1회 제한 → 여유 있게 6초
FIELDS = ["id", "입구", "입차시간", "출구", "출차시간"]

out_dir = Path("data/raw/entry_exit")
out_dir.mkdir(parents=True, exist_ok=True)


def request_page(page):
    """한 페이지 요청. 성공하면 XML 루트, 5번 실패하면 None"""
    for attempt in range(1, 6):
        time.sleep(WAIT)
        try:
            res = requests.get(url, params={"serviceKey": key, "numOfRows": ROWS, "pageNo": page}, timeout=180)
        except requests.RequestException as e:
            say(f"  page {page} 시도 {attempt}: 연결 오류 {e}")
            continue
        if res.status_code == 200 and "<item>" in res.text:
            return ET.fromstring(res.content)
        say(f"  page {page} 시도 {attempt}: 상태 {res.status_code} {res.text[:80]}")
        if res.status_code == 429:
            time.sleep(WAIT)
    return None


def parse_item(item):
    """DESCRIPTION: '입구:동2문입구#1, 입차시간:2025-08-24 13:48:38, 출구:동2문출구#1, 출차시간:...'"""
    row = {"id": item.findtext("LOCAL_ID")}
    for part in (item.findtext("DESCRIPTION") or "").split(","):
        if ":" in part:
            name, value = part.split(":", 1)
            row[name.strip()] = value.strip()
    return row


def save_page(page, root):
    path = out_dir / f"page_{page:04d}.csv"
    tmp = path.with_suffix(".tmp")
    items = root.iter("item")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, restval="", extrasaction="ignore")
        writer.writeheader()
        n = 0
        for item in items:
            writer.writerow(parse_item(item))
            n += 1
    tmp.replace(path)     # 다 쓴 다음에 이름을 바꿔서, 반쯤 쓰다 끊긴 파일이 남지 않게
    return n


# 1페이지로 전체 건수 확인
first = request_page(1)
if first is None:
    sys.exit("1페이지 요청 실패")
total = int(first.findtext(".//totalCount"))
pages = math.ceil(total / ROWS)
say(f"전체 {total:,}건 → {pages}페이지")

failed = []
start = time.time()
for page in range(1, pages + 1):
    path = out_dir / f"page_{page:04d}.csv"
    if path.exists():
        continue
    root = first if page == 1 else request_page(page)
    if root is None:
        failed.append(page)
        continue
    n = save_page(page, root)
    elapsed = time.time() - start
    say(f"page {page}/{pages}: {n}건 저장 ({elapsed / 60:.1f}분 경과)")

say("완료" if not failed else f"실패한 페이지 {failed} → 다시 실행하면 그 페이지만 받음")
