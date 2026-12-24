const STORAGE_KEY = 'ksz_tech_access_cache'

export const PARTNERS_PORTAL_URL = 'https://pp.iiko.ru/ru/cabinet/clients.html'
export const PARTNERS_PORTAL_CLIENT_URL_PREFIX = 'https://pp.iiko.ru/ru/cabinet/client-area/index.html?clientId='

/**
 * Extracts numeric/string clientId if the user pastes a full Partners Portal URL,
 * otherwise returns the trimmed ID.
 */
export const extractPartnersPortalId = (raw) => {
  const str = String(raw || '').trim()
  if (!str) return ''
  const match = str.match(/clientId=([0-9A-Za-z_-]+)/i)
  return match ? match[1].trim() : str
}

/**
 * Extracts clean hostname or IP from a pasted URL or server string.
 * Examples:
 *  - "https://doner-king-cc.iiko.it/resto/" -> "doner-king-cc.iiko.it"
 *  - "http://185.12.34.56:8080/resto/service" -> "185.12.34.56"
 *  - "doner-king-cc.iiko.it/resto/" -> "doner-king-cc.iiko.it"
 *  - "192.168.1.10" -> "192.168.1.10"
 */
export const extractServerHost = (raw) => {
  const str = String(raw || '').trim()
  if (!str) return ''

  // Strip protocol (http://, https://, etc.) or leading //
  const withoutProtocol = str
    .replace(/^[a-zA-Z][a-zA-Z0-9+.-]*:\/\//, '')
    .replace(/^\/\//, '')

  // Keep authority part before path/query/hash
  const pathIdx = withoutProtocol.search(/[/?#]/)
  let authority = pathIdx !== -1 ? withoutProtocol.slice(0, pathIdx) : withoutProtocol

  // Strip userinfo (user:pass@host) if present
  if (authority.includes('@')) {
    authority = authority.slice(authority.lastIndexOf('@') + 1)
  }

  // Strip trailing :port for regular hostnames / IPv4
  if (!authority.startsWith('[')) {
    const colonIdx = authority.indexOf(':')
    if (colonIdx !== -1) {
      authority = authority.slice(0, colonIdx)
    }
  }

  return authority.trim()
}

/**
 * Returns direct client card URL on Partners Portal when ppId is present,
 * or falls back to the general clients list URL.
 */
export const getPartnersPortalUrl = (ppId) => {
  const cleanId = extractPartnersPortalId(ppId)
  if (cleanId) {
    return `${PARTNERS_PORTAL_CLIENT_URL_PREFIX}${encodeURIComponent(cleanId)}`
  }
  return PARTNERS_PORTAL_URL
}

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

const resolveCacheKey = (companyOrId) => {
  if (!companyOrId) return ''
  if (typeof companyOrId === 'object') {
    if (companyOrId.id) return String(companyOrId.id)
    const srv = (companyOrId.server_name || '').trim().toLowerCase()
    return srv ? `server:${srv}` : ''
  }
  return String(companyOrId)
}

/**
 * Returns temporarily cached technical access credentials for a company in this browser session.
 * Never persisted to the database.
 */
export const getTechAccessCredentials = (companyOrId) => {
  const key = resolveCacheKey(companyOrId)
  if (!key) return null
  const store = readStore()
  const entry = store[key]
  if (!entry || (!entry.login && !entry.password)) return null
  return {
    login: entry.login || '',
    password: entry.password || '',
    savedAt: entry.savedAt || null,
  }
}

export const saveTechAccessCredentials = (companyOrId, { login, password }) => {
  const key = resolveCacheKey(companyOrId)
  if (!key) return
  const store = readStore()
  store[key] = {
    login: (login || '').trim(),
    password: password || '',
    savedAt: new Date().toISOString(),
  }
  writeStore(store)
}

export const clearTechAccessCredentials = (companyOrId) => {
  const key = resolveCacheKey(companyOrId)
  if (!key) return
  const store = readStore()
  delete store[key]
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
