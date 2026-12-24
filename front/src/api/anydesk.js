import client from './client'

export const anydeskApi = {
  getAnydeskStations(params = {}) {
    return client.get('/anydesk/', { params })
  },
  createAnydeskStation(data) {
    return client.post('/anydesk/', data)
  },
  updateAnydeskStation(id, data) {
    return client.patch(`/anydesk/${id}/`, data)
  },
  deleteAnydeskStation(id) {
    return client.delete(`/anydesk/${id}/`)
  },
  getDuplicates() {
    return client.get('/anydesk/duplicates/')
  },
  getQuickHistory(params = {}) {
    return client.get('/anydesk/quick-history/', { params })
  },
  saveQuickHistory(data) {
    return client.post('/anydesk/quick-history/', data)
  },
  deleteQuickHistory(id) {
    return client.delete(`/anydesk/quick-history/${id}/`)
  },
}
