import { MapContainer, TileLayer, Marker } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

// 지도: 북2·동2·남2문(서로 연결된 중앙 주차장의 출입문) 위에
// "공연이 끝난 뒤 2시간 동안 이 출구로 나간 차의 비율"을 말풍선으로 표시한다.
// 공연이 없는 날은 평소 저녁(17~22시) 출구 비율을 보여준다.
// 실시간 API는 세 문 합계 1개 숫자만 주기 때문에, 문별 '실시간' 대수는 알 수 없다.

// 좌표: 북2문·남2문은 OpenStreetMap, 동2문은 OSM에 없어 네이버지도 '올림픽공원동2문주차장'
// (올림픽공원역 9호선 출입구 바로 서쪽) 위치를 보고 맞춤
const GATES = [
  { key: '북2문', lat: 37.52395, lng: 127.12795 },
  { key: '동2문', lat: 37.5171, lng: 127.1296 },
  { key: '남2문', lat: 37.51449, lng: 127.12197 },
]
const CENTER = [37.5192, 127.1255]

function bubble(gate, share, isLowest) {
  const pct = share != null ? `${Math.round(share * 100)}%` : '–'
  return L.divIcon({
    className: '', // Leaflet 기본 흰 사각형 스타일 제거
    html: `<div class="gate-bubble ${isLowest ? 'gate-low' : ''}">
             <span class="gb-name">${gate}</span>
             <span class="gb-pct">${pct}</span>
             ${isLowest ? '<span class="gb-tag">덜 붐빔</span>' : ''}
           </div>`,
    iconSize: null,
    iconAnchor: [0, 0],
  })
}

export default function ParkingMap({ exitGates, hallGroup }) {
  if (!exitGates) return null
  const data = hallGroup && exitGates.afterShow[hallGroup]
  const share = data ? data.share : exitGates.normalEvening.share
  // 세 문만 비교해서 가장 적은 곳 표시
  const lowest = GATES.reduce((a, b) => ((share[b.key] ?? 1) < (share[a.key] ?? 1) ? b : a)).key

  return (
    <div className="parking-map">
      <p className="pm-title">
        {data
          ? `공연이 끝난 뒤 2시간, 출구별로 나간 차 비율`
          : '평소 저녁(17~22시) 출구별로 나간 차 비율'}
      </p>
      <div className="map-wrap">
        <MapContainer center={CENTER} zoom={15} scrollWheelZoom={false} className="map map-sm">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {GATES.map((g) => (
            <Marker key={g.key} position={[g.lat, g.lng]} icon={bubble(g.key, share[g.key], g.key === lowest)} />
          ))}
        </MapContainer>
      </div>
      <p className="muted small">
        {data
          ? `2025년 ${hallGroup} 공연날 ${data.days}일, 공연 종료 후 출차 ${data.cars.toLocaleString()}대 기준. `
          : '2025년 공연 없는 날 기준. '}
        북2·동2·남2문은 하나로 이어진 주차장의 출입문이라 어느 문으로든 나갈 수 있어요. 비율이 낮은 출구가 상대적으로 덜
        붐빕니다.
      </p>
    </div>
  )
}
