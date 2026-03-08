import api from './api'

export interface CropAllocation {
  crop_id: string
  crop_name: string
  area_hectares: number
}

export interface ScenarioCreate {
  village_id: string
  creator_id: string
  name?: string
  description?: string
  season: 'kharif' | 'rabi'
  year: number
  crop_allocations: CropAllocation[]
}

export interface Scenario {
  id: string
  village_id: string
  creator_id: string
  name?: string
  description?: string
  season: string
  year: number
  status: string
  projected_village_income_lakhs: number
  water_sustainability_score?: number
  gini_coefficient?: number
  livelihood_impacts?: Record<string, number>
  created_at: string
  updated_at: string
}

export const scenariosService = {
  // Create a new scenario
  create: async (data: ScenarioCreate): Promise<Scenario> => {
    const response = await api.post('/scenarios', data)
    return response.data
  },

  // Get scenario by ID
  get: async (id: string): Promise<Scenario> => {
    const response = await api.get(`/scenarios/${id}`)
    return response.data
  },

  // Update scenario
  update: async (id: string, data: Partial<ScenarioCreate>): Promise<Scenario> => {
    const response = await api.put(`/scenarios/${id}`, data)
    return response.data
  },

  // Simulate scenario
  simulate: async (id: string): Promise<Scenario> => {
    const response = await api.post(`/scenarios/${id}/simulate`)
    return response.data
  },

  // Compare scenarios
  compare: async (scenarioIds: string[]) => {
    const response = await api.post('/scenarios/compare', { scenario_ids: scenarioIds })
    return response.data
  },

  // Delete scenario
  delete: async (id: string): Promise<void> => {
    await api.delete(`/scenarios/${id}`)
  },

  // Submit scenario for approval
  submitForApproval: async (id: string): Promise<Scenario> => {
    const response = await api.post(`/scenarios/${id}/submit`)
    return response.data
  },
}
