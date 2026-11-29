import { useEffect, useState } from 'react'
import { forecastFor, LEVELS, toISODate } from '../lib/forecast.js'
import LevelBadge from './LevelBadge.jsx'
import ParkingMap from './ParkingMap.jsx'

// 동2·남2·북2문 주차장 기준 대수: 한체산 '주차장 예상 이용률 서비스'(ksponco.or.kr/online/main/parking.do)의
// "○○대 주차 중 / 2,200대 가능" 표기. 혼잡 단계도 같은 페이지 범례(50·70·90%)를 따른다.
const CAPACITY = 2200
function levelOfRate(rate) {
  if (rate == null) return null
  if (rate >= 0.9) return { ...LEVELS[3], label: '만차' }
  if (rate >= 0.7) return LEVELS[2]
  if (rate >= 0.5) return { ...LEVELS[1], label: '다소 혼잡' }
  return LEVELS[0]
}

function hallGroupOf(hall) {
  if (/KSPO|체조/.test(hall)) return 'KSPO DOME'
  if (/핸드볼|티켓링크/.test(hall)) return '티켓링크 라이브 아레나'
  if (/올림픽홀/.test(hall)) return '올림픽홀'
  return null
}

// 기능 1: 실시간 주차현황 + 평소 같은 유형의 날 대비 수준
// 한국체육산업개발이 공개한 API. 동2·남2·북2 주차장에 지금 있는 차량 합계 1개 숫자를 준다.
// 공개 키라서 화면 코드에 그대로 둬도 된다.
const API_URL =
  'https://www.ksponco.or.kr/online/main/parkingorsApi.do?apiKey=PARKING21803504'
const REFRESH_MS = 60 * 1000 // 1분마다 새로고침

export default function ParkingNow({ patterns, shows, exitGates }) {
  const [count, setCount] = useState(null)
  const [updatedAt, setUpdatedAt] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  async function load() {
    setLoading(true)
    try {
      const res = await fetch(API_URL)
      if (!res.ok) throw new Error(`상태 ${res.status}`)
      const data = await res.json() // [{"parking_sum":1355}]
      setCount(data[0].parking_sum)
      setUpdatedAt(new Date())
      setError(null)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load() // 처음 화면이 뜰 때 한 번
    const timer = setInterval(load, REFRESH_MS) // 그 뒤로 1분마다
    return () => clearInterval(timer) // 화면을 떠나면 타이머 정리
  }, [])

  // 평소 비교: 오늘과 같은 유형(요일 구분 × 공연 규모)인 2025년 날들의 같은 시각 평균
  let usual = null
  let hallGroup = null // 오늘 가장 큰 공연의 공연장 묶음 → 지도 말풍선 기준
  if (patterns && shows) {
    const now = updatedAt ?? new Date()
    const f = forecastFor(toISODate(now), patterns, shows)
    usual = { avg: f.profile.mean[now.getHours()], label: `${f.dayTypeLabel}·${f.scale.label}`, hour: now.getHours() }
    const biggest = [...f.sessions].sort((a, b) => (b.seats ?? 0) - (a.seats ?? 0))[0]
    hallGroup = biggest && (biggest.seats ?? 0) >= 2000 ? hallGroupOf(biggest.hall) : null
  }
  const rate = count != null ? count / CAPACITY : null
  const level = levelOfRate(rate)
  const diff = usual && count != null ? Math.round(((count - usual.avg) / usual.avg) * 100) : null

  return (
    <section className="card">
      <div className="card-head">
        <h2>
          <span aria-hidden="true">🚗</span> 지금 주차 현황
        </h2>
        <button className="ghost" onClick={load} disabled={loading}>
          {loading ? '불러오는 중…' : '새로고침'}
        </button>
      </div>

      {error && count === null ? (
        <p className="error">주차 정보를 불러오지 못했습니다 ({error}). 잠시 후 다시 시도해 주세요.</p>
      ) : (
        <>
          <div className="now-row">
            <p className="big-number">
              {count === null ? '–' : count.toLocaleString()}
              <span className="unit">/ {CAPACITY.toLocaleString()}대</span>
            </p>
            {rate != null && <span className="rate">{Math.round(rate * 100)}%</span>}
            <LevelBadge level={level} />
          </div>
          <p className="muted">
            동2·남2·북2문 주차장에 지금 있는 차량
            {updatedAt && ` · ${updatedAt.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })} 기준`}
            <br />
            <span className="small">기준 2,200대·혼잡 단계는 한국체육산업개발 '주차장 예상 이용률 서비스' 기준</span>
          </p>
          {usual && diff != null && (
            <p className="compare">
              평소 이런 날({usual.label}) {usual.hour}시 평균 <strong>{usual.avg.toLocaleString()}대</strong>보다{' '}
              <strong>
                {Math.abs(diff)}% {diff >= 0 ? '많아요' : '적어요'}
              </strong>
            </p>
          )}
        </>
      )}
      <ParkingMap exitGates={exitGates} hallGroup={hallGroup} />
    </section>
  )
}
