import { MapContainer, TileLayer, Marker } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { GATES } from './LiveMap.jsx'

// 출구 지도 ("차를 가져간다면 → 출차" 안에 표시)
// 2025년 같은 공연장 공연날, 공연이 끝난 뒤 2시간 동안 각 출구로 나간 차의 비율을 말풍선으로 보여준다.
// 좌표: 북2문·남2문은 OpenStreetMap, 동2문은 OSM에 없어 네이버지도 '동2문주차장' 위치로 맞춤.
// 북2문은 강동대로 쪽 정문 대신 네이버지도의 '북2문' 주차장(P) 쪽으로 조금 당김.

// 세 문이 모두 보이도록 범위로 맞춘다. 말풍선이 표시 지점 위로 올라가므로 위쪽 여백을 크게
const BOUNDS = [
  [37.5138, 127.1212],
  [37.5235, 127.1305],
]
const BOUNDS_OPTIONS = { paddingTopLeft: [20, 80], paddingBottomRight: [20, 10] }

function bubble(gate, share, isLowest) {
  const pct = share != null ? `${Math.round(share * 100)}%` : '–'
  return L.divIcon({
    className: '', // Leaflet 기본 흰 사각형 스타일 제거
    html: `<div class="gate-bubble ${isLowest ? 'gate-low' : ''}">
             <span class="gb-name">${gate}</span>
             <span class="gb-pct">${pct}</span>
             ${isLowest ? '<span class="gb-tag">비율 최저</span>' : ''}
           </div>`,
    iconSize: null,
    iconAnchor: [0, 0],
  })
}

export function lowestGate(share) {
  return GATES.reduce((a, b) => ((share[b.key] ?? 1) < (share[a.key] ?? 1) ? b : a)).key
}

export default function ParkingMap({ share, caption }) {
  if (!share) return null
  const lowest = lowestGate(share)
  return (
    <div className="parking-map">
      <div className="map-wrap">
        <MapContainer bounds={BOUNDS} boundsOptions={BOUNDS_OPTIONS} scrollWheelZoom={false} className="map map-sm">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {GATES.map((g) => (
            <Marker key={g.key} position={[g.lat, g.lng]} icon={bubble(g.key, share[g.key], g.key === lowest)} />
          ))}
        </MapContainer>
      </div>
      {caption && <p className="muted small">{caption}</p>}
    </div>
  )
}
