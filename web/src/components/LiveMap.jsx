import { MapContainer, TileLayer, Polygon, Marker, CircleMarker, Tooltip } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

// 기능 1 지도: '지금' 주차 상태.
// 실시간 API는 북2·동2·남2문 주차장 '합계' 1개 숫자만 주므로, 문별로 나누지 않고
// 세 문으로 이어진 주차 구역 전체를 지금 상태 색으로 칠하고 말풍선 하나로 보여준다.

export const GATES = [
  { key: '북2문', lat: 37.52275, lng: 127.12745 },
  { key: '동2문', lat: 37.5171, lng: 127.1296 },
  { key: '남2문', lat: 37.51449, lng: 127.12197 },
]
// 북2·동2·남2문 주차장(P1~P7, P11)이 있는 공원 동쪽·남쪽 구역 (대략)
const AREA = [
  [37.5232, 127.1268],
  [37.5222, 127.1292],
  [37.5172, 127.1303],
  [37.5137, 127.1253],
  [37.5141, 127.1210],
  [37.5168, 127.1222],
  [37.5205, 127.1248],
]
const BOUNDS = [
  [37.5135, 127.1205],
  [37.5235, 127.1305],
]
const COLORS = { free: '#0aac23', normal: '#fbb315', busy: '#f18a59', jam: '#dc3c3d' }

export default function LiveMap({ count, capacity, level }) {
  if (count == null || !level) return null
  const color = COLORS[level.key]
  const pct = Math.round((count / capacity) * 100)
  const icon = L.divIcon({
    className: '',
    html: `<div class="gate-bubble live-bubble" style="border-color:${color}">
             <span class="gb-name">북2·동2·남2문 주차장</span>
             <span class="gb-pct">${count.toLocaleString()} <small>/ ${capacity.toLocaleString()}대</small></span>
             <span class="gb-tag" style="background:${color}">${pct}% · ${level.label}</span>
           </div>`,
    iconSize: null,
    iconAnchor: [0, 0],
  })

  return (
    <div className="parking-map">
      <div className="map-wrap">
        <MapContainer
          bounds={BOUNDS}
          boundsOptions={{ paddingTopLeft: [10, 40], paddingBottomRight: [10, 10] }}
          scrollWheelZoom={false}
          className="map map-sm"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Polygon positions={AREA} pathOptions={{ color, weight: 2, fillColor: color, fillOpacity: 0.28 }} />
          {GATES.map((g) => (
            <CircleMarker
              key={g.key}
              center={[g.lat, g.lng]}
              radius={6}
              pathOptions={{ color: '#fff', weight: 2, fillColor: '#1c1f24', fillOpacity: 1 }}
            >
              <Tooltip permanent direction="right" offset={[6, 0]} className="gate-label">
                {g.key}
              </Tooltip>
            </CircleMarker>
          ))}
          <Marker position={[37.5196, 127.1262]} icon={icon} />
        </MapContainer>
      </div>
      <p className="muted small">
        세 문은 공원 안 도로로 이어진 주차장들(P1~P7)의 출입문이에요. 실시간 정보는 세 문 합계만 제공되어 구역 전체를
        지금 상태 색으로 표시합니다. 칠한 구역은 대략적인 위치예요.
      </p>
    </div>
  )
}
