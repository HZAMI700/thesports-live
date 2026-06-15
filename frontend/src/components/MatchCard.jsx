function formatKickoff(value) {
  return value ? new Date(value).toLocaleString() : 'Kickoff TBD'
}

export function MatchCard({ match }) {
  return (
    <article className="match-card">
      <div className="competition-row">
        <div>
          <span className="competition-chip">{match.sport}</span>
          <p className="competition">{match.competition}</p>
        </div>
        <span className={`status-badge ${match.status}`}>
          {match.status === 'live' ? `LIVE ${match.minute || ''}` : match.status.toUpperCase()}
        </span>
      </div>

      <div className="teams-row">
        <div className="team-block">
          {match.home_logo ? <img src={match.home_logo} alt={`${match.home_team} logo`} className="team-logo" /> : <div className="team-logo placeholder" />}
          <span className="team-name">{match.home_team}</span>
        </div>
        <div className="score-block">
          <div className="score">{match.home_score ?? '-'} <span>:</span> {match.away_score ?? '-'}</div>
          <div className="kickoff">{formatKickoff(match.kickoff_time)}</div>
        </div>
        <div className="team-block align-right">
          {match.away_logo ? <img src={match.away_logo} alt={`${match.away_team} logo`} className="team-logo" /> : <div className="team-logo placeholder" />}
          <span className="team-name">{match.away_team}</span>
        </div>
      </div>

      <div className="card-footer">
        <span className="timestamp">Updated {new Date(match.last_updated).toLocaleTimeString()}</span>
        <a className="source-link" href={match.source_url} target="_blank" rel="noreferrer">Open source page</a>
      </div>
    </article>
  )
}
