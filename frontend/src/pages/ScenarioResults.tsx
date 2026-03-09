import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { scenariosService } from '../services/scenarios'

interface Scenario {
  id: string
  name?: string
  village_id: string
  status: string
  projected_village_income_lakhs: number
  total_water_consumption_ml?: number
  water_sustainability_score: number
  gini_coefficient: number
  is_water_warning?: boolean
  explanation_text?: string
  village?: {
    id: string
    name: string
    state: string
    district: string
  }
  top_factors?: Array<{
    factor: string
    importance: number
    direction: string
  }>
  livelihood_impacts?: {
    marginal_farmers: number
    landless_laborers: number
    large_farmers: number
  }
  crop_allocations?: Array<{
    crop_name: string
    area_hectares: number
    predicted_yield_tons: number
    predicted_income_lakhs: number
  }>
}

export default function ScenarioResults() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [scenario, setScenario] = useState<Scenario | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    const fetchScenario = async () => {
      if (!id) return
      
      try {
        const data = await scenariosService.get(id)
        setScenario(data as any)
      } catch (err: any) {
        console.error('Failed to fetch scenario:', err)
        setError(err.response?.data?.detail || 'Failed to load scenario')
      } finally {
        setLoading(false)
      }
    }
    
    fetchScenario()
  }, [id])

  const handleSubmitForApproval = async () => {
    if (!scenario || !id) return
    
    setSubmitting(true)
    try {
      await scenariosService.submitForApproval(id)
      const data = await scenariosService.get(id)
      setScenario(data as any)
      alert('Scenario submitted for approval successfully!')
    } catch (err: any) {
      console.error('Failed to submit scenario:', err)
      const errorDetail = err.response?.data?.detail || 'Failed to submit scenario for approval'
      
      try {
        const data = await scenariosService.get(id)
        setScenario(data as any)
        
        if (data.status === 'pending_approval') {
          alert('Scenario submitted for approval successfully!')
        } else if (errorDetail.includes('Only draft scenarios can be submitted')) {
          alert('This scenario has already been submitted for approval.')
        } else {
          alert(errorDetail)
        }
      } catch {
        alert(errorDetail)
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading scenario results...</div>
      </div>
    )
  }

  if (error || !scenario) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
        {error || 'Scenario not found'}
      </div>
    )
  }

  const isSimulated = scenario.water_sustainability_score != null

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">
            {scenario.name || 'Scenario Results'}
          </h2>
          {scenario.village && (
            <p className="text-gray-600 mt-1">
              {scenario.village.name}, {scenario.village.district}, {scenario.village.state}
            </p>
          )}
        </div>
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${
          scenario.status === 'draft' ? 'bg-gray-200 text-gray-700' :
          scenario.status === 'approved' ? 'bg-green-200 text-green-700' :
          'bg-yellow-200 text-yellow-700'
        }`}>
          {scenario.status}
        </span>
      </div>

      {!isSimulated && (
        <div className="bg-yellow-50 border border-yellow-200 text-yellow-800 px-4 py-3 rounded mb-6">
          ⚠️ This scenario has not been simulated yet. Predictions and metrics are not available.
        </div>
      )}
      
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-lg shadow p-4">
            <div className="text-sm text-gray-500 mb-1">Total Net Income</div>
            <div className="text-2xl font-bold text-primary-600">
              ₹{scenario.projected_village_income_lakhs.toFixed(1)}L
            </div>
            <div className="text-xs text-gray-500 mt-1">After production costs</div>
          </div>
          <div className="bg-white rounded-lg shadow p-4">
            <div className="text-sm text-gray-500 mb-1">Water Sustainability</div>
            <div className="text-2xl font-bold text-blue-600">
              {scenario.water_sustainability_score != null ? (scenario.water_sustainability_score * 100).toFixed(0) + '%' : 'N/A'}
            </div>
          </div>
          <div className="bg-white rounded-lg shadow p-4">
            <div className="text-sm text-gray-500 mb-1">Gini Coefficient</div>
            <div className="text-2xl font-bold text-yellow-600">
              {scenario.gini_coefficient != null ? scenario.gini_coefficient.toFixed(2) : 'N/A'}
            </div>
          </div>
          <div className="bg-white rounded-lg shadow p-4">
            <div className="text-sm text-gray-500 mb-1">Status</div>
            <div className={`text-2xl font-bold ${scenario.is_water_warning ? 'text-red-600' : 'text-green-600'}`}>
              {scenario.is_water_warning ? '⚠ Warning' : '✓ Valid'}
            </div>
          </div>
        </div>

        {scenario.crop_allocations && scenario.crop_allocations.length > 0 && (
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b">
              <h3 className="text-lg font-semibold text-gray-900">Crop Predictions</h3>
            </div>
            <div className="p-6">
              <div className="space-y-4">
                {scenario.crop_allocations.map((crop, index) => (
                  <div key={index} className="flex justify-between items-center p-4 bg-gray-50 rounded">
                    <div>
                      <div className="font-semibold text-gray-900">{crop.crop_name}</div>
                      <div className="text-sm text-gray-500">{crop.area_hectares} hectares</div>
                    </div>
                    <div className="text-right">
                      <div className="font-semibold text-gray-900">{crop.predicted_yield_tons.toFixed(1)} tons</div>
                      <div className="text-sm text-gray-500">₹{crop.predicted_income_lakhs.toFixed(1)}L net income</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {scenario.livelihood_impacts && (
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b">
              <h3 className="text-lg font-semibold text-gray-900">Livelihood Impacts (Total Income)</h3>
            </div>
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded border bg-blue-50 border-blue-200">
                  <div className="text-sm text-gray-600 mb-1">Marginal Farmers</div>
                  <div className="text-xl font-bold text-blue-700">
                    ₹{scenario.livelihood_impacts.marginal_farmers.toFixed(2)}L
                  </div>
                  <div className="text-xs text-gray-500 mt-1">Total income per category</div>
                </div>
                <div className="p-4 rounded border bg-green-50 border-green-200">
                  <div className="text-sm text-gray-600 mb-1">Landless Laborers</div>
                  <div className="text-xl font-bold text-green-700">
                    ₹{scenario.livelihood_impacts.landless_laborers.toFixed(2)}L
                  </div>
                  <div className="text-xs text-gray-500 mt-1">Total income per category</div>
                </div>
                <div className="p-4 rounded border bg-purple-50 border-purple-200">
                  <div className="text-sm text-gray-600 mb-1">Large Farmers</div>
                  <div className="text-xl font-bold text-purple-700">
                    ₹{scenario.livelihood_impacts.large_farmers.toFixed(2)}L
                  </div>
                  <div className="text-xs text-gray-500 mt-1">Total income per category</div>
                </div>
              </div>
            </div>
          </div>
        )}

        {scenario.explanation_text && (
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b">
              <h3 className="text-lg font-semibold text-gray-900">AI Explanation</h3>
            </div>
            <div className="p-6">
              <p className="text-gray-700 mb-4">{scenario.explanation_text}</p>
              
              {scenario.top_factors && scenario.top_factors.length > 0 && (
                <div className="mt-4">
                  <h4 className="font-semibold text-gray-900 mb-3">Key Factors</h4>
                  <div className="space-y-2">
                    {scenario.top_factors.map((factor: any, index: number) => (
                      <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded">
                        <div className="flex items-center space-x-3">
                          <span className={`w-2 h-2 rounded-full ${
                            factor.direction === 'positive' ? 'bg-green-500' : 'bg-red-500'
                          }`}></span>
                          <span className="text-gray-700">{factor.factor}</span>
                        </div>
                        <div className="flex items-center space-x-2">
                          <div className="w-32 bg-gray-200 rounded-full h-2">
                            <div 
                              className={`h-2 rounded-full ${
                                factor.direction === 'positive' ? 'bg-green-500' : 'bg-red-500'
                              }`}
                              style={{ width: `${Math.min(100, factor.importance)}%` }}
                            ></div>
                          </div>
                          <span className="text-sm text-gray-600 w-12 text-right">
                            {factor.importance}%
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="flex space-x-4">
          {scenario.status === 'draft' && (
            <button 
              onClick={handleSubmitForApproval}
              disabled={submitting}
              className="px-6 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 font-medium disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {submitting ? 'Submitting...' : 'Submit for Approval'}
            </button>
          )}
          {scenario.status === 'pending_approval' && (
            <div className="px-6 py-2 bg-yellow-100 text-yellow-800 rounded-md font-medium border border-yellow-300">
              Pending Approval
            </div>
          )}
          {scenario.status === 'approved' && (
            <div className="px-6 py-2 bg-green-100 text-green-800 rounded-md font-medium border border-green-300">
              ✓ Approved
            </div>
          )}
          <button 
            onClick={() => navigate('/scenarios/create')}
            className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 font-medium"
          >
            Create Another Scenario
          </button>
          <button 
            onClick={() => navigate('/')}
            className="px-6 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
          >
            Back to Dashboard
          </button>
        </div>
      </div>
    </div>
  )
}
