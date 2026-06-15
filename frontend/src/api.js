const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

async function getJson(url, label) {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`Failed to load ${label}`)
  return response.json()
}

export async function fetchMatches(type, filters = {}) {
  const url = new URL(type === 'search' ? `${API_BASE}/api/matches/search` : `${API_BASE}/api/matches/${type}`)
  Object.entries(filters).forEach(([key, value]) => {
    if (value) url.searchParams.set(key, value)
  })
  return getJson(url, type)
}

export async function fetchDashboard() {
  const [live, upcoming, results] = await Promise.all([
    getJson(`${API_BASE}/api/matches/live`, 'live'),
    getJson(`${API_BASE}/api/matches/upcoming`, 'upcoming'),
    getJson(`${API_BASE}/api/matches/results`, 'results'),
  ])

  return { live, upcoming, results }
}
