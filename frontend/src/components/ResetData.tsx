import { useState } from 'react'
import { resetAPI, windowsAPI } from '../api/client'
import { useDataStore } from '../store/data'

export default function ResetData() {
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [confirmDialog, setConfirmDialog] = useState<string | null>(null)
  const setMealWindows = useDataStore((s) => s.setMealWindows)
  const setPreferences = useDataStore((s) => s.setPreferences)

  const handleReset = async (type: string) => {
    setLoading(true)
    setMessage('')
    setError('')

    try {
      switch (type) {
        case 'calendar':
          await resetAPI.clearCalendar()
          await windowsAPI.regenerate()
          const windowsResp = await windowsAPI.list()
          setMealWindows(windowsResp.data)
          setMessage('Calendar cleared successfully')
          break
        case 'mealplan':
          await resetAPI.clearMealPlan()
          setMealWindows([])
          setMessage('Weekly meal plan cleared successfully')
          break
        case 'preferences':
          await resetAPI.resetPreferences()
          setPreferences({
            timezone: 'UTC',
            budget_per_meal: 15,
            diet: 'omnivore',
            allergens: '',
            max_walk_minutes: 20,
            has_kitchen: false,
            home_lat: null,
            home_lng: null,
          })
          setMessage('Preferences reset to defaults')
          break
        case 'favorites':
          await resetAPI.clearFavorites()
          setMessage('Favorites cleared successfully')
          break
        case 'all':
          await resetAPI.clearCalendar()
          await resetAPI.clearMealPlan()
          await resetAPI.resetPreferences()
          await resetAPI.clearFavorites()
          setMealWindows([])
          setPreferences({
            timezone: 'UTC',
            budget_per_meal: 15,
            diet: 'omnivore',
            allergens: '',
            max_walk_minutes: 20,
            has_kitchen: false,
            home_lat: null,
            home_lng: null,
          })
          setMessage('All data cleared successfully')
          break
      }
      setConfirmDialog(null)
    } catch (err: any) {
      let errorMsg = 'Failed to reset data'
      if (err.response?.data?.detail) {
        const detail = err.response.data.detail
        errorMsg = Array.isArray(detail) ? (detail[0]?.msg || 'Validation error') : detail
      }
      setError(typeof errorMsg === 'string' ? errorMsg : 'An error occurred')
    } finally {
      setLoading(false)
    }
  }

  const resetOptions = [
    { id: 'calendar', label: 'Clear Calendar', description: 'Remove all imported events' },
    { id: 'mealplan', label: 'Clear Meal Plan', description: 'Remove all detected meal windows' },
    { id: 'preferences', label: 'Reset Preferences', description: 'Reset budget, diet, and allergens' },
    { id: 'favorites', label: 'Clear Favorites', description: 'Remove all favorite restaurants' },
    { id: 'all', label: 'Clear All Data', description: 'Nuclear option: reset everything' },
  ]

  return (
    <div className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300">
      <h2 className="text-xl font-bold mb-2 text-warmblack">Reset Data</h2>
      <p className="text-warmgray-600 text-sm mb-6">Manage and clear your data</p>

      {message && (
        <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded-lg border border-warmgray-400">
          {message}
        </div>
      )}

      {error && (
        <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded-lg border border-warmgray-400">
          {error}
        </div>
      )}

      {confirmDialog && (
        <div className="mb-4 p-4 bg-warmgray-300 rounded-lg border border-warmgray-400">
          <p className="text-warmblack font-medium mb-3">
            {confirmDialog === 'all'
              ? 'Clear ALL data? This cannot be undone.'
              : `Confirm action? This cannot be undone.`}
          </p>
          <div className="flex gap-2">
            <button
              onClick={() => handleReset(confirmDialog)}
              disabled={loading}
              className="flex-1 px-4 py-2 bg-taupe-700 text-cream-50 rounded-lg hover:bg-taupe-800 disabled:opacity-50 font-medium"
            >
              {loading ? 'Processing...' : 'Confirm'}
            </button>
            <button
              onClick={() => setConfirmDialog(null)}
              disabled={loading}
              className="flex-1 px-4 py-2 bg-warmgray-400 text-warmblack rounded-lg hover:bg-warmgray-500 disabled:opacity-50 font-medium"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <div className="space-y-2">
        {resetOptions.map((option) => (
          <button
            key={option.id}
            onClick={() => setConfirmDialog(option.id)}
            disabled={loading || confirmDialog !== null}
            className="w-full p-4 bg-cream-100 rounded-lg shadow-card hover:shadow-card-hover border border-warmgray-300 hover:border-taupe-600 transition disabled:opacity-50 text-left"
          >
            <p className="font-medium text-warmblack">{option.label}</p>
            <p className="text-sm text-warmgray-600">{option.description}</p>
          </button>
        ))}
      </div>
    </div>
  )
}
