export function SkeletonGrid() {
  return (
    <div className="grid">
      {Array.from({ length: 6 }).map((_, index) => (
        <div className="match-card skeleton" key={index}>
          <div className="skeleton-line short" />
          <div className="skeleton-line" />
          <div className="skeleton-line" />
          <div className="skeleton-line short" />
        </div>
      ))}
    </div>
  )
}
