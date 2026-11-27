import os
import requests
from dotenv import load_dotenv

load_dotenv()                                # .env 파일 내용을 불러옴
key = os.getenv("KCISA_SERVICE_KEY")         # 그중 이 이름의 값을 꺼냄
print("키 있음" if key else "키 없음")        # 키 자체는 절대 print하지 않기

url = "https://api.kcisa.kr/openapi/API_CPM_009/request"
params = {
    "serviceKey": key,
    "numOfRows": 5,    # 한 번에 몇 줄 가져올지
    "pageNo": 1,       # 몇 번째 페이지인지
}

res = requests.get(url, params=params)
print(res.status_code)
print(res.text[:2000])   # 길 수 있으니 앞 2000자만