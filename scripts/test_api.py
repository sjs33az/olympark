import requests

# 실시간 올림픽공원 주차장(동2·남2·북2) 정보
url = "https://www.ksponco.or.kr/online/main/parkingorsApi.do"
params = {"apiKey": "PARKING21803504"} #딕셔너리

res = requests.get(url, params=params)
print(res.status_code) #200이면 정상
print(res.text) # 받은 내용

data = res.json()              # 글자를 파이썬 리스트/딕셔너리로 바꿈
print(data[0]["parking_sum"])  # 리스트 0번째 → "parking_sum" 값 → 1355