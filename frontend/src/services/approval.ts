import api from './api'

export interface ApprovalAction {
  notes?: string
  rejection_reason?: string
}

export const approvalService = {
  // Get approval queue
  getQueue: async () => {
    const response = await api.get('/approval/queue')
    return response.data
  },

  // Submit scenario for approval
  submit: async (scenarioId: string) => {
    const response = await api.post(`/approval/${scenarioId}/submit`)
    return response.data
  },

  // Approve scenario
  approve: async (scenarioId: string, data: ApprovalAction) => {
    const response = await api.post(`/approval/${scenarioId}/approve`, data)
    return response.data
  },

  // Reject scenario
  reject: async (scenarioId: string, data: ApprovalAction) => {
    const response = await api.post(`/approval/${scenarioId}/reject`, data)
    return response.data
  },
}
