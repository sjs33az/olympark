// 기능 2의 일부: 대중교통 안내 (데이터 없이 고정된 내용)
const STATIONS = [
  {
    name: '올림픽공원역',
    lines: ['5호선', '9호선'],
    note: '공원 남동쪽. KSPO DOME·티켓링크 라이브 아레나(핸드볼경기장)·올림픽홀과 가장 가까움',
  },
  { name: '몽촌토성역', lines: ['8호선'], note: '공원 서쪽. 평화의광장·올림픽회관 방면' },
  { name: '한성백제역', lines: ['9호선'], note: '공원 남서쪽. 공연장까지 걸어서 약 20분' },
]

const LINE_COLORS = { '5호선': '#8b50a4', '8호선': '#e6186c', '9호선': '#bdb092' }

export default function TransitGuide() {
  return (
    <div className="transit">
      <h3>대중교통으로 가기</h3>
      <ul>
        {STATIONS.map((s) => (
          <li key={s.name}>
            <strong>{s.name}</strong>
            {s.lines.map((l) => (
              <span key={l} className="line-badge" style={{ background: LINE_COLORS[l] }}>
                {l}
              </span>
            ))}
            <div className="muted">{s.note}</div>
          </li>
        ))}
      </ul>
      <p className="muted">
        세 공연장 모두 올림픽공원역이 가장 가까워서 공연이 끝난 직후에는 이 역이 붐빕니다. 귀가 시간에
        여유를 두세요.
      </p>
    </div>
  )
}
