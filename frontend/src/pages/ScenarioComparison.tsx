import { useState, useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import api from '../services/api'
import { scenariosService } from '../services/scenarios'

interface Scenario {
  id: string
  name: string
  village_id?: string
  status: string
  season?: string
  year?: number
  projected_income_lakhs?: number  // Backend uses this field name
  projected_village_income_lakhs?: number  // Keep for backward compatibility
  water_sustainability_score: number
  gini_coefficient: number
  total_water_consumption_ml?: number
  water_consumption_ml?: number  // Backend uses this field name
  livelihood_impacts?: Record<string, number>  // List view format
  marginal_farmers_impact?: number  // Comparison view format
  landless_laborers_impact?: number  // Comparison view format
  large_farmers_impact?: number  // Comparison view format
  crop_allocations?: Array<{
    crop_name: string
    area_hectares: number
  }>
}

interface ComparisonData {
  scenarios: Scenario[]
  comparison_metrics: {
    income_differences: Record<string, number>
    water_differences: Record<string, number>
    equity_comparison: Record<string, string>
  }
}

export default function ScenarioComparison() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [comparisonData, setComparisonData] = useState<ComparisonData | null>(null)
  const [loading, setLoading] = useState(true)
  const [comparing, setComparing] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchScenarios = async () => {
    try {
      console.log('Fetching scenarios...')
      setError(null)
      const response = await api.get('/scenarios')
      console.log('Scenarios response:', response.data)
      console.log('First scenario:', response.data[0])
      console.log('First scenario income:', response.data[0]?.projected_village_income_lakhs)
      
      // Only show scenarios that have been simulated
      // Check if scenario has been simulated by verifying it has income data (can be negative)
      const simulatedScenarios = response.data.filter(
        (s: Scenario) => {
          const hasIncome = s.projected_village_income_lakhs !== null && s.projected_village_income_lakhs !== undefined
          console.log(`Scenario ${s.name}: hasIncome=${hasIncome}, income=${s.projected_village_income_lakhs}`)
          return hasIncome
        }
      )
      console.log('Simulated scenarios:', simulatedScenarios.length)
      console.log('Simulated scenarios data:', simulatedScenarios)
      setScenarios(simulatedScenarios)
    } catch (err: any) {
      console.error('Failed to fetch scenarios:', err)
      setError(err.response?.data?.detail || 'Failed to load scenarios')
    } finally {
      setLoading(false)
    }
  }

  const compareScenarios = async (ids: string[]) => {
    if (ids.length < 2) {
      alert('Please select at least 2 scenarios to compare')
      return
    }
    if (ids.length > 3) {
      alert('You can compare up to 3 scenarios at a time')
      return
    }

    console.log('Starting comparison for IDs:', ids)
    setComparing(true)
    setError(null)
    
    try {
      const data = await scenariosService.compare(ids)
      console.log('Comparison data received:', data)
      console.log('Scenarios in comparison:', data.scenarios)
      setComparisonData(data)
    } catch (err: any) {
      console.error('Failed to compare scenarios:', err)
      console.error('Error details:', err.response?.data)
      const errorMessage = err.response?.data?.detail || err.message || 'Failed to compare scenarios'
      setError(errorMessage)
      alert(errorMessage)
    } finally {
      setComparing(false)
    }
  }

  useEffect(() => {
    console.log('ScenarioComparison mounted')
    fetchScenarios()
    
    // Check if scenario IDs are in URL params
    const ids = searchParams.get('ids')
    if (ids) {
      const idArray = ids.split(',')
      setSelectedIds(idArray)
      if (idArray.length >= 2) {
        compareScenarios(idArray)
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleSelectScenario = (id: string) => {
    if (selectedIds.includes(id)) {
      setSelectedIds(selectedIds.filter(sid => sid !== id))
    } else {
      if (selectedIds.length >= 3) {
        alert('You can compare up to 3 scenarios at a time')
        return
      }
      setSelectedIds([...selectedIds, id])
    }
  }

  const handleCompare = () => {
    compareScenarios(selectedIds)
  }

  const getBetterIndicator = (value1: number, value2: number, higherIsBetter: boolean = true) => {
    if (value1 === value2) return '='
    const isBetter = higherIsBetter ? value1 > value2 : value1 < value2
    return isBetter ? '↑' : '↓'
  }

  const getMetricColor = (indicator: string) => {
    if (indicator === '↑') return 'text-green-600'
    if (indicator === '↓') return 'text-red-600'
    return 'text-gray-600'
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <p className="text-gray-500">Loading scenarios...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6">
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
          {error}
        </div>
        <button
          onClick={() => navigate('/')}
          className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
        >
          Back to Dashboard
        </button>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-3xl font-bold text-gray-900">Compare Scenarios</h2>
        <button
          onClick={() => navigate('/')}
          className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
        >
          Back to Dashboard
        </button>
      </div>

      {/* Error Display */}
      {error && !loading && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
          {error}
        </div>
      )}

      {/* Comparing Loading State */}
      {comparing && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex flex-col items-center justify-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mb-4"></div>
            <p className="text-gray-600 text-lg">Comparing scenarios...</p>
            <p className="text-gray-400 text-sm mt-2">This may take a few moments</p>
          </div>
        </div>
      )}

      {/* Scenario Selection */}
      {!comparisonData && !comparing && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Select Scenarios to Compare (2-3 scenarios)
          </h3>
          
          {scenarios.length === 0 ? (
            <p className="text-gray-500 text-center py-8">
              No simulated scenarios available. Create and simulate scenarios first.
            </p>
          ) : (
            <>
              <div className="space-y-3 mb-4">
                {scenarios.map((scenario) => (
                  <div
                    key={scenario.id}
                    onClick={() => handleSelectScenario(scenario.id)}
                    className={`flex items-center justify-between p-4 rounded-lg border-2 cursor-pointer transition ${
                      selectedIds.includes(scenario.id)
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <div className="flex items-center space-x-4">
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(scenario.id)}
                        onChange={() => {}}
                        className="w-5 h-5 text-primary-600"
                      />
                      <div>
                        <h4 className="font-semibold text-gray-900">
                          {scenario.name || `Scenario ${scenario.id.slice(0, 8)}`}
                        </h4>
                        <p className="text-sm text-gray-500">
                          {scenario.season} {scenario.year}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-6">
                      <div className="text-right">
                        <div className="text-xs text-gray-500">Income</div>
                        <div className="font-semibold text-primary-600">
                          ₹{((scenario.projected_income_lakhs || scenario.projected_village_income_lakhs) || 0).toFixed(1)}L
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-xs text-gray-500">Water</div>
                        <div className="font-semibold text-blue-600">
                          {((scenario.water_sustainability_score || 0) * 100).toFixed(0)}%
                        </div>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                        scenario.status === 'draft' ? 'bg-yellow-100 text-yellow-800' :
                        scenario.status === 'approved' ? 'bg-green-100 text-green-800' :
                        'bg-gray-100 text-gray-800'
                      }`}>
                        {scenario.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>

              <div className="flex justify-center">
                <button
                  onClick={handleCompare}
                  disabled={selectedIds.length < 2 || comparing}
                  className="px-6 py-3 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:bg-gray-300 disabled:cursor-not-allowed font-medium"
                >
                  {comparing ? 'Comparing...' : `Compare ${selectedIds.length} Scenario${selectedIds.length !== 1 ? 's' : ''}`}
                </button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Comparison Results */}
      {comparisonData && (
        <div className="space-y-6">
          <div className="flex justify-between items-center">
            <h3 className="text-xl font-semibold text-gray-900">Comparison Results</h3>
            <button
              onClick={() => {
                setComparisonData(null)
                setSelectedIds([])
              }}
              className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
            >
              New Comparison
            </button>
          </div>

          {/* Key Metrics Comparison */}
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <div className="px-6 py-4 bg-gray-50 border-b">
              <h4 className="font-semibold text-gray-900">Key Metrics</h4>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Metric
                    </th>
                    {comparisonData.scenarios.map((scenario, idx) => (
                      <th key={scenario.id} className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Scenario {idx + 1}
                        <div className="text-xs font-normal text-gray-400 mt-1">
                          {scenario.name || scenario.id.slice(0, 8)}
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {/* Income Row */}
                  <tr>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      Village Income
                    </td>
                    {comparisonData.scenarios.map((scenario, idx) => {
                      const income = scenario.projected_income_lakhs || scenario.projected_village_income_lakhs || 0
                      const indicator = idx > 0 
                        ? getBetterIndicator(
                            income,
                            (comparisonData.scenarios[0].projected_income_lakhs || comparisonData.scenarios[0].projected_village_income_lakhs || 0)
                          )
                        : ''
                      return (
                        <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm">
                          <div className="flex items-center space-x-2">
                            <span className="font-semibold text-primary-600">
                              ₹{income.toFixed(2)}L
                            </span>
                            {indicator && (
                              <span className={`text-lg font-bold ${getMetricColor(indicator)}`}>
                                {indicator}
                              </span>
                            )}
                          </div>
                        </td>
                      )
                    })}
                  </tr>

                  {/* Water Sustainability Row */}
                  <tr>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      Water Sustainability
                    </td>
                    {comparisonData.scenarios.map((scenario, idx) => {
                      const indicator = idx > 0
                        ? getBetterIndicator(
                            scenario.water_sustainability_score,
                            comparisonData.scenarios[0].water_sustainability_score
                          )
                        : ''
                      return (
                        <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm">
                          <div className="flex items-center space-x-2">
                            <span className="font-semibold text-blue-600">
                              {((scenario.water_sustainability_score || 0) * 100).toFixed(0)}%
                            </span>
                            {indicator && (
                              <span className={`text-lg font-bold ${getMetricColor(indicator)}`}>
                                {indicator}
                              </span>
                            )}
                          </div>
                        </td>
                      )
                    })}
                  </tr>

                  {/* Equity (Gini) Row */}
                  <tr>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      Income Equity (Gini)
                    </td>
                    {comparisonData.scenarios.map((scenario, idx) => {
                      const indicator = idx > 0
                        ? getBetterIndicator(
                            scenario.gini_coefficient,
                            comparisonData.scenarios[0].gini_coefficient,
                            false // Lower is better for Gini
                          )
                        : ''
                      return (
                        <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm">
                          <div className="flex items-center space-x-2">
                            <span className="font-semibold text-purple-600">
                              {(scenario.gini_coefficient || 0).toFixed(3)}
                            </span>
                            {indicator && (
                              <span className={`text-lg font-bold ${getMetricColor(indicator)}`}>
                                {indicator}
                              </span>
                            )}
                          </div>
                        </td>
                      )
                    })}
                  </tr>

                  {/* Water Consumption Row */}
                  <tr>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                      Water Consumption
                    </td>
                    {comparisonData.scenarios.map((scenario, idx) => {
                      const waterConsumption = scenario.water_consumption_ml || scenario.total_water_consumption_ml || 0
                      const indicator = idx > 0
                        ? getBetterIndicator(
                            waterConsumption,
                            (comparisonData.scenarios[0].water_consumption_ml || comparisonData.scenarios[0].total_water_consumption_ml || 0),
                            false // Lower is better
                          )
                        : ''
                      return (
                        <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm">
                          <div className="flex items-center space-x-2">
                            <span className="font-semibold text-gray-700">
                              {waterConsumption.toFixed(1)}ML
                            </span>
                            {indicator && (
                              <span className={`text-lg font-bold ${getMetricColor(indicator)}`}>
                                {indicator}
                              </span>
                            )}
                          </div>
                        </td>
                      )
                    })}
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Livelihood Impacts Comparison */}
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <div className="px-6 py-4 bg-gray-50 border-b">
              <h4 className="font-semibold text-gray-900">Livelihood Impacts by Category</h4>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Category
                    </th>
                    {comparisonData.scenarios.map((scenario, idx) => (
                      <th key={scenario.id} className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Scenario {idx + 1}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {['marginal_farmers', 'landless_laborers', 'large_farmers'].map((category) => (
                    <tr key={category}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 capitalize">
                        {category.replace('_', ' ')}
                      </td>
                      {comparisonData.scenarios.map((scenario) => {
                        // Check both formats: livelihood_impacts object or direct fields
                        let impact = 0
                        if (scenario.livelihood_impacts && scenario.livelihood_impacts[category] !== undefined) {
                          impact = scenario.livelihood_impacts[category]
                        } else {
                          // Check direct field (e.g., marginal_farmers_impact)
                          const fieldName = `${category}_impact` as keyof Scenario
                          impact = (scenario[fieldName] as number) || 0
                        }
                        
                        const color = impact > 0 ? 'text-green-600' : impact < 0 ? 'text-red-600' : 'text-gray-600'
                        return (
                          <td key={scenario.id} className="px-6 py-4 whitespace-nowrap text-sm">
                            <span className={`font-semibold ${color}`}>
                              {impact > 0 ? '+' : ''}{impact.toFixed(1)}%
                            </span>
                          </td>
                        )
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Crop Allocations Comparison */}
          <div className="bg-white rounded-lg shadow overflow-hidden">
            <div className="px-6 py-4 bg-gray-50 border-b">
              <h4 className="font-semibold text-gray-900">Crop Allocations</h4>
            </div>
            <div className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {comparisonData.scenarios.map((scenario, idx) => (
                  <div key={scenario.id} className="border rounded-lg p-4">
                    <h5 className="font-semibold text-gray-900 mb-3">
                      Scenario {idx + 1}
                    </h5>
                    <div className="space-y-2">
                      {scenario.crop_allocations?.map((allocation, i) => (
                        <div key={i} className="flex justify-between text-sm">
                          <span className="text-gray-700 capitalize">{allocation.crop_name}</span>
                          <span className="font-semibold text-gray-900">
                            {(allocation.area_hectares || 0).toFixed(1)} ha
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Recommendation */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
            <h4 className="font-semibold text-blue-900 mb-2">Recommendation</h4>
            <p className="text-blue-800">
              {comparisonData.scenarios.length > 1 && (() => {
                const bestIncome = Math.max(...comparisonData.scenarios.map(s => s.projected_income_lakhs || s.projected_village_income_lakhs || 0))
                const bestWater = Math.max(...comparisonData.scenarios.map(s => s.water_sustainability_score))
                const bestEquity = Math.min(...comparisonData.scenarios.map(s => s.gini_coefficient))
                
                const bestIncomeScenario = comparisonData.scenarios.find(s => (s.projected_income_lakhs || s.projected_village_income_lakhs) === bestIncome)
                const bestWaterScenario = comparisonData.scenarios.find(s => s.water_sustainability_score === bestWater)
                const bestEquityScenario = comparisonData.scenarios.find(s => s.gini_coefficient === bestEquity)
                
                const scenarioIndex = (s: Scenario) => comparisonData.scenarios.indexOf(s) + 1
                
                return `Scenario ${scenarioIndex(bestIncomeScenario!)} has the highest income (₹${bestIncome.toFixed(1)}L). 
                        Scenario ${scenarioIndex(bestWaterScenario!)} is most water sustainable (${(bestWater * 100).toFixed(0)}%). 
                        Scenario ${scenarioIndex(bestEquityScenario!)} has the best equity (Gini: ${bestEquity.toFixed(3)}). 
                        Consider trade-offs between income, sustainability, and equity when making your decision.`
              })()}
            </p>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-center space-x-4">
            {comparisonData.scenarios.map((scenario, idx) => (
              <button
                key={scenario.id}
                onClick={() => navigate(`/scenarios/${scenario.id}/results`)}
                className="px-6 py-3 bg-white border-2 border-primary-600 text-primary-600 rounded-md hover:bg-primary-50 font-medium"
              >
                View Scenario {idx + 1} Details
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
