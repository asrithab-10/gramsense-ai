import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'

interface Scenario {
  id: string
  name: string
  village_id: string
  creator_id: string
  status: string
  season: string
  year: number
  projected_village_income_lakhs: number
  water_sustainability_score: number
  gini_coefficient: number
  total_water_consumption_ml: number
  livelihood_impacts: Record<string, number>
  crop_allocations: Array<{
    crop_name: string
    area_hectares: number
  }>
  explanation_text: string
  top_factors: Array<{
    factor: string
    importance: number
    direction: string
  }>
  created_at: string
  updated_at: string
}

export default function ApprovalQueue() {
  const navigate = useNavigate()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [selectedScenario, setSelectedScenario] = useState<Scenario | null>(null)
  const [loading, setLoading] = useState(true)
  const [processing, setProcessing] = useState(false)
  const [rejectionReason, setRejectionReason] = useState('')
  const [showRejectModal, setShowRejectModal] = useState(false)

  useEffect(() => {
    fetchPendingScenarios()
  }, [])

  const fetchPendingScenarios = async () => {
    try {
      // Get all scenarios and filter for pending_approval status
      const response = await api.get('/scenarios')
      const pending = response.data.filter((s: Scenario) => s.status === 'pending_approval')
      setScenarios(pending)
    } catch (err) {
      console.error('Failed to fetch pending scenarios:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = async (scenarioId: string) => {
    if (!confirm('Are you sure you want to approve this scenario? It will be recommended to the community.')) {
      return
    }

    setProcessing(true)
    try {
      await api.post(`/approval/${scenarioId}/approve`, { notes: '' })
      alert('Scenario approved successfully!')
      // Refresh the list
      await fetchPendingScenarios()
      setSelectedScenario(null)
    } catch (err: any) {
      console.error('Failed to approve scenario:', err)
      alert(err.response?.data?.detail || 'Failed to approve scenario')
    } finally {
      setProcessing(false)
    }
  }

  const handleReject = async () => {
    if (!selectedScenario) return
    
    if (!rejectionReason.trim()) {
      alert('Please provide a reason for rejection')
      return
    }

    setProcessing(true)
    try {
      await api.post(`/approval/${selectedScenario.id}/reject`, {
        rejection_reason: rejectionReason,
        notes: ''
      })
      alert('Scenario rejected')
      // Refresh the list
      await fetchPendingScenarios()
      setSelectedScenario(null)
      setShowRejectModal(false)
      setRejectionReason('')
    } catch (err: any) {
      console.error('Failed to reject scenario:', err)
      alert(err.response?.data?.detail || 'Failed to reject scenario')
    } finally {
      setProcessing(false)
    }
  }

  const openRejectModal = (scenario: Scenario) => {
    setSelectedScenario(scenario)
    setShowRejectModal(true)
  }

  const closeRejectModal = () => {
    setShowRejectModal(false)
    setRejectionReason('')
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <p className="text-gray-500">Loading approval queue...</p>
      </div>
    )
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">Approval Queue</h2>
          <p className="text-gray-600 mt-1">Review and approve scenarios before community recommendation</p>
        </div>
        <button
          onClick={() => navigate('/dashboard')}
          className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
        >
          Back to Dashboard
        </button>
      </div>

      {/* Role Badge */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
        <div className="flex items-center space-x-2">
          <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
          </svg>
          <span className="font-semibold text-blue-900">Panchayat Member / Extension Officer</span>
        </div>
        <p className="text-sm text-blue-800 mt-1">
          You have the authority to review and approve scenarios for community recommendation.
        </p>
      </div>

      {scenarios.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <svg className="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">No Pending Scenarios</h3>
          <p className="text-gray-500">
            There are no scenarios waiting for approval at this time.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {scenarios.map((scenario) => (
            <div key={scenario.id} className="bg-white rounded-lg shadow overflow-hidden">
              {/* Scenario Header */}
              <div className="px-6 py-4 bg-gray-50 border-b flex justify-between items-center">
                <div>
                  <h3 className="text-lg font-semibold text-gray-900">
                    {scenario.name || `Scenario ${scenario.id.slice(0, 8)}`}
                  </h3>
                  <p className="text-sm text-gray-500">
                    {scenario.season} {scenario.year} • Submitted {new Date(scenario.created_at).toLocaleDateString()}
                  </p>
                </div>
                <span className="px-3 py-1 bg-yellow-100 text-yellow-800 rounded-full text-sm font-medium">
                  Pending Approval
                </span>
              </div>

              <div className="p-6">
                {/* Key Metrics */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                  <div className="bg-primary-50 rounded-lg p-4">
                    <div className="text-sm text-primary-700 mb-1">Village Income</div>
                    <div className="text-2xl font-bold text-primary-900">
                      ₹{scenario.projected_village_income_lakhs.toFixed(1)}L
                    </div>
                  </div>
                  <div className="bg-blue-50 rounded-lg p-4">
                    <div className="text-sm text-blue-700 mb-1">Water Sustainability</div>
                    <div className="text-2xl font-bold text-blue-900">
                      {(scenario.water_sustainability_score * 100).toFixed(0)}%
                    </div>
                  </div>
                  <div className="bg-purple-50 rounded-lg p-4">
                    <div className="text-sm text-purple-700 mb-1">Income Equity (Gini)</div>
                    <div className="text-2xl font-bold text-purple-900">
                      {scenario.gini_coefficient.toFixed(3)}
                    </div>
                  </div>
                  <div className="bg-gray-50 rounded-lg p-4">
                    <div className="text-sm text-gray-700 mb-1">Water Usage</div>
                    <div className="text-2xl font-bold text-gray-900">
                      {scenario.total_water_consumption_ml.toFixed(1)}ML
                    </div>
                  </div>
                </div>

                {/* Livelihood Impacts */}
                <div className="mb-6">
                  <h4 className="font-semibold text-gray-900 mb-3">Livelihood Impacts by Category</h4>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {Object.entries(scenario.livelihood_impacts || {}).map(([category, impact]) => {
                      const impactNum = impact as number
                      const bgColor = impactNum > 0 ? 'bg-green-50' : impactNum < 0 ? 'bg-red-50' : 'bg-gray-50'
                      const textColor = impactNum > 0 ? 'text-green-900' : impactNum < 0 ? 'text-red-900' : 'text-gray-900'
                      
                      return (
                        <div key={category} className={`${bgColor} rounded-lg p-4 border-2 ${
                          impactNum < -20 ? 'border-red-300' : 'border-transparent'
                        }`}>
                          <div className="text-sm text-gray-700 mb-1 capitalize">
                            {category.replace('_', ' ')}
                          </div>
                          <div className={`text-xl font-bold ${textColor} flex items-center`}>
                            {impactNum > 0 ? '+' : ''}{impactNum.toFixed(1)}%
                            {impactNum < -20 && (
                              <svg className="w-5 h-5 text-red-600 ml-2" fill="currentColor" viewBox="0 0 20 20">
                                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                              </svg>
                            )}
                          </div>
                          {impactNum < -20 && (
                            <div className="text-xs text-red-700 mt-1">
                              ⚠️ Significant decline
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>

                {/* Crop Allocations */}
                <div className="mb-6">
                  <h4 className="font-semibold text-gray-900 mb-3">Crop Allocations</h4>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {scenario.crop_allocations?.map((allocation, idx) => (
                      <div key={idx} className="bg-gray-50 rounded-lg p-3">
                        <div className="text-sm text-gray-600 capitalize">{allocation.crop_name}</div>
                        <div className="text-lg font-semibold text-gray-900">
                          {allocation.area_hectares.toFixed(1)} ha
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* AI Explanation */}
                {scenario.explanation_text && (
                  <div className="mb-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
                    <h4 className="font-semibold text-blue-900 mb-2">AI Explanation</h4>
                    <p className="text-blue-800 text-sm">{scenario.explanation_text}</p>
                    {scenario.top_factors && scenario.top_factors.length > 0 && (
                      <div className="mt-3 space-y-2">
                        {scenario.top_factors.map((factor, idx) => (
                          <div key={idx} className="flex items-center space-x-2">
                            <div className="flex-1 bg-white rounded-full h-2">
                              <div
                                className={`h-2 rounded-full ${
                                  factor.direction === 'positive' ? 'bg-green-500' : 'bg-red-500'
                                }`}
                                style={{ width: `${Math.min(100, factor.importance)}%` }}
                              ></div>
                            </div>
                            <span className="text-xs text-blue-900 font-medium w-32 text-right">
                              {factor.factor}: {factor.importance}%
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Approval Checklist */}
                <div className="mb-6 bg-gray-50 rounded-lg p-4">
                  <h4 className="font-semibold text-gray-900 mb-3">Approval Checklist</h4>
                  <div className="space-y-2">
                    <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                      <input type="checkbox" className="w-4 h-4 text-primary-600" />
                      <span>Reviewed all predicted outcomes and confidence scores</span>
                    </label>
                    <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                      <input type="checkbox" className="w-4 h-4 text-primary-600" />
                      <span>No household category experiences &gt; 30% income decline</span>
                    </label>
                    <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                      <input type="checkbox" className="w-4 h-4 text-primary-600" />
                      <span>Water sustainability is acceptable for village conditions</span>
                    </label>
                    <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                      <input type="checkbox" className="w-4 h-4 text-primary-600" />
                      <span>Scenario aligns with community equity goals</span>
                    </label>
                    <label className="flex items-center space-x-2 text-sm text-gray-700 cursor-pointer">
                      <input type="checkbox" className="w-4 h-4 text-primary-600" />
                      <span>Considered local context and recent conditions</span>
                    </label>
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex justify-between items-center">
                  <button
                    onClick={() => navigate(`/scenarios/${scenario.id}/results`)}
                    className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
                  >
                    View Full Details
                  </button>
                  <div className="flex space-x-3">
                    <button
                      onClick={() => openRejectModal(scenario)}
                      disabled={processing}
                      className="px-6 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium"
                    >
                      Reject
                    </button>
                    <button
                      onClick={() => handleApprove(scenario.id)}
                      disabled={processing}
                      className="px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium"
                    >
                      {processing ? 'Processing...' : 'Approve for Community'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Rejection Modal */}
      {showRejectModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Reject Scenario</h3>
            <p className="text-sm text-gray-600 mb-4">
              Please provide a reason for rejecting this scenario. This will help the creator understand what needs to be improved.
            </p>
            <textarea
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              placeholder="Enter rejection reason..."
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 mb-4"
              rows={4}
              required
            />
            <div className="flex justify-end space-x-3">
              <button
                onClick={closeRejectModal}
                disabled={processing}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                onClick={handleReject}
                disabled={processing || !rejectionReason.trim()}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:bg-gray-300 disabled:cursor-not-allowed"
              >
                {processing ? 'Rejecting...' : 'Confirm Rejection'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
