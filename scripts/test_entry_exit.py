"""입출차정보 API(API_CPM_008) 응답 확인용: 5줄만 받아 출력"""
import os
import sys

import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

url = "https://api.kcisa.kr/openapi/API_CPM_008/request"

for name in ["ENTRY_EXIT_SERVICE_KEY", "KCISA_SERVICE_KEY"]:
    key = os.getenv(name)
    print(f"== {name}: {'키 있음' if key else '키 없음'}")
    if not key:
        continue
    res = requests.get(url, params={"serviceKey": key, "numOfRows": 5, "pageNo": 1}, timeout=60)
    print("상태", res.status_code)
    print(res.text[:3000])
    print()
    break_on_success = res.status_code == 200 and "<item>" in res.text
    if break_on_success:
        break
    import time
    time.sleep(6)
