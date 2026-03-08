import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'
import { scenariosService } from '../services/scenarios'

interface Scenario {
  id: string
  name: string
  village_id: string
  status: string
  season: string
  year: number
  projected_village_income_lakhs: number
  water_sustainability_score: number
  created_at: string
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [approvedScenarios, setApprovedScenarios] = useState<Scenario[]>([])
  const [loading, setLoading] = useState(true)
  const [deleting, setDeleting] = useState<string | null>(null)

  const fetchScenarios = async () => {
    try {
      const response = await api.get('/scenarios')
      // Separate approved scenarios from user's scenarios
      const approved = response.data.filter((s: Scenario) => s.status === 'approved')
      const userScenarios = response.data.filter((s: Scenario) => s.status !== 'approved')
      
      setApprovedScenarios(approved)
      setScenarios(userScenarios)
    } catch (err) {
      console.error('Failed to fetch scenarios:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchScenarios()
  }, [])

  const handleDelete = async (scenarioId: string, e: React.MouseEvent) => {
    e.stopPropagation() // Prevent navigation when clicking delete
    
    if (!confirm('Are you sure you want to delete this scenario?')) {
      return
    }

    setDeleting(scenarioId)
    try {
      await scenariosService.delete(scenarioId)
      // Refresh the list
      await fetchScenarios()
    } catch (err: any) {
      console.error('Failed to delete scenario:', err)
      alert(err.response?.data?.detail || 'Failed to delete scenario')
    } finally {
      setDeleting(null)
    }
  }

  const draftCount = scenarios.filter(s => s.status === 'draft').length
  const pendingCount = scenarios.filter(s => s.status === 'pending_approval').length

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-3xl font-bold text-gray-900">My Scenarios</h2>
        <p className="text-gray-600">All villages</p>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {/* Water Budget Card */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-700 mb-2">Water Budget</h3>
          <div className="text-3xl font-bold text-blue-600 mb-2">85%</div>
          <p className="text-sm text-gray-500">Available for this season</p>
          <div className="mt-4 bg-gray-200 rounded-full h-2">
            <div className="bg-blue-600 h-2 rounded-full" style={{ width: '85%' }}></div>
          </div>
        </div>

        {/* Scenarios Card */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-700 mb-2">My Scenarios</h3>
          <div className="text-3xl font-bold text-primary-600 mb-2">{scenarios.length}</div>
          <p className="text-sm text-gray-500">Total scenarios</p>
          <div className="mt-4 flex space-x-2">
            {draftCount > 0 && (
              <span className="px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded">
                {draftCount} Draft
              </span>
            )}
            {pendingCount > 0 && (
              <span className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                {pendingCount} Pending
              </span>
            )}
          </div>
        </div>

        {/* Data Quality Card */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-700 mb-2">Data Quality</h3>
          <div className="flex items-center space-x-2 mb-2">
            <div className="w-3 h-3 bg-green-500 rounded-full"></div>
            <span className="text-lg font-semibold text-gray-700">Good</span>
          </div>
          <p className="text-sm text-gray-500">All data sources updated</p>
        </div>
      </div>

      {/* Approved Scenarios Section */}
      {approvedScenarios.length > 0 && (
        <div className="bg-white rounded-lg shadow mb-6">
          <div className="px-6 py-4 border-b bg-green-50">
            <div className="flex items-center space-x-2">
              <svg className="w-5 h-5 text-green-600" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
              <h3 className="text-lg font-semibold text-green-900">Approved Scenarios</h3>
              <span className="px-2 py-1 bg-green-200 text-green-800 text-xs rounded-full font-medium">
                {approvedScenarios.length} Recommended
              </span>
            </div>
            <p className="text-sm text-green-700 mt-1">
              These scenarios have been reviewed and approved by the Panchayat for community implementation
            </p>
          </div>
          <div className="p-6">
            <div className="space-y-4">
              {approvedScenarios.map((scenario) => (
                <div
                  key={scenario.id}
                  onClick={() => navigate(`/scenarios/${scenario.id}/results`)}
                  className="flex justify-between items-center p-4 bg-green-50 rounded-lg hover:bg-green-100 transition cursor-pointer border-2 border-green-200"
                >
                  <div className="flex-1">
                    <div className="flex items-center space-x-2">
                      <svg className="w-5 h-5 text-green-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M6.267 3.455a3.066 3.066 0 001.745-.723 3.066 3.066 0 013.976 0 3.066 3.066 0 001.745.723 3.066 3.066 0 012.812 2.812c.051.643.304 1.254.723 1.745a3.066 3.066 0 010 3.976 3.066 3.066 0 00-.723 1.745 3.066 3.066 0 01-2.812 2.812 3.066 3.066 0 00-1.745.723 3.066 3.066 0 01-3.976 0 3.066 3.066 0 00-1.745-.723 3.066 3.066 0 01-2.812-2.812 3.066 3.066 0 00-.723-1.745 3.066 3.066 0 010-3.976 3.066 3.066 0 00.723-1.745 3.066 3.066 0 012.812-2.812zm7.44 5.252a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      <h4 className="font-semibold text-gray-900">
                        {scenario.name || `Scenario ${scenario.id.slice(0, 8)}`}
                      </h4>
                      <span className="px-2 py-1 bg-green-200 text-green-800 text-xs rounded-full font-medium">
                        ✓ Approved
                      </span>
                    </div>
                    <p className="text-sm text-gray-600 mt-1">
                      {scenario.season} {scenario.year} • Created {new Date(scenario.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center space-x-4">
                    <div className="text-right">
                      <div className="text-sm text-gray-500">Income</div>
                      <div className="font-semibold text-primary-600">
                        ₹{scenario.projected_village_income_lakhs.toFixed(1)}L
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm text-gray-500">Water</div>
                      <div className="font-semibold text-blue-600">
                        {scenario.water_sustainability_score 
                          ? `${(scenario.water_sustainability_score * 100).toFixed(0)}%`
                          : 'N/A'}
                      </div>
                    </div>
                    <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                    </svg>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Recent Scenarios */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b flex justify-between items-center">
          <h3 className="text-lg font-semibold text-gray-900">My Scenarios</h3>
          <div className="flex space-x-3">
            <button
              onClick={() => navigate('/scenarios/compare')}
              className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 text-sm font-medium"
            >
              Compare Scenarios
            </button>
            <button
              onClick={() => navigate('/scenarios/create')}
              className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 text-sm font-medium"
            >
              + Create Scenario
            </button>
          </div>
        </div>
        <div className="p-6">
          {loading ? (
            <p className="text-gray-500 text-center py-8">Loading scenarios...</p>
          ) : scenarios.length === 0 ? (
            <p className="text-gray-500 text-center py-8">
              No scenarios yet. Create your first scenario to get started!
            </p>
          ) : (
            <div className="space-y-4">
              {scenarios.map((scenario) => (
                <div
                  key={scenario.id}
                  className="flex justify-between items-center p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition"
                >
                  <div 
                    onClick={() => navigate(`/scenarios/${scenario.id}/results`)}
                    className="flex-1 cursor-pointer"
                  >
                    <h4 className="font-semibold text-gray-900">
                      {scenario.name || `Scenario ${scenario.id.slice(0, 8)}`}
                    </h4>
                    <p className="text-sm text-gray-500">
                      {scenario.season} {scenario.year} • Created {new Date(scenario.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center space-x-4">
                    <div className="text-right">
                      <div className="text-sm text-gray-500">Income</div>
                      <div className="font-semibold text-primary-600">
                        ₹{scenario.projected_village_income_lakhs.toFixed(1)}L
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm text-gray-500">Water</div>
                      <div className="font-semibold text-blue-600">
                        {scenario.water_sustainability_score 
                          ? `${(scenario.water_sustainability_score * 100).toFixed(0)}%`
                          : 'N/A'}
                      </div>
                    </div>
                    <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                      scenario.status === 'draft' ? 'bg-yellow-100 text-yellow-800' :
                      scenario.status === 'approved' ? 'bg-green-100 text-green-800' :
                      'bg-gray-100 text-gray-800'
                    }`}>
                      {scenario.status}
                    </span>
                    <button
                      onClick={(e) => handleDelete(scenario.id, e)}
                      disabled={deleting === scenario.id}
                      className="px-3 py-1 bg-red-100 text-red-700 rounded-md hover:bg-red-200 text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed"
                      title="Delete scenario"
                    >
                      {deleting === scenario.id ? 'Deleting...' : 'Delete'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
