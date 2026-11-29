"""CSV 3종을 SQLite 데이터베이스(data/olympark.db)로 옮기기 — SQL 공부용

실행:  C:\\IT\\python310\\python.exe scripts\\load_sqlite.py
결과:  data/olympark.db  (약 200MB, git에는 올리지 않음)

만들어지는 표(테이블) 3개
┌──────────────────┬───────────────────────────────┬────────────┬──────────────────────────────┐
│ 테이블            │ 원본                           │ 줄 수       │ 한 줄의 의미                   │
├──────────────────┼───────────────────────────────┼────────────┼──────────────────────────────┤
│ parking_hourly   │ data/kcisa_2025.csv           │ 7,803      │ 1시간 (주차대수·날씨·공연명)    │
│ entry_exit       │ data/raw/entry_exit/*.csv     │ 2,411,225  │ 차 한 대 (입차·출차 시각)       │
│ show_sessions    │ data/kopis_2025_sessions.csv  │ 276        │ 공연 1회차 (시작·종료·공연장)   │
└──────────────────┴───────────────────────────────┴────────────┴──────────────────────────────┘

SQLite란?
- 서버 없이 '파일 하나'가 곧 데이터베이스인 가벼운 DB. 파이썬에 기본으로 들어 있어 설치가 필요 없다.
- 만든 olympark.db는 VSCode 확장 "SQLite Viewer"나 프로그램 "DB Browser for SQLite"로 열어 볼 수 있다.
- 테이블이 만들어지면 SELECT, GROUP BY, JOIN 으로 자유롭게 조회해 볼 수 있다.
"""
import csv
import glob
import sqlite3
import time
from pathlib import Path

DB = Path("data/olympark.db")


def to_int(text):
    """'1,234' 나 '' 같은 글자를 숫자로. 비어 있으면 None → DB에는 NULL(값 없음)로 들어간다."""
    text = (text or "").replace(",", "").strip()
    return int(float(text)) if text else None


def to_float(text):
    text = (text or "").strip()
    return float(text) if text else None


def main():
    start = time.time()

    # ── 0. 이전에 만든 DB가 있으면 지우고 새로 만든다 (여러 번 실행해도 결과가 같도록) ──
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)  # DB 파일 열기. 없으면 새로 만든다
    cur = con.cursor()  # SQL을 실행하는 '커서'

    # ── 1. 표 만들기: CREATE TABLE ─────────────────────────────────────
    # 칸 이름은 SQL에서 쓰기 편하게 영어로. 종류: INTEGER(정수) REAL(소수) TEXT(글자)
    # 날짜·시각은 SQLite에 날짜 전용 종류가 없어 'YYYY-MM-DD HH:MM:SS' 글자로 저장한다.
    # 이 형식은 글자 순서 = 시간 순서라서 비교(<, BETWEEN)와 정렬이 그대로 된다.
    cur.executescript("""
        CREATE TABLE parking_hourly (
            id            INTEGER PRIMARY KEY,  -- 원본 LOCAL_ID. PRIMARY KEY = 줄마다 다른 고유 번호
            datetime      TEXT NOT NULL,        -- '2025-01-01 00:00:00' (그 1시간의 시작)
            parking       INTEGER,              -- 주차대수 = 그 시각 주차장 안에 있는 차 (재차 대수)
            visitors      INTEGER,              -- 방문객 (주차대수×3~5 추정치라 분석엔 쓰지 않음)
            show_name     TEXT,                 -- 공연명 (공연 없으면 빈 글자 '')
            show_audience INTEGER,              -- 공연관람객수 (같은 시간 여러 공연이면 합계)
            temperature   REAL,                 -- 기온(℃)
            wind          REAL,                 -- 풍속
            rain          REAL,                 -- 강수량(mm)
            humidity      INTEGER,              -- 습도(%)
            holiday       TEXT                  -- 휴일 이름 (평일이면 '')
        );

        CREATE TABLE entry_exit (
            id         TEXT PRIMARY KEY,   -- 원본 LOCAL_ID (예: B050-1872898)
            entrance   TEXT,               -- 들어온 문 (예: 동2문입구#1)
            entry_time TEXT,               -- 입차 시각 '2025-08-24 13:48:38'
            exit_gate  TEXT,               -- 나간 문
            exit_time  TEXT                -- 출차 시각
        );

        CREATE TABLE show_sessions (
            date     TEXT,     -- 공연 날짜 '2025-01-11'
            start    TEXT,     -- 시작 '19:30'
            end_time TEXT,     -- 종료 '21:30' (KOPIS 공연 길이로 계산. END는 SQL 예약어라 end_time)
            runtime  INTEGER,  -- 공연 길이(분)
            hall     TEXT,     -- 공연장 (예: KSPO DOME(체조경기장))
            seats    INTEGER,  -- 공연장 좌석 수
            name     TEXT,     -- 공연명
            show_id  TEXT      -- KOPIS 공연 ID
        );
    """)

    # ── 2. 연계 데이터 넣기: INSERT ────────────────────────────────────
    # executemany: 여러 줄을 한 번에 넣는다. ? 자리에 튜플의 값이 차례로 들어간다.
    # (값을 글자로 이어 붙이지 않고 ? 로 넘기는 이유: 따옴표가 섞인 공연명도 안전하게 들어가고,
    #  'SQL 인젝션' 같은 보안 문제도 막는다)
    with open("data/kcisa_2025.csv", encoding="utf-8-sig") as f:
        rows = [
            (int(r["id"]), r["datetime"], to_int(r["주차대수"]), to_int(r["방문객"]), r["공연명"],
             to_int(r["공연관람객수"]), to_float(r["기온"]), to_float(r["풍향"]), to_float(r["강수량"]),
             to_int(r["습도"]), r["휴일"])
            for r in csv.DictReader(f)
        ]
    cur.executemany("INSERT INTO parking_hourly VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    print(f"parking_hourly: {len(rows):,}줄")

    # ── 3. 입출차 기록 넣기 (242개 파일 반복) ──────────────────────────
    # 240만 줄이라 파일 하나(1만 줄)씩 읽어서 넣는다. 전부 한꺼번에 메모리에 올리지 않기 위해서.
    total = 0
    files = sorted(glob.glob("data/raw/entry_exit/page_*.csv"))
    for i, path in enumerate(files, 1):
        with open(path, encoding="utf-8") as f:
            rows = [(r["id"], r["입구"], r["입차시간"], r["출구"], r["출차시간"]) for r in csv.DictReader(f)]
        cur.executemany("INSERT INTO entry_exit VALUES (?,?,?,?,?)", rows)
        total += len(rows)
        if i % 40 == 0 or i == len(files):
            print(f"  entry_exit: {i}/{len(files)} 파일, {total:,}줄")

    # ── 4. 공연 회차 넣기 ─────────────────────────────────────────────
    with open("data/kopis_2025_sessions.csv", encoding="utf-8-sig") as f:
        rows = [
            (r["date"], r["start"], r["end"], to_int(r["runtime"]), r["hall"], to_int(r["seats"]), r["name"], r["id"])
            for r in csv.DictReader(f)
        ]
    cur.executemany("INSERT INTO show_sessions VALUES (?,?,?,?,?,?,?,?)", rows)
    print(f"show_sessions: {len(rows):,}줄")

    # ── 5. 인덱스 만들기: CREATE INDEX ───────────────────────────────
    # 인덱스 = 책 뒤의 '찾아보기'. 240만 줄에서 "출차 시각이 2025-04-06인 줄"을 찾을 때
    # 인덱스가 없으면 처음부터 끝까지 다 읽고(풀 스캔), 있으면 바로 찾아간다.
    # 대신 DB 파일이 커지고 넣는 속도가 느려지므로, 자주 찾는 칸에만 만든다.
    cur.executescript("""
        CREATE INDEX idx_entry_time ON entry_exit(entry_time);
        CREATE INDEX idx_exit_time  ON entry_exit(exit_time);
        CREATE INDEX idx_parking_dt ON parking_hourly(datetime);
        CREATE INDEX idx_show_date  ON show_sessions(date);
    """)

    # ── 6. 저장(COMMIT)하고 닫기 ─────────────────────────────────────
    # 파이썬 sqlite3는 INSERT를 '거래(트랜잭션)'로 묶어 두었다가 commit()할 때 한꺼번에 저장한다.
    # commit 전에 프로그램이 멈추면 넣은 내용은 모두 취소된다 → 반쯤 들어간 DB가 생기지 않는다.
    con.commit()

    # ── 7. 잘 들어갔는지 확인: SELECT COUNT(*) ───────────────────────
    for table in ["parking_hourly", "entry_exit", "show_sessions"]:
        n = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"확인 {table}: {n:,}줄")
    con.close()
    size = DB.stat().st_size / 1024 / 1024
    print(f"완료 → {DB} ({size:.0f}MB, {time.time() - start:.0f}초)")


if __name__ == "__main__":
    main()
