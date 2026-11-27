import { useState } from 'react'
import { carPlan, forecastFor, toISODate } from '../lib/forecast.js'
import HourlyChart from './HourlyChart.jsx'
import LevelBadge from './LevelBadge.jsx'
import TransitGuide from './TransitGuide.jsx'

// 기능 2: 공연과 혼잡 예측 (오늘부터 7일)
const WD = ['일', '월', '화', '수', '목', '금', '토']
const BIG_HALL_SEATS = 2000 // 이 이상 좌석의 공연장만 '큰 공연'으로 표시

function nextDays(n) {
  const out = []
  const d = new Date()
  for (let i = 0; i < n; i++) {
    const c = new Date(d)
    c.setDate(d.getDate() + i)
    out.push(c)
  }
  return out
}

function shortHall(hall) {
  return hall.replace(/\(.*?\)/g, '').trim()
}

export default function ShowForecast({ patterns, shows, exitPattern }) {
  const days = nextDays(7)
  const [iso, setIso] = useState(toISODate(days[0]))
  const f = forecastFor(iso, patterns, shows)
  const isToday = iso === toISODate(new Date())
  const nowHour = isToday ? new Date().getHours() : null
  const bigSessions = f.sessions.filter((s) => (s.seats ?? 0) >= BIG_HALL_SEATS)
  const plan = carPlan(f.sessions, exitPattern)

  const ends = bigSessions
    .filter((s) => s.end)
    .map((s) => ({ time: s.end, label: `${shortHall(s.hall)} 종료` }))

  return (
    <section className="card">
      <h2>공연과 혼잡 예측</h2>

      <div className="day-chips" role="tablist" aria-label="날짜 선택">
        {days.map((d, i) => {
          const dIso = toISODate(d)
          const hasBig = shows.sessions.some((s) => s.date === dIso && (s.seats ?? 0) >= BIG_HALL_SEATS)
          return (
            <button
              key={dIso}
              role="tab"
              aria-selected={dIso === iso}
              className={`day-chip ${dIso === iso ? 'on' : ''}`}
              onClick={() => setIso(dIso)}
            >
              <span className="dc-wd">{i === 0 ? '오늘' : WD[d.getDay()]}</span>
              <span className="dc-d">
                {d.getMonth() + 1}/{d.getDate()}
              </span>
              {hasBig && <span className="dc-dot" title="큰 공연 있음" />}
            </button>
          )
        })}
      </div>

      {/* 결론: 차를 가져간다면 언제 도착하고 언제 나올까 */}
      {plan ? (
        <div className="plan">
          <p className="plan-q">차를 가져간다면</p>

          {plan.exits.map((e) => (
            <div key={e.hall + e.end} className="plan-row plan-exit">
              <span className="plan-tag">출차</span>
              <div>
                <p className="plan-main">
                  <strong>
                    {e.busyFrom}~{e.busyTo}
                  </strong>{' '}
                  출차가 가장 몰려요 → <strong>{e.clear} 이후</strong> 출차하면 한산해요
                </p>
                <p className="muted small">
                  {shortHall(e.hall)} 종료 {e.end}
                  {e.endEstimated ? '(추정)' : ''} 기준 · 2025년 같은 공연장 공연 {e.days}일의 출차 기록 분석
                </p>
              </div>
            </div>
          ))}

          <div className="plan-row">
            <span className="plan-tag plan-tag-in">도착</span>
            <div>
              <p className="plan-main">
                <strong>{plan.arriveBy} 전</strong>에 도착하세요
              </p>
              <p className="muted small">
                첫 공연 {plan.firstStart} 시작 2시간 전부터 1시간 전까지 입차가 가장 몰립니다. 굿즈 구매 등으로{' '}
                {plan.rushFrom}부터 이미 평소의 2배가 들어와요.
              </p>
            </div>
          </div>

          <p className="muted small plan-peak">
            가장 붐비는 시간 {f.peak.hour}시 · 예상 {f.peak.count.toLocaleString()}대{' '}
            <LevelBadge level={f.peak.level} size="sm" />
          </p>
        </div>
      ) : (
        <div className="plan">
          <p className="plan-q">이날은 큰 공연이 없어요</p>
          <p className="plan-main">
            오후·저녁 가장 붐비는 시간 <strong>{f.peak.hour}시</strong> · 예상 {f.peak.count.toLocaleString()}대{' '}
            <LevelBadge level={f.peak.level} size="sm" />
          </p>
        </div>
      )}

      {/* 공연 목록 */}
      <h3 className="sub-h">
        {f.sessions.length ? `공연 ${f.sessions.length}회` : '예정된 공연 없음'}
        <span className="muted">
          {' '}
          · {f.dayTypeLabel} · {f.scale.label}
        </span>
      </h3>
      {f.sessions.length > 0 && (
        <ul className="sessions">
          {f.sessions.map((s, i) => (
            <li key={i}>
              <span className="s-time">
                {s.start} ~ {s.end ?? '?'}
                {s.endEstimated && (
                  <span className="est" title="공연 길이 정보가 없어 공연장 평균 길이로 추정">
                    추정
                  </span>
                )}
              </span>
              <span className="s-name">{s.name}</span>
              <span className="s-hall muted">
                {shortHall(s.hall)}
                {s.seats ? ` · ${s.seats.toLocaleString()}석` : ''}
              </span>
            </li>
          ))}
        </ul>
      )}

      <h3 className="sub-h">시간대별 예상 주차대수</h3>
      <HourlyChart
        hourly={f.hourly}
        levels={patterns.levels}
        ends={ends}
        nowHour={nowHour}
        focus={f.sessions.length ? f.focus : null}
      />
      <p className="muted small">
        2025년 같은 유형의 날({f.dayTypeLabel}·{f.scale.label}) {f.profile.days}일의 시간대별 평균입니다.
        {f.sessions.length > 0 && ' 옅은 회색 구간은 공연 전후 시간, 진한 막대는 지금 시각입니다.'}
        {ends.length > 0 && ' 공연이 끝난 직후에는 출차가 한꺼번에 몰려 주차장 출구와 주변 도로가 막힙니다.'}
      </p>

      {/* 대중교통 안내는 보조로 항상 아래에 (공연날) */}
      {bigSessions.length > 0 && <TransitGuide />}

      <details className="table-view">
        <summary>표로 보기</summary>
        <table>
          <thead>
            <tr>
              <th>시각</th>
              <th>예상 주차대수</th>
              <th>혼잡도</th>
            </tr>
          </thead>
          <tbody>
            {f.hourly
              .filter((d) => d.hour >= 8)
              .map((d) => (
                <tr key={d.hour}>
                  <td>{d.hour}시</td>
                  <td>{d.count.toLocaleString()}대</td>
                  <td>{d.level.label}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </section>
  )
}
