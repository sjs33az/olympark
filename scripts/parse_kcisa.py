import csv
import xml.etree.ElementTree as ET
from pathlib import Path

rows = []

for path in sorted(Path("data/raw/kcisa").glob("page_*.xml")):
    try:
        root = ET.parse(path).getroot()      # XML 파일을 나무 구조로 읽음
    except ET.ParseError:
        print(f"{path.name}: XML 아님, 건너뜀")
        continue

    for item in root.iter("item"):           # <item> 하나 = 1시간 기록 하나
        row = {
            "id": item.findtext("LOCAL_ID"),
            "datetime": item.findtext("ISSUED_DATE"),
        }

        # TITLE: "공연명:OOO,공연관람객수:123"
        # 공연명 안에 쉼표가 있을 수 있어서 '뒤에서부터' 잘라냄
        title = item.findtext("TITLE") or ""
        name_part, _, count_part = title.rpartition(",공연관람객수:")
        row["공연명"] = name_part.replace("공연명:", "", 1).strip()
        row["공연관람객수"] = count_part.strip()

        # DESCRIPTION: "주차대수:331,방문객:1655, 기온:-5.2, ..."
        desc = item.findtext("DESCRIPTION") or ""
        for part in desc.split(","):         # 쉼표로 조각내기
            if ":" in part:
                name, value = part.split(":", 1)   # 첫 번째 : 기준으로 두 조각
                row[name.strip()] = value.strip()  # 앞뒤 공백 제거

        rows.append(row)

rows.sort(key=lambda r: r["datetime"])       # 시간순 정렬

fields = ["id", "datetime", "공연명", "공연관람객수",
          "주차대수", "방문객", "기온", "풍향", "강수량", "습도", "휴일"]

with open("data/kcisa_2025.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fields, restval="", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

print(f"총 {len(rows)}줄 저장")
for r in rows[:3]:
    print(r)