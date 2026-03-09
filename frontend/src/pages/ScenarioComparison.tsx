import { useState, useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { scenariosService } from '../services/scenarios'

interface Scenario {
  id: string
  name: string
  village_id?: string
  status: string
  season?: string
  year?: number
  projected_income_lakhs?: number
  projected_village_income_lakhs?: number
  water_sustainability_score: number
  gini_coefficient: number
  total_water_consumption_ml?: number
  water_consumption_ml?: number
  livelihood_impacts?: Record<string, number>
  marginal_farmers_impact?: number
  landless_laborers_impact?: number
  large_farmers_impact?: number
  village?: {
    id: string
    name: string
    state: string
    district: string
  }
  crop_allocations?: Array<{
    crop_name: string
    area_hectares: number
    predicted_yield_tons: number
    predicted_income_lakhs: number
  }>
}

export default function ScenarioComparison() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchScenarios = async () => {
      const ids = searchParams.get('ids')?.split(',') || []
      
      if (ids.length === 0) {
        setError('No scenarios selected for comparison')
        setLoading(false)
        return
      }

      try {
        const scenarioPromises = ids.map(id => scenariosService.get(id))
        const fetchedScenarios = await Promise.all(scenarioPromises)
        setScenarios(fetchedScenarios as any[])
      } catch (err: any) {
        console.error('Failed to fetch scenarios:', err)
        setError(err.response?.data?.detail || 'Failed to load scenarios')
      } finally {
        setLoading(false)
      }
    }

    fetchScenarios()
  }, [searchParams])

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-600">Loading comparison...</div>
      </div>
    )
  }

  if (error || scenarios.length === 0) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
        {error || 'No scenarios to compare'}
      </div>
    )
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-3xl font-bold text-gray-900">Scenario Comparison</h2>
        <button
          onClick={() => navigate('/')}
          className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
        >
          Back to Dashboard
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full bg-white shadow rounded-lg">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Metric
              </th>
              {scenarios.map((scenario) => (
                <th
                  key={scenario.id}
                  className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                >
                  {scenario.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            <tr>
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                Village
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                  {scenario.village?.name || 'N/A'}
                </td>
              ))}
            </tr>

            <tr className="bg-gray-50">
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                Status
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    scenario.status === 'draft' ? 'bg-gray-200 text-gray-700' :
                    scenario.status === 'approved' ? 'bg-green-200 text-green-700' :
                    'bg-yellow-200 text-yellow-700'
                  }`}>
                    {scenario.status}
                  </span>
                </td>
              ))}
            </tr>

            <tr>
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                Total Net Income (Lakhs)
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                  ₹{(scenario.projected_village_income_lakhs || scenario.projected_income_lakhs || 0).toFixed(1)}L
                </td>
              ))}
            </tr>

            <tr className="bg-gray-50">
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                Water Sustainability Score
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                  {scenario.water_sustainability_score != null 
                    ? `${(scenario.water_sustainability_score * 100).toFixed(0)}%`
                    : 'N/A'}
                </td>
              ))}
            </tr>

            <tr>
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                Gini Coefficient
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                  {scenario.gini_coefficient != null ? scenario.gini_coefficient.toFixed(2) : 'N/A'}
                </td>
              ))}
            </tr>

            <tr className="bg-gray-50">
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                Water Consumption (ML)
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                  {(scenario.total_water_consumption_ml || scenario.water_consumption_ml || 0).toFixed(1)} ML
                </td>
              ))}
            </tr>

            <tr>
              <td className="px-6 py-4 text-sm font-medium text-gray-900">
                Marginal Farmers Impact (Lakhs)
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 text-sm text-gray-700">
                  ₹{(scenario.livelihood_impacts?.marginal_farmers || scenario.marginal_farmers_impact || 0).toFixed(2)}L
                </td>
              ))}
            </tr>

            <tr className="bg-gray-50">
              <td className="px-6 py-4 text-sm font-medium text-gray-900">
                Landless Laborers Impact (Lakhs)
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 text-sm text-gray-700">
                  ₹{(scenario.livelihood_impacts?.landless_laborers || scenario.landless_laborers_impact || 0).toFixed(2)}L
                </td>
              ))}
            </tr>

            <tr>
              <td className="px-6 py-4 text-sm font-medium text-gray-900">
                Large Farmers Impact (Lakhs)
              </td>
              {scenarios.map((scenario) => (
                <td key={scenario.id} className="px-6 py-4 text-sm text-gray-700">
                  ₹{(scenario.livelihood_impacts?.large_farmers || scenario.large_farmers_impact || 0).toFixed(2)}L
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>

      {scenarios.some(s => s.crop_allocations && s.crop_allocations.length > 0) && (
        <div className="mt-8">
          <h3 className="text-xl font-semibold text-gray-900 mb-4">Crop Allocations</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {scenarios.map((scenario) => (
              <div key={scenario.id} className="bg-white rounded-lg shadow p-4">
                <h4 className="font-semibold text-gray-900 mb-3">{scenario.name}</h4>
                {scenario.crop_allocations && scenario.crop_allocations.length > 0 ? (
                  <div className="space-y-2">
                    {scenario.crop_allocations.map((crop, idx) => (
                      <div key={idx} className="text-sm">
                        <div className="font-medium text-gray-700">{crop.crop_name}</div>
                        <div className="text-gray-500">
                          {crop.area_hectares} ha • {crop.predicted_yield_tons.toFixed(1)} tons • ₹{crop.predicted_income_lakhs.toFixed(1)}L
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-sm text-gray-500">No crop allocations</div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
