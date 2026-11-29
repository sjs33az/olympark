# web — 올림픽공원 공연날, 차 가져갈까? (프론트엔드)

Vite + React 정적 사이트입니다. 프로젝트 전체 설명은 [루트 README](../README.md)를 보세요.

```bash
npm install
npm run dev      # 개발 서버 http://localhost:5173
npm run build    # 배포용 완성본 → dist/
```

- `src/components/` 화면 부품 (ParkingNow, ShowForecast, HourlyChart 등)
- `src/lib/forecast.js` 예측 계산 (날짜 유형, 혼잡 단계, 출차·도착 안내)
- `public/data/` 분석 결과 JSON (`patterns.json`, `exit_pattern.json`, `shows.json`)
