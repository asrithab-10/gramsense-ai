import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for adding auth token
api.interceptors.request.use(
  (config) => {
    // Only add trailing slash to collection endpoints (ending with plural nouns)
    // Don't add to detail endpoints (containing IDs) or endpoints that already have trailing slash
    if (config.url && !config.url.endsWith('/')) {
      // Check if URL looks like a collection endpoint (e.g., /scenarios, /villages)
      // vs detail endpoint (e.g., /scenarios/scn_123, /scenarios/scn_123/simulate)
      const urlParts = config.url.split('/')
      const lastPart = urlParts[urlParts.length - 1]
      
      // Add trailing slash only if:
      // 1. Last part is a plural noun (collection endpoint)
      // 2. OR it's an empty string after a slash
      const isCollectionEndpoint = ['scenarios', 'villages', 'users', 'approvals'].includes(lastPart)
      
      if (isCollectionEndpoint) {
        config.url = config.url + '/'
      }
    }
    
    // TODO: Add JWT token from auth context
    // const token = localStorage.getItem('token')
    // if (token) {
    //   config.headers.Authorization = `Bearer ${token}`
    // }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized - redirect to login
      console.error('Unauthorized access')
    }
    return Promise.reject(error)
  }
)

export default api
