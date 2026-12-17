import client from './client'

export const companiesApi = {
  getCompanies(params = {}) {
    return client.get('/companies/', { params })
  },
  get(id) {
    return client.get(`/companies/${id}/`)
  },
  getCompany(id) {
    return client.get(`/companies/${id}/`)
  },
  createCompany(data) {
    return client.post('/companies/', data)
  },
  updateCompany(id, data) {
    return client.patch(`/companies/${id}/`, data)
  },
  deleteCompany(id) {
    return client.delete(`/companies/${id}/`)
  },
  getFilterOptions() {
    return client.get('/companies/filter_options/')
  },
  getChains() {
    return client.get('/companies/chains/')
  },
  getClearbatParams(id) {
    return client.get(`/companies/${id}/clearbat_params/`)
  },
  checkServer(id, params = {}) {
    return client.get(`/companies/${id}/check-server/`, { params })
  },
  getLicenseData(id) {
    return client.get(`/companies/${id}/license-data/`)
  },
  updateLicenseData(id, data) {
    return client.post(`/companies/${id}/license-data/`, data)
  },
  syncVersion(id, data = {}) {
    return client.post(`/companies/${id}/sync-version/`, data)
  },
  exportExcel(params = {}) {
    return client.get('/companies/export-excel/', {
      params,
      responseType: 'blob',
    })
  },
  getServerCheckConfig() {
    return client.get('/companies/server-check-config/')
  },
  updateServerCheckConfig(data) {
    return client.patch('/companies/server-check-config/', data)
  },
  previewServerCheckCount(data) {
    return client.post('/companies/server-check-config/preview-count/', data)
  },
  runServerCheckNow() {
    return client.post('/companies/server-check-config/run-now/')
  },
  getDashboard(params = {}) {
    return client.get('/companies/dashboard/', { params })
  },
}
