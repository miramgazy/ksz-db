const STORAGE_KEY = 'ksz_tech_access_cache'

export const PARTNERS_PORTAL_URL = 'https://pp.iiko.ru/ru/cabinet/clients.html'

const readStore = () => {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)
    if (!raw) return {}
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch (e) {
    return {}
  }
}

const writeStore = (map) => {
  try {
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(map))
  } catch (e) {
    // Ignore storage quota / privacy mode errors
  }
}

/**
 * Returns temporarily cached technical access credentials for a company in this browser session.
 * Never persisted to the database.
 */
export const getTechAccessCredentials = (companyId) => {
  if (!companyId) return null
  const store = readStore()
  const entry = store[String(companyId)]
  if (!entry || (!entry.login && !entry.password)) return null
  return {
    login: entry.login || '',
    password: entry.password || '',
    savedAt: entry.savedAt || null,
  }
}

export const saveTechAccessCredentials = (companyId, { login, password }) => {
  if (!companyId) return
  const store = readStore()
  store[String(companyId)] = {
    login: (login || '').trim(),
    password: password || '',
    savedAt: new Date().toISOString(),
  }
  writeStore(store)
}

export const clearTechAccessCredentials = (companyId) => {
  if (!companyId) return
  const store = readStore()
  delete store[String(companyId)]
  writeStore(store)
}

/**
 * Builds ClearBat protocol fallback URL for launching BackOffice with given credentials.
 * Matches backend views.py format: ?type=iiko?url=host:port?login=user?password=pass
 */
export const buildClearbatUrl = ({ server, port = '443', login = '', password = '' }) => {
  const srv = (server || '').trim()
  if (!srv) return ''
  const p = (port || '443').toString().trim()
  const rawParams = `?type=iiko?url=${srv}:${p}?login=${login}?password=${password}`
  const encoded = btoa(unescape(encodeURIComponent(rawParams)))
  return `clearbat:/${encoded}?encode=full`
}

/**
 * Builds ClearBat protocol fallback URL for updating license with given credentials.
 * Matches backend views.py format: clearbat:/type=license?url=host:port?login=user?password=pass
 */
export const buildLicenseUrl = ({ server, port = '443', login = '', password = '' }) => {
  const srv = (server || '').trim()
  if (!srv) return ''
  const p = (port || '443').toString().trim()
  return `clearbat:/type=license?url=${srv}:${p}?login=${login}?password=${password}`
}
