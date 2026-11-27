"""공연정보·대관정보 API 응답 확인용 (각 3줄)"""
import os
import sys
import time

import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

APIS = [
    ("공연정보", "https://api.kcisa.kr/openapi/service/rest/meta/KSCperf", "PERFORMANCE_SERVICE_KEY"),
    ("대관정보", "https://api.kcisa.kr/openapi/service/rest/meta12/getKSCD0803", "RENTAL_SERVICE_KEY"),
]

for name, url, keyname in APIS:
    res = requests.get(url, params={"serviceKey": os.getenv(keyname), "numOfRows": 3, "pageNo": 1}, timeout=60)
    print(f"== {name}: 상태 {res.status_code}")
    print(res.text[:3000])
    print()
    time.sleep(6)
