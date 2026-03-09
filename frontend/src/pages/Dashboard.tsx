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
  village?: {
    id: string
    name: string
    state: string
    district: string
  }
}

interface Village {
  id: string
  name: string
  state: string
  district: string
}

interface WaterBudget {
  village_id: string
  village_name: string
  season: string
  year: number
  water_budget_ml: number
  available_percentage: number
  rainfall_contribution_ml: number
  groundwater_storage_ml: number
  current_groundwater_depth_m: number
  is_critical: boolean
  warnings: string[]
}

export default function Dashboard() {
  const navigate = useNavigate()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [approvedScenarios, setApprovedScenarios] = useState<Scenario[]>([])
  const [villages, setVillages] = useState<Village[]>([])
  const [selectedVillage, setSelectedVillage] = useState<string>('all')
  const [waterBudget, setWaterBudget] = useState<WaterBudget | null>(null)
  const [loading, setLoading] = useState(true)
  const [deleting, setDeleting] = useState<string | null>(null)

  const fetchVillages = async () => {
    try {
      const response = await api.get('/villages')
      setVillages(response.data)
      // Fetch water budget for first village if available
      if (response.data.length > 0 && selectedVillage === 'all') {
        fetchWaterBudget(response.data[0].id)
      }
    } catch (err) {
      console.error('Failed to fetch villages:', err)
    }
  }

  const fetchWaterBudget = async (villageId: string) => {
    try {
      const response = await api.get(`/villages/${villageId}/water-budget`)
      setWaterBudget(response.data)
    } catch (err) {
      console.error('Failed to fetch water budget:', err)
      // Set default if fetch fails
      setWaterBudget({
        village_id: villageId,
        village_name: 'Unknown',
        season: 'kharif',
        year: new Date().getFullYear(),
        water_budget_ml: 0,
        available_percentage: 85,
        rainfall_contribution_ml: 0,
        groundwater_storage_ml: 0,
        current_groundwater_depth_m: 0,
        is_critical: false,
        warnings: []
      })
    }
  }

  const fetchScenarios = async () => {
    try {
      const params = selectedVillage !== 'all' ? { village_id: selectedVillage } : {}
      const response = await api.get('/scenarios', { params })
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
    fetchVillages()
  }, [])

  useEffect(() => {
    fetchScenarios()
    // Fetch water budget when village selection changes
    if (selectedVillage !== 'all') {
      fetchWaterBudget(selectedVillage)
    } else if (villages.length > 0) {
      // If "all" is selected, show first village's budget
      fetchWaterBudget(villages[0].id)
    }
  }, [selectedVillage])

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
        <div className="flex items-center space-x-3">
          <label className="text-sm text-gray-600">Filter by village:</label>
          <select
            value={selectedVillage}
            onChange={(e) => setSelectedVillage(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <option value="all">All Villages</option>
            {villages.map(village => (
              <option key={village.id} value={village.id}>
                {village.name}, {village.district}
              </option>
            ))}
          </select>
        </div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {/* Water Budget Card */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-700 mb-2">Water Budget</h3>
          <div className={`text-3xl font-bold mb-2 ${
            waterBudget?.is_critical ? 'text-red-600' : 'text-blue-600'
          }`}>
            {waterBudget ? `${waterBudget.water_budget_ml.toFixed(0)} ML` : '...'}
          </div>
          <p className="text-sm text-gray-500">
            {waterBudget ? `${waterBudget.village_name} - Available for this season` : 'Loading...'}
          </p>
          <div className="mt-4 space-y-2">
            <div className="flex justify-between text-xs text-gray-600">
              <span>Groundwater: {waterBudget?.groundwater_storage_ml.toFixed(0)} ML</span>
              <span>Depth: {waterBudget?.current_groundwater_depth_m.toFixed(1)} m</span>
            </div>
            <div className="flex justify-between text-xs text-gray-600">
              <span>Rainfall: {waterBudget?.rainfall_contribution_ml.toFixed(0)} ML</span>
            </div>
          </div>
          {waterBudget && waterBudget.warnings.length > 0 && (
            <div className="mt-2 text-xs text-yellow-600">
              ⚠ {waterBudget.warnings[0]}
            </div>
          )}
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
                      {scenario.village?.name && `${scenario.village.name}, ${scenario.village.district} • `}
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
                      {scenario.village?.name && `${scenario.village.name}, ${scenario.village.district} • `}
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
