import { useState } from 'react'
import { levelOf } from '../lib/forecast.js'

// 시간대별 예상 주차대수 막대 그래프 (SVG 직접 작성, 라이브러리 없음)
const H_FROM = 8
const H_TO = 23
const W = 640
const H = 240
const PAD = { top: 28, right: 12, bottom: 28, left: 44 }

export default function HourlyChart({ hourly, levels, ends = [], nowHour = null, focus = null }) {
  const [hover, setHover] = useState(null)
  const data = hourly.filter((d) => d.hour >= H_FROM && d.hour <= H_TO)
  const maxY = Math.max(levels.p90 * 1.15, ...data.map((d) => d.count ?? 0))
  const innerW = W - PAD.left - PAD.right
  const innerH = H - PAD.top - PAD.bottom
  const slot = innerW / data.length
  const barW = Math.max(6, slot - 6)
  const x = (hour) => PAD.left + (hour - H_FROM) * slot
  const y = (v) => PAD.top + innerH - (v / maxY) * innerH
  const ticks = [0, 1000, 2000, 3000].filter((t) => t <= maxY)
  const lines = [
    { v: levels.p75, label: `혼잡 ${levels.p75.toLocaleString()}대` },
    { v: levels.p90, label: `매우 혼잡 ${levels.p90.toLocaleString()}대` },
  ]
  const hovered = hover != null ? data.find((d) => d.hour === hover) : null

  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="시간대별 예상 주차대수 막대 그래프">
        {/* 관람객에게 중요한 시간대 (공연 전후) */}
        {focus && (
          <g pointerEvents="none">
            <rect
              x={x(Math.max(focus.from, H_FROM))} y={PAD.top}
              width={(Math.min(focus.to, H_TO) - Math.max(focus.from, H_FROM) + 1) * slot} height={innerH}
              className="focus-band"
            />
          </g>
        )}
        {/* 눈금선 */}
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} className="grid" />
            <text x={PAD.left - 6} y={y(t)} className="axis-label" textAnchor="end" dominantBaseline="middle">
              {t.toLocaleString()}
            </text>
          </g>
        ))}
        {/* 막대 */}
        {data.map((d) => {
          const top = y(d.count ?? 0)
          const h = PAD.top + innerH - top
          const r = Math.min(4, barW / 2, h)
          const bx = x(d.hour) + (slot - barW) / 2
          const path = `M${bx},${top + h} V${top + r} Q${bx},${top} ${bx + r},${top} H${bx + barW - r} Q${bx + barW},${top} ${bx + barW},${top + r} V${top + h} Z`
          return (
            <g key={d.hour}>
              <path d={path} className={`bar ${d.hour === nowHour ? 'bar-now' : ''} ${hover === d.hour ? 'bar-hover' : ''}`} />
              {/* 막대보다 큰 마우스 영역 */}
              <rect
                x={x(d.hour)} y={PAD.top} width={slot} height={innerH} fill="transparent"
                onMouseEnter={() => setHover(d.hour)} onMouseLeave={() => setHover(null)}
                onTouchStart={() => setHover(d.hour)}
              />
              {d.hour % 2 === 0 && (
                <text x={x(d.hour) + slot / 2} y={H - 10} className="axis-label" textAnchor="middle">
                  {d.hour}시
                </text>
              )}
            </g>
          )
        })}
        <line x1={PAD.left} x2={W - PAD.right} y1={y(0)} y2={y(0)} className="baseline" />
        {/* 혼잡 기준선 */}
        {lines.map((l) => (
          <g key={l.label} pointerEvents="none">
            <line x1={PAD.left} x2={W - PAD.right} y1={y(l.v)} y2={y(l.v)} className="threshold" />
            {/* 이름표는 왼쪽(아침 시간대는 막대가 낮고, 공연 종료선과도 겹치지 않음) */}
            <text x={PAD.left + 4} y={y(l.v) - 4} className="threshold-label">{l.label}</text>
          </g>
        ))}
        {/* 공연 종료 시각 */}
        {ends.map((e, i) => {
          const [hh, mm] = e.time.split(':').map(Number)
          if (hh < H_FROM || hh > H_TO) return null
          const ex = x(hh) + (mm / 60) * slot
          return (
            <g key={i} pointerEvents="none">
              <line x1={ex} x2={ex} y1={PAD.top - 6 + i * 12} y2={y(0)} className="end-line" />
              <text x={ex - 3} y={PAD.top - 9 + i * 12} className="end-label" textAnchor="end">{e.label} {e.time}</text>
            </g>
          )
        })}
      </svg>
      <p className="chart-tip" aria-live="polite">
        {hovered
          ? `${hovered.hour}시 · 예상 ${hovered.count.toLocaleString()}대 · ${levelOf(hovered.count, levels).label}`
          : '막대에 마우스를 올리거나 눌러 보세요'}
      </p>
    </div>
  )
}
