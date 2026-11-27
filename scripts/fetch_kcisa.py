import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("KCISA_SERVICE_KEY")
url = "https://api.kcisa.kr/openapi/API_CPM_009/request"

out_dir = Path("data/raw/kcisa")            # 저장할 폴더
out_dir.mkdir(parents=True, exist_ok=True)  # 없으면 만들고, 있으면 그냥 넘어감

for page in range(1, 9):
    path = out_dir / f"page_{page}.xml"

    # 이미 제대로 받은 페이지는 건너뛰기
    if path.exists() and "<item>" in path.read_text(encoding="utf-8"):
        print(f"page {page}: 이미 있음, 건너뜀")
        continue

    params = {"serviceKey": key, "numOfRows": 1000, "pageNo": page}

    for attempt in range(1, 6):                   # 실패하면 최대 5번까지 다시 시도
        time.sleep(10)                            # 5초에 1번 제한 → 여유 있게 10초
        res = requests.get(url, params=params, timeout=60)
        count = res.text.count("<item>")
        print(f"page {page} (시도 {attempt}): 상태 {res.status_code}, {count}줄")

        if res.status_code == 200 and count > 0:  # 성공했을 때만 저장
            path.write_text(res.text, encoding="utf-8")
            break                                 # 성공 → 재시도 반복을 빠져나감
        print("  → 실패, 저장 안 함:", res.text[:100])
    else:
        print(f"page {page}: 5번 모두 실패")      # break 없이 반복이 끝났을 때만 실행