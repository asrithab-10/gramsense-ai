import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { scenariosService } from '../services/scenarios'
import api from '../services/api'

interface CropAllocation {
  crop_id: string
  crop_name: string
  area_hectares: number
}

interface Village {
  id: string
  name: string
  state: string
  district: string
  cultivated_area_hectares: number
}

const AVAILABLE_CROPS = [
  { id: 'rice', name: 'Rice (Paddy)' },
  { id: 'wheat', name: 'Wheat' },
  { id: 'cotton', name: 'Cotton' },
  { id: 'sugarcane', name: 'Sugarcane' },
  { id: 'soybean', name: 'Soybean' },
  { id: 'chickpea', name: 'Chickpea' },
  { id: 'pigeon_pea', name: 'Pigeon Pea' },
  { id: 'onion', name: 'Onion' }
]

export default function ScenarioCreate() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [villages, setVillages] = useState<Village[]>([])
  const [loadingVillages, setLoadingVillages] = useState(true)
  
  const [selectedVillage, setSelectedVillage] = useState('')
  const [scenarioName, setScenarioName] = useState('')
  const [season, setSeason] = useState('kharif')
  const [cropAllocations, setCropAllocations] = useState<CropAllocation[]>([
    { crop_id: 'rice', crop_name: 'Rice (Paddy)', area_hectares: 0 }
  ])

  // Fetch villages on mount
  useEffect(() => {
    const fetchVillages = async () => {
      try {
        const response = await api.get('/villages')
        setVillages(response.data)
        if (response.data.length > 0) {
          setSelectedVillage(response.data[0].id)
        }
      } catch (err) {
        console.error('Failed to fetch villages:', err)
        // Fallback to sample villages from AP and Karnataka if API fails
        setVillages([
          { id: 'vil_guntur', name: 'Pedakakani, Guntur', state: 'Andhra Pradesh', district: 'Guntur', cultivated_area_hectares: 220 },
          { id: 'vil_krishna', name: 'Vuyyuru, Krishna', state: 'Andhra Pradesh', district: 'Krishna', cultivated_area_hectares: 165 },
          { id: 'vil_mysore', name: 'Hunsur, Mysore', state: 'Karnataka', district: 'Mysore', cultivated_area_hectares: 280 }
        ])
        setSelectedVillage('vil_guntur')
      } finally {
        setLoadingVillages(false)
      }
    }
    fetchVillages()
  }, [])

  const selectedVillageData = villages.find(v => v.id === selectedVillage)

  const addCrop = () => {
    setCropAllocations([...cropAllocations, { crop_id: 'wheat', crop_name: 'Wheat', area_hectares: 0 }])
  }

  const removeCrop = (index: number) => {
    if (cropAllocations.length > 1) {
      setCropAllocations(cropAllocations.filter((_, i) => i !== index))
    }
  }

  const updateCrop = (index: number, cropId: string) => {
    const crop = AVAILABLE_CROPS.find(c => c.id === cropId)
    if (crop) {
      const updated = [...cropAllocations]
      updated[index] = { ...updated[index], crop_id: crop.id, crop_name: crop.name }
      setCropAllocations(updated)
    }
  }

  const updateArea = (index: number, area: number) => {
    const updated = [...cropAllocations]
    updated[index] = { ...updated[index], area_hectares: area }
    setCropAllocations(updated)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      // Create scenario
      const scenario = await scenariosService.create({
        name: scenarioName,
        village_id: selectedVillage,
        creator_id: 'user_farmer1', // Using first farmer from seed data
        season: season as 'kharif' | 'rabi',
        year: new Date().getFullYear(),
        crop_allocations: cropAllocations
      })

      // Simulate scenario
      await scenariosService.simulate(scenario.id)

      // Navigate to results
      navigate(`/scenarios/${scenario.id}/results`)
    } catch (err: any) {
      console.error('Error creating scenario:', err)
      setError(err.response?.data?.detail || err.message || 'Failed to create scenario')
    } finally {
      setLoading(false)
    }
  }

  const totalArea = cropAllocations.reduce((sum, c) => sum + (c.area_hectares || 0), 0)

  if (loadingVillages) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-600">{'Loading villages...'}</div>
      </div>
    )
  }

  return (
    <div>
      <h2 className="text-3xl font-bold text-gray-900 mb-6">{'Create New Scenario'}</h2>
      
      {/* Village Info */}
      {selectedVillageData && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-blue-600 font-medium">{'Creating scenario for:'}</p>
              <p className="text-lg font-bold text-blue-900">{selectedVillageData.name}, {selectedVillageData.district}</p>
              <p className="text-sm text-blue-700">{selectedVillageData.state}</p>
            </div>
            <div className="text-right">
              <p className="text-sm text-blue-600 font-medium">{'Cultivated Area:'}</p>
              <p className="text-lg font-bold text-blue-900">{selectedVillageData.cultivated_area_hectares} {'hectares'}</p>
            </div>
          </div>
          <p className="text-sm text-blue-700 mt-2">
            ℹ️ {'Total crop area cannot exceed'} {selectedVillageData.cultivated_area_hectares} {'hectares'}
          </p>
        </div>
      )}
      
      <div className="bg-white rounded-lg shadow p-6">
        <form onSubmit={handleSubmit} className="space-y-6">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
              {error}
            </div>
          )}

          {/* Village Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              {'Select Village'}
            </label>
            <select
              value={selectedVillage}
              onChange={(e) => setSelectedVillage(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
              required
            >
              {villages.map(village => (
                <option key={village.id} value={village.id}>
                  {village.name}, {village.district}, {village.state} ({village.cultivated_area_hectares} ha)
                </option>
              ))}
            </select>
          </div>

          {/* Scenario Name */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              {'Scenario Name'}
            </label>
            <input
              type="text"
              value={scenarioName}
              onChange={(e) => setScenarioName(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder={'e.g., Rice & Wheat Mix 2024'}
              required
            />
          </div>

          {/* Season */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              {'Season'}
            </label>
            <select 
              value={season}
              onChange={(e) => setSeason(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="kharif">{'Kharif (Monsoon)'}</option>
              <option value="rabi">{'Rabi (Winter)'}</option>
            </select>
          </div>

          {/* Crop Allocations */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              {'Crop Allocations'}
            </label>
            <div className="space-y-3">
              {cropAllocations.map((allocation, index) => (
                <div key={index} className="flex space-x-3">
                  <select 
                    value={allocation.crop_id}
                    onChange={(e) => updateCrop(index, e.target.value)}
                    className="flex-1 px-3 py-2 border border-gray-300 rounded-md"
                  >
                    {AVAILABLE_CROPS.map(crop => (
                      <option key={crop.id} value={crop.id}>{crop.name}</option>
                    ))}
                  </select>
                  <input
                    type="number"
                    value={allocation.area_hectares || ''}
                    onChange={(e) => updateArea(index, parseFloat(e.target.value))}
                    placeholder="Area (ha)"
                    className="w-32 px-3 py-2 border border-gray-300 rounded-md"
                    min="0"
                    step="0.1"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => removeCrop(index)}
                    disabled={cropAllocations.length === 1}
                    className="px-4 py-2 bg-red-100 text-red-700 rounded-md hover:bg-red-200 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {'Remove'}
                  </button>
                </div>
              ))}
            </div>
            <button
              type="button"
              onClick={addCrop}
              className="mt-3 px-4 py-2 bg-primary-100 text-primary-700 rounded-md hover:bg-primary-200"
            >
              + {'Add Crop'}
            </button>
            <div className="mt-2 text-sm text-gray-600">
              {'Total Area'}: {totalArea.toFixed(2)} {'ha'}
            </div>
          </div>

          {/* Actions */}
          <div className="flex space-x-4 pt-4">
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 font-medium disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Creating...' : 'Create & Simulate'}
            </button>
            <button
              type="button"
              onClick={() => navigate('/')}
              className="px-6 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
            >
              {'Cancel'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
