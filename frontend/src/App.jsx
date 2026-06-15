import { useEffect, useMemo, useState } from 'react'
import { fetchDashboard, fetchMatches } from './api'
import { MatchCard } from './components/MatchCard'
import { SkeletonGrid } from './components/SkeletonGrid'
import { FilterBar } from './components/FilterBar'

const tabs = [
  { key: 'live', label: 'Live', refreshMs: 30000 },
  { key: 'upcoming', label: 'Fixtures', refreshMs: 60000 },
  { key: 'results', label: 'Results', refreshMs: 60000 },
]

const defaultDashboard = {
  live: { matches: [], count: 0, source: '' },
  upcoming: { matches: [], count: 0, source: '' },
  results: { matches: [], count: 0, source: '' },
}

const defaultData = { matches: [], last_updated: null, count: 0, source: '' }
const defaultFilters = { q: '', sport: '', competition: '', team: '', date: '' }
const quickFilters = [
  { label: 'Football', patch: { sport: 'football' } },
  { label: 'World Cup', patch: { competition: 'FIFA World Cup' } },
  { label: 'Tunisia', patch: { team: 'Tunisia' } },
  { label: 'Finished', patch: {}, tab: 'results' },
]

function formatLastUpdated(payload) {
  return payload?.last_updated ? new Date(payload.last_updated).toLocaleString() : 'n/a'
}

function formatHotTime(value) {
  return value ? new Date(value).toLocaleString([], { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : 'TBD'
}

function heroHeadline(match) {
  if (!match) return 'Live sports coverage, fixtures, and results updated by your own backend.'
  return `${match.home_team} vs ${match.away_team}: live scores, fixtures, and results in one fast match hub`
}

function heroSummary(match) {
  if (!match) return 'Public match metadata is cached and refreshed by your backend so the frontend never scrapes the source directly.'
  return `${match.competition} coverage is featured first, with live state, kickoff timing, team logos, and score updates pulled from public source-backed metadata only.`
}

function pickFeatured(dashboard) {
  return dashboard.live.matches[0] || dashboard.upcoming.matches[0] || dashboard.results.matches[0] || null
}

function buildLeagues(dashboard) {
  const source = [...dashboard.live.matches, ...dashboard.upcoming.matches, ...dashboard.results.matches]
  const byLeague = new Map()

  for (const match of source) {
    const key = `${match.sport}::${match.competition}`
    if (!byLeague.has(key)) {
      byLeague.set(key, {
        key,
        sport: match.sport,
        competition: match.competition,
        count: 0,
        sample: match,
      })
    }

    const entry = byLeague.get(key)
    entry.count += 1
    if (!entry.sample?.kickoff_time || (match.kickoff_time && new Date(match.kickoff_time) < new Date(entry.sample.kickoff_time))) {
      entry.sample = match
    }
  }

  return Array.from(byLeague.values()).slice(0, 6)
}

export default function App() {
  const [activeTab, setActiveTab] = useState('live')
  const [filters, setFilters] = useState(defaultFilters)
  const [dashboard, setDashboard] = useState(defaultDashboard)
  const [currentData, setCurrentData] = useState(defaultData)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const currentTab = useMemo(() => tabs.find((tab) => tab.key === activeTab), [activeTab])
  const hasFilters = useMemo(() => Object.values(filters).some(Boolean), [filters])
  const featuredMatch = useMemo(() => pickFeatured(dashboard), [dashboard])
  const hotMatches = useMemo(() => dashboard.upcoming.matches.slice(0, 5), [dashboard])
  const leagues = useMemo(() => buildLeagues(dashboard), [dashboard])
  const liveCards = useMemo(() => dashboard.live.matches.slice(0, 6), [dashboard])
  const resultCards = useMemo(() => dashboard.results.matches.slice(0, 6), [dashboard])
  const liveAnnouncement = useMemo(() => {
    if (loading) return 'Refreshing sports feed from your backend.'
    return `${currentData.count} ${activeTab} matches loaded from ${currentData.source || 'cache'}. Last updated ${formatLastUpdated(currentData)}.`
  }, [activeTab, currentData, loading])

  async function loadWebsite() {
    setLoading(true)
    setError('')

    try {
      const board = await fetchDashboard()
      setDashboard(board)
      if (hasFilters) {
        const searchPayload = await fetchMatches('search', filters)
        setCurrentData(searchPayload)
      } else {
        setCurrentData(board[activeTab] || defaultData)
      }
    } catch (err) {
      setError(err.message || 'Unable to load sports data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!hasFilters) setCurrentData(dashboard[activeTab] || defaultData)
  }, [activeTab, dashboard, hasFilters])

  useEffect(() => {
    loadWebsite()
    const interval = setInterval(loadWebsite, currentTab.refreshMs)
    return () => clearInterval(interval)
  }, [activeTab, hasFilters, filters.date, filters.team, filters.competition, filters.sport, filters.q])

  function handleSearch(event) {
    event.preventDefault()
    loadWebsite()
  }

  function clearFilters() {
    setFilters(defaultFilters)
  }

  function applyQuickFilter(entry) {
    setActiveTab(entry.tab || 'upcoming')
    setFilters({ ...defaultFilters, ...entry.patch })
  }

  return (
    <div className="page-shell">
      <div className="visually-hidden" aria-live="polite" aria-atomic="true">{liveAnnouncement}</div>
      <header className="site-header">
        <div className="brand-block">
          <div className="brand-mark">TS</div>
          <div className="brand-copy">
            <h1>TheSports Live</h1>
          </div>
        </div>

        <nav className="primary-nav" aria-label="Primary navigation">
          <button className="nav-link active">Home</button>
          <button className="nav-link" onClick={() => setActiveTab('live')}>Matches</button>
          <button className="nav-link" onClick={() => setFilters({ ...defaultFilters })}>News</button>
          <button className="nav-link" onClick={() => setActiveTab('upcoming')}>Leagues</button>
          <button className="nav-link" onClick={() => setFilters({ ...defaultFilters, competition: 'FIFA World Cup' })}>World Cup</button>
          <button className="nav-link" onClick={() => document.getElementById('search-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>Explore</button>
        </nav>

        <div className="lang-pill">ENGLISH</div>
      </header>

      <main className="page-main">
        <section className="hero-stage">
          <div className="design-system-banner">
            <div>
              <span className="eyebrow">UI UX Pro Max applied</span>
              <strong>Real-Time / Operations Landing + Vibrant Block-Based dashboard system</strong>
            </div>
            <span className="banner-meta">Fira typography · high-contrast status colors · keyboard-first filters</span>
          </div>
          <div className="hero-copy-panel">
            <div className="hero-copy-inner">
              <p className="hero-kicker">Featured coverage</p>
              <h2>{heroHeadline(featuredMatch)}</h2>
              <p className="hero-description">{heroSummary(featuredMatch)}</p>
              <div className="hero-actions">
                <button className="watch-button" onClick={() => setActiveTab('live')}>Watch match hub →</button>
              </div>
            </div>
            <button className="hero-arrow left" type="button" aria-label="Previous feature">‹</button>
          </div>

          <div className="hero-visual-panel">
            <button className="hero-arrow right" type="button" aria-label="Next feature">›</button>
            {featuredMatch ? (
              <div className="hero-visual-content">
                <div className="hero-orb orb-a" />
                <div className="hero-orb orb-b" />
                <div className="hero-team-stack">
                  <div className="hero-team-logo-wrap">
                    {featuredMatch.home_logo ? <img src={featuredMatch.home_logo} alt={`${featuredMatch.home_team} logo`} className="hero-team-logo" /> : <div className="hero-team-logo placeholder" />}
                  </div>
                  <div className="hero-score-core">
                    <span className={`status-badge ${featuredMatch.status}`}>{featuredMatch.status}</span>
                    <strong>{featuredMatch.home_score ?? 0} : {featuredMatch.away_score ?? 0}</strong>
                    <span>{featuredMatch.competition}</span>
                  </div>
                  <div className="hero-team-logo-wrap">
                    {featuredMatch.away_logo ? <img src={featuredMatch.away_logo} alt={`${featuredMatch.away_team} logo`} className="hero-team-logo" /> : <div className="hero-team-logo placeholder" />}
                  </div>
                </div>
                <div className="hero-team-names">
                  <span>{featuredMatch.home_team}</span>
                  <span>{featuredMatch.away_team}</span>
                </div>
                <div className="hero-dots" aria-hidden="true">
                  <span className="active" />
                  <span />
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            ) : null}
          </div>
        </section>

        <section className="section-rail">
          <div className="rail-head">
            <h3>Hot Matches & Upcoming</h3>
            <button className="more-link" onClick={() => setActiveTab('upcoming')}>More ›</button>
          </div>
          <div className="hot-row">
            {hotMatches.map((match) => (
              <button key={match.id} className="hot-card" onClick={() => setFilters({ ...defaultFilters, team: match.home_team })}>
                <div className="hot-card-top">
                  <span className="time-pill">{formatHotTime(match.kickoff_time)}</span>
                  <span className="league-pill">{match.competition}</span>
                </div>
                <div className="hot-card-body">
                  <div className="hot-team">
                    {match.home_logo ? <img src={match.home_logo} alt={`${match.home_team} logo`} className="hot-logo" /> : <div className="hot-logo placeholder" />}
                    <span>{match.home_team}</span>
                  </div>
                  <strong className="hot-vs">VS</strong>
                  <div className="hot-team align-right">
                    {match.away_logo ? <img src={match.away_logo} alt={`${match.away_team} logo`} className="hot-logo" /> : <div className="hot-logo placeholder" />}
                    <span>{match.away_team}</span>
                  </div>
                </div>
              </button>
            ))}
            {!hotMatches.length && !loading ? <div className="empty-state rail-empty">No upcoming matches available.</div> : null}
          </div>
          <div className="quick-filter-bar" aria-label="Quick sports filters">
            {quickFilters.map((entry) => (
              <button key={entry.label} type="button" className="quick-filter-chip" onClick={() => applyQuickFilter(entry)}>
                {entry.label}
              </button>
            ))}
          </div>
        </section>

        <section className="content-grid">
          <section className="section-card live-board">
            <div className="rail-head">
              <h3>Live Matches</h3>
              <button className="more-link" onClick={() => setActiveTab('live')}>More ›</button>
            </div>
            {loading ? <SkeletonGrid /> : null}
            {error ? <div className="error-state">{error}</div> : null}
            {!loading && !error ? (
              <div className="cards-grid compact-grid">
                {liveCards.map((match) => <MatchCard key={match.id} match={match} />)}
                {!liveCards.length ? <div className="empty-state">No live matches currently available from the public source.</div> : null}
              </div>
            ) : null}
          </section>

          <aside className="side-stack">
            <section className="section-card leagues-board">
              <div className="rail-head">
                <h3>Leagues</h3>
                <button className="more-link" onClick={() => setActiveTab('upcoming')}>More ›</button>
              </div>
              <div className="league-list">
                {leagues.map((league) => (
                  <button
                    key={league.key}
                    className="league-row"
                    onClick={() => setFilters({ ...defaultFilters, competition: league.competition, sport: league.sport })}
                  >
                    <div>
                      <strong>{league.competition}</strong>
                      <span>{league.sport}</span>
                    </div>
                    <div className="league-row-meta">
                      <span>{league.count} matches</span>
                      <span>{league.sample ? `${league.sample.home_team} vs ${league.sample.away_team}` : 'n/a'}</span>
                    </div>
                  </button>
                ))}
              </div>
            </section>

            <section className="section-card stats-board">
              <div className="rail-head">
                <h3>Backend refresh</h3>
              </div>
              <div className="stats-list">
                <div className="stat-row"><span>Live</span><strong>{dashboard.live.count}</strong></div>
                <div className="stat-row"><span>Upcoming</span><strong>{dashboard.upcoming.count}</strong></div>
                <div className="stat-row"><span>Results</span><strong>{dashboard.results.count}</strong></div>
                <div className="stat-row"><span>Source</span><strong>{currentData.source || 'n/a'}</strong></div>
                <div className="stat-row"><span>Updated</span><strong>{formatLastUpdated(currentData)}</strong></div>
              </div>
            </section>
          </aside>
        </section>

        <section className="content-grid lower-grid">
          <section className="section-card">
            <div className="rail-head">
              <h3>Results</h3>
              <button className="more-link" onClick={() => setActiveTab('results')}>More ›</button>
            </div>
            {!loading && !error ? (
              <div className="cards-grid compact-grid">
                {resultCards.map((match) => <MatchCard key={match.id} match={match} />)}
                {!resultCards.length ? <div className="empty-state">No recent results available.</div> : null}
              </div>
            ) : null}
          </section>

          <section className="section-card" id="search-panel">
            <div className="rail-head search-head">
              <h3>Search all live scraped match data</h3>
              <nav className="tab-row" aria-label="Match categories">
                {tabs.map((tab) => (
                  <button
                    key={tab.key}
                    className={tab.key === activeTab ? 'tab-pill active' : 'tab-pill'}
                    onClick={() => setActiveTab(tab.key)}
                    aria-pressed={tab.key === activeTab}
                  >
                    {tab.label}
                  </button>
                ))}
              </nav>
            </div>
            <FilterBar filters={filters} setFilters={setFilters} onSearch={handleSearch} onClear={clearFilters} />
            <div className="search-meta">
              <span>{currentData.count} matches</span>
              <span>Backend-only refresh</span>
              <span>{formatLastUpdated(currentData)}</span>
            </div>
            {!loading && !error ? (
              <div className="cards-grid compact-grid search-results-grid">
                {currentData.matches.map((match) => <MatchCard key={match.id} match={match} />)}
                {!currentData.matches.length ? <div className="empty-state">No matches found for the current filters.</div> : null}
              </div>
            ) : null}
          </section>
        </section>
      </main>
    </div>
  )
}
