import { useEffect, useState } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, useMapEvents } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'

// 기능 3: 공연장 주변 편의시설 지도
// 시설 목록은 public/data/facilities.json 에서 읽는다 (코드 수정 없이 파일만 고치면 됨).
const CATEGORIES = {
  parking: { label: '주차장', color: '#2563eb' },
  store: { label: '편의점', color: '#16a34a' },
  food: { label: '식당', color: '#ea580c' },
  toilet: { label: '화장실', color: '#7c3aed' },
  rest: { label: '쉴 곳', color: '#0891b2' },
}
const PARK_CENTER = [37.5205, 127.1215] // 올림픽공원 대략 중심

// 개발 중에만 보이는 도구: 지도를 클릭하면 그 위치의 좌표를 보여주고 복사한다
function CoordinatePicker({ onPick }) {
  useMapEvents({
    click(e) {
      onPick({ lat: +e.latlng.lat.toFixed(6), lng: +e.latlng.lng.toFixed(6) })
    },
  })
  return null
}

export default function FacilityMap() {
  const [items, setItems] = useState([])
  const [visible, setVisible] = useState(Object.keys(CATEGORIES)) // 켜져 있는 종류
  const [picking, setPicking] = useState(false)
  const [picked, setPicked] = useState(null)

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/facilities.json`)
      .then((res) => res.json())
      .then((data) => setItems(data.items))
      .catch(() => setItems([]))
  }, [])

  function toggle(cat) {
    setVisible((v) => (v.includes(cat) ? v.filter((c) => c !== cat) : [...v, cat]))
  }

  function handlePick(p) {
    setPicked(p)
    const snippet = `{ "name": "", "category": "", "lat": ${p.lat}, "lng": ${p.lng}, "desc": "" },`
    navigator.clipboard?.writeText(snippet).catch(() => {})
  }

  return (
    <section className="card">
      <h2>공연장 주변 편의시설</h2>

      <div className="chips">
        {Object.entries(CATEGORIES).map(([key, c]) => (
          <button
            key={key}
            className={`chip ${visible.includes(key) ? 'on' : ''}`}
            style={{ '--chip': c.color }}
            onClick={() => toggle(key)}
          >
            {c.label}
          </button>
        ))}
      </div>

      <div className="map-wrap">
        <MapContainer center={PARK_CENTER} zoom={16} scrollWheelZoom={false} className="map">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {items
            .filter((it) => visible.includes(it.category))
            .map((it) => (
              <CircleMarker
                key={`${it.name}-${it.lat}-${it.lng}`}
                center={[it.lat, it.lng]}
                radius={9}
                pathOptions={{
                  color: '#fff',
                  weight: 2,
                  fillColor: CATEGORIES[it.category]?.color ?? '#666',
                  fillOpacity: it.example ? 0.45 : 0.95,
                }}
              >
                <Popup>
                  <strong>{it.name}</strong>
                  {it.desc && <div>{it.desc}</div>}
                </Popup>
              </CircleMarker>
            ))}
          {picking && <CoordinatePicker onPick={handlePick} />}
        </MapContainer>
      </div>

      {import.meta.env.DEV && (
        <div className="dev-tool">
          <label>
            <input type="checkbox" checked={picking} onChange={(e) => setPicking(e.target.checked)} /> 좌표 찍기
            (개발용, 배포 화면에는 안 보임)
          </label>
          {picking && (
            <p className="muted">
              {picked
                ? `위도 ${picked.lat}, 경도 ${picked.lng} → facilities.json 형식으로 클립보드에 복사됨`
                : '지도를 클릭하면 그 위치 좌표가 복사됩니다'}
            </p>
          )}
        </div>
      )}
    </section>
  )
}
