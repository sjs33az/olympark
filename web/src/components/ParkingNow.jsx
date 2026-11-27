import { useEffect, useState } from 'react'
import { forecastFor, levelOf, toISODate } from '../lib/forecast.js'
import LevelBadge from './LevelBadge.jsx'

// 기능 1: 실시간 주차현황 + 평소 같은 유형의 날 대비 수준
// 한국체육산업개발이 공개한 API. 동2·남2·북2 주차장에 지금 있는 차량 합계 1개 숫자를 준다.
// 공개 키라서 화면 코드에 그대로 둬도 된다.
const API_URL =
  'https://www.ksponco.or.kr/online/main/parkingorsApi.do?apiKey=PARKING21803504'
const REFRESH_MS = 60 * 1000 // 1분마다 새로고침

export default function ParkingNow({ patterns, shows }) {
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
  if (patterns && shows) {
    const now = updatedAt ?? new Date()
    const f = forecastFor(toISODate(now), patterns, shows)
    usual = { avg: f.profile.mean[now.getHours()], label: `${f.dayTypeLabel}·${f.scale.label}`, hour: now.getHours() }
  }
  const level = patterns ? levelOf(count, patterns.levels) : null
  const diff = usual && count != null ? Math.round(((count - usual.avg) / usual.avg) * 100) : null

  return (
    <section className="card">
      <div className="card-head">
        <h2>지금 주차 현황</h2>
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
              <span className="unit">대</span>
            </p>
            <LevelBadge level={level} />
          </div>
          <p className="muted">
            동2·남2·북2 주차장에 지금 있는 차량
            {updatedAt && ` · ${updatedAt.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })} 기준`}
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
    </section>
  )
}
