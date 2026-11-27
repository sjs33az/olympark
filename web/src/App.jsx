import ParkingNow from './components/ParkingNow.jsx'
import TransitGuide from './components/TransitGuide.jsx'
// import FacilityMap from './components/FacilityMap.jsx' // 기능 3 보류

// 화면 전체 틀. 기능 1·2·3을 각각 부품(컴포넌트)으로 만들어 여기에 끼워 넣는다.
export default function App() {
  return (
    <main className="app">
      <header>
        <h1>올림픽공원 공연날, 차 가져갈까?</h1>
        <p className="sub">공연 일정으로 미리 보는 주차 혼잡과 대중교통 안내</p>
      </header>

      <ParkingNow />

      <section className="card">
        <h2>오늘의 공연과 혼잡 예측</h2>
        <p className="todo">공연 목록과 시간대별 예상 혼잡도는 2025년 데이터 분석 후 추가됩니다.</p>
        <TransitGuide />
      </section>

      {/* 기능 3(편의시설 지도)은 보류. 주차·공연 기능 완성 후 좌표를 채워 다시 켠다 */}
      {/* <FacilityMap /> */}

      <footer className="muted">
        데이터: 한국체육산업개발(주) 올림픽공원 실시간 주차현황 · 2025 차량입출차·공연·날씨 연계 데이터 · 입출차정보
        <br />
        지도: © OpenStreetMap contributors
      </footer>
    </main>
  )
}
