import axios, { AxiosInstance } from 'axios'

let token: string | null = localStorage.getItem('access_token')

const client: AxiosInstance = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

client.interceptors.request.use((config) => {
  token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const authAPI = {
  signup: (email: string, password: string) =>
    client.post('/auth/signup', { email, password }),
  login: (email: string, password: string) =>
    client.post('/auth/login', { email, password }),
}

export const preferencesAPI = {
  get: () => client.get('/preferences/'),
  update: (data: any) => client.put('/preferences/', data),
}

export const eventsAPI = {
  list: () => client.get('/events/'),
  uploadICS: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return client.post('/events/upload-ics', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  clearAll: () => client.delete('/events/clear-all'),
}

export const windowsAPI = {
  list: () => client.get('/windows/'),
  regenerate: () => client.post('/windows/regenerate', {}),
  clearAll: () => client.delete('/windows/clear-all'),
  clearSelection: (windowId: number) =>
    client.post(`/windows/${windowId}/clear-selection`, {}),
  markSelfPrep: (windowId: number, mealName: string = 'Self-Prepared Meal') =>
    client.post(`/windows/${windowId}/mark-self-prep`, { meal_name: mealName }),
}

export const favoritesAPI = {
  list: () => client.get('/favorites/'),
  clearAll: () => client.delete('/favorites/clear-all'),
}

export const resetAPI = {
  clearCalendar: () => client.delete('/events/clear-all'),
  clearMealPlan: () => client.delete('/windows/clear-all'),
  resetPreferences: () => client.delete('/preferences/reset'),
  clearFavorites: () => client.delete('/favorites/clear-all'),
}

export default client
