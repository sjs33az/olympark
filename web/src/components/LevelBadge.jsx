// 혼잡 단계 표시. 색만으로 뜻을 전하지 않도록 아이콘 + 글자를 함께 쓴다.
export default function LevelBadge({ level, size = 'md' }) {
  if (!level) return null
  return (
    <span className={`level level-${level.key} level-${size}`}>
      <span aria-hidden="true">{level.icon}</span> {level.label}
    </span>
  )
}
