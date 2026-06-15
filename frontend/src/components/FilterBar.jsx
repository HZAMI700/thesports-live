function updateFilter(filters, setFilters, key, value) {
  setFilters({ ...filters, [key]: value })
}

export function FilterBar({ filters, setFilters, onSearch, onClear }) {
  return (
    <form className="filters" onSubmit={onSearch} aria-label="Match search and filters">
      <label className="filter-field">
        <span className="filter-label">Search</span>
        <input
          aria-label="Search team or competition"
          placeholder="Search team or competition"
          value={filters.q}
          onChange={(e) => updateFilter(filters, setFilters, 'q', e.target.value)}
        />
      </label>

      <label className="filter-field">
        <span className="filter-label">Sport</span>
        <input
          aria-label="Filter by sport"
          placeholder="Football"
          value={filters.sport}
          onChange={(e) => updateFilter(filters, setFilters, 'sport', e.target.value)}
        />
      </label>

      <label className="filter-field">
        <span className="filter-label">Competition</span>
        <input
          aria-label="Filter by competition"
          placeholder="FIFA World Cup"
          value={filters.competition}
          onChange={(e) => updateFilter(filters, setFilters, 'competition', e.target.value)}
        />
      </label>

      <label className="filter-field">
        <span className="filter-label">Team</span>
        <input
          aria-label="Filter by team"
          placeholder="Tunisia"
          value={filters.team}
          onChange={(e) => updateFilter(filters, setFilters, 'team', e.target.value)}
        />
      </label>

      <label className="filter-field">
        <span className="filter-label">Date</span>
        <input
          aria-label="Filter by date"
          type="date"
          value={filters.date}
          onChange={(e) => updateFilter(filters, setFilters, 'date', e.target.value)}
        />
      </label>

      <div className="filter-actions">
        <button type="submit">Search feed</button>
        <button type="button" className="secondary-action" onClick={onClear}>Clear</button>
      </div>
    </form>
  )
}
