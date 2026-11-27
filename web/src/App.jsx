// 화면 전체 틀. 기능 1·2·3을 각각 부품(컴포넌트)으로 만들어 여기에 끼워 넣는다.
export default function App() {
  return (
    <main className="app">
      <header>
        <h1>올림픽공원 공연날, 차 가져갈까?</h1>
        <p className="sub">공연 일정으로 미리 보는 주차 혼잡과 대중교통 안내</p>
      </header>

      <section className="card">
        <h2>지금 주차 현황</h2>
        <p className="todo">기능 1: 실시간 주차대수 (준비 중)</p>
      </section>

      <section className="card">
        <h2>오늘의 공연과 혼잡 예측</h2>
        <p className="todo">기능 2: 공연 목록, 시간대별 예상 혼잡도, 대중교통 안내 (준비 중)</p>
      </section>

      <section className="card">
        <h2>공연장 주변 편의시설</h2>
        <p className="todo">기능 3: 주차장·편의점·식당·화장실·쉴 곳 지도 (준비 중)</p>
      </section>
    </main>
  )
}
