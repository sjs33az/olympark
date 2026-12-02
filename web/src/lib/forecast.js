// 예측 계산 모음. patterns.json(2025 분석 결과)과 shows.json(KOPIS 공연 일정)만으로 동작한다.

// 공휴일 (KOPIS 일정 범위 안의 것만 있으면 됨. 매년 갱신)
const HOLIDAYS = new Set(['2026-12-25', '2027-01-01', '2027-02-06', '2027-02-07', '2027-02-08', '2027-03-01'])

export const LEVELS = [
  { key: 'free', label: '여유', icon: '○' },
  { key: 'normal', label: '보통', icon: '◐' },
  { key: 'busy', label: '혼잡', icon: '▲' },
  { key: 'jam', label: '매우 혼잡', icon: '■' },
]

export function toISODate(d) {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

export function dayTypeOf(iso) {
  const wd = new Date(`${iso}T00:00:00`).getDay() // 0=일, 6=토
  return wd === 0 || wd === 6 || HOLIDAYS.has(iso) ? 'weekend' : 'weekday'
}

// 그날 공연이 열리는 공연장 좌석 수 합계 → 공연 규모
export function scaleOf(sessions, patterns) {
  const seatsByHall = {}
  for (const s of sessions) seatsByHall[s.hall] = s.seats ?? 0
  const total = Object.values(seatsByHall).reduce((a, b) => a + b, 0)
  let key = 'none'
  for (const sc of patterns.scales) if (sessions.length && total >= sc.minAudience) key = sc.key
  return { key, total, label: patterns.scales.find((s) => s.key === key).label }
}

export function levelOf(count, levels) {
  if (count == null) return null
  if (count >= levels.p90) return LEVELS[3]
  if (count >= levels.p75) return LEVELS[2]
  if (count >= levels.p50) return LEVELS[1]
  return LEVELS[0]
}

// "HH:MM" + 분 → "HH:MM" (자정 넘으면 24:10 대신 00:10)
export function addMinutes(hhmm, minutes) {
  const [h, m] = hhmm.split(':').map(Number)
  const t = (((h * 60 + m + minutes) % 1440) + 1440) % 1440
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`
}

function hallGroup(hall) {
  if (/KSPO|체조/.test(hall)) return 'KSPO DOME'
  if (/핸드볼|티켓링크/.test(hall)) return '티켓링크 라이브 아레나'
  if (/올림픽홀/.test(hall)) return '올림픽홀'
  return null
}

// 차를 가져간다면: 도착 권장 시각과 공연장별 출차 혼잡 구간 (exit_pattern.json 기반)
export function carPlan(sessions, exitPattern) {
  const big = sessions.filter((s) => (s.seats ?? 0) >= 2000)
  if (!big.length || !exitPattern) return null
  const firstStart = big.map((s) => s.start).sort()[0]
  const { entryPeakMin, entryRiseMin } = exitPattern.summary
  const exits = big
    .filter((s) => s.end)
    .map((s) => {
      const g = exitPattern.exitByHall[hallGroup(s.hall)]
      if (!g) return null
      return {
        hall: s.hall,
        name: s.name,
        end: s.end,
        endEstimated: s.endEstimated,
        busyFrom: addMinutes(s.end, g.busyFromMin),
        busyTo: addMinutes(s.end, g.busyToMin),
        clear: addMinutes(s.end, g.clearMin),
        days: g.days,
      }
    })
    .filter(Boolean)
  return {
    firstStart,
    rushFrom: addMinutes(firstStart, entryRiseMin), // 입차가 같은 날 공연 7~8시간 전의 2배를 넘기 시작
    arriveBy: addMinutes(firstStart, -120), // 입차 최고조(시작 2시간~1시간 전) 전에 도착
    entryPeakMin,
    exits,
  }
}

// 특정 날짜의 예측 묶음
export function forecastFor(iso, patterns, shows) {
  const sessions = shows.sessions.filter((s) => s.date === iso)
  const dayType = dayTypeOf(iso)
  const scale = scaleOf(sessions, patterns)
  const profile = patterns.profiles[`${dayType}_${scale.key}`]
  // 표본이 적어 요일 구분 없이 합친 유형은 이름에 밝힌다
  const typeLabel = `${profile.merged ? '평일·주말 합침' : patterns.dayTypes[dayType]}·${scale.label}`
  const hourly = profile.mean.map((v, h) => ({ hour: h, count: v, level: levelOf(v, patterns.levels) }))

  // 관람객에게 중요한 시간대: 첫 공연 3시간 전 ~ 마지막 종료 1시간 후 (공연 없으면 12~22시)
  const toHour = (t) => Number(t.split(':')[0])
  const big = sessions.filter((s) => (s.seats ?? 0) >= 2000)
  const focusSessions = big.length ? big : sessions
  const focus = focusSessions.length
    ? {
        from: Math.max(0, Math.min(...focusSessions.map((s) => toHour(s.start))) - 3),
        to: Math.min(23, Math.max(...focusSessions.map((s) => toHour(s.end ?? s.start) + (s.end ? 0 : 2))) + 1),
      }
    : { from: 12, to: 22 }
  const peak = hourly
    .filter((d) => d.hour >= focus.from && d.hour <= focus.to)
    .reduce((a, b) => (b.count > a.count ? b : a))
  return { iso, dayType, dayTypeLabel: patterns.dayTypes[dayType], typeLabel, scale, sessions, profile, hourly, focus, peak }
}
