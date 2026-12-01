import { useEffect, useState } from 'react'
import ParkingNow from './components/ParkingNow.jsx'
import ShowForecast from './components/ShowForecast.jsx'
// import FacilityMap from './components/FacilityMap.jsx' // 기능 3 보류

// 데이터 파일(public/data/*.json)을 한 번 읽어 오는 도우미
function useJson(name) {
  const [data, setData] = useState(null)
  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/${name}`)
      .then((r) => r.json())
      .then(setData)
      .catch(() => setData(null))
  }, [name])
  return data
}

// 화면 전체 틀. 분석 결과(patterns.json)와 공연 일정(shows.json)을 각 기능에 나눠 준다.
export default function App() {
  const patterns = useJson('patterns.json')
  const shows = useJson('shows.json')
  const exitPattern = useJson('exit_pattern.json')
  const exitGates = useJson('exit_gates.json')

  return (
    <main className="app">
      <header>
        <h1>
          <span aria-hidden="true">🌳</span> 올림픽공원 공연날, 차 가져갈까?
        </h1>
        <p className="sub">공연 일정으로 미리보는 올공 주차장 혼잡도</p>
      </header>

      <ParkingNow patterns={patterns} shows={shows} />

      {patterns && shows ? (
        <ShowForecast patterns={patterns} shows={shows} exitPattern={exitPattern} exitGates={exitGates} />
      ) : (
        <section className="card">
          <p className="muted">예측 데이터를 불러오는 중…</p>
        </section>
      )}

      {/* 기능 3(편의시설 지도)은 보류. 주차·공연 기능 완성 후 좌표를 채워 다시 켠다 */}
      {/* <FacilityMap /> */}

      <footer className="muted">
        데이터: 한국체육산업개발(주) 올림픽공원 실시간 주차현황 · 2025 차량입출차·공연·날씨 연계 데이터 · 입출차정보 ·
        공연정보 / 예술경영지원센터 KOPIS 공연예술통합전산망
        {shows && (
          <>
            <br />
            공연 일정 갱신 {shows.updatedAt}
          </>
        )}
      </footer>
    </main>
  )
}
