import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { windowsAPI } from '../api/client'
import { useDataStore } from '../store/data'
import { useToastStore } from './Toast'
import { SkeletonList } from './Skeleton'
import { NoMealWindows } from './EmptyState'
import axios from 'axios'
import { format } from 'date-fns'
import { useAuthStore } from '../store/auth'

export default function MealPlan() {
  const navigate = useNavigate()
  const location = useLocation()
  const token = useAuthStore((s) => s.token)
  const addToast = useToastStore((s) => s.addToast)
  const [loading, setLoading] = useState(false)
  const mealWindows = useDataStore((s) => s.mealWindows)
  const setMealWindows = useDataStore((s) => s.setMealWindows)

  // Load windows when component mounts
  useEffect(() => {
    loadWindows()
  }, [])

  // Reload when navigating back to this page
  useEffect(() => {
    const handleFocus = () => loadWindows()
    window.addEventListener('focus', handleFocus)
    return () => window.removeEventListener('focus', handleFocus)
  }, [])


  const [error, setError] = useState<string>('')

  const loadWindows = async () => {
    setLoading(true)
    setError('')
    try {
      const response = await windowsAPI.list()
      setMealWindows(response.data)
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || err.message || 'Failed to load meal windows'
      setError(errorMsg)
      console.error('Failed to load meal windows', err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <SkeletonList count={3} />
  }

  if (error) {
    return (
      <div className="bg-red-50 p-4 rounded-lg border border-red-300">
        <p className="text-red-700"><strong>Error:</strong> {error}</p>
        <button
          onClick={loadWindows}
          className="mt-3 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
        >
          Try Again
        </button>
      </div>
    )
  }

  if (!mealWindows || mealWindows.length === 0) {
    return <NoMealWindows />
  }

  const handleClearSelection = async (windowId: number) => {
    try {
      await windowsAPI.clearSelection(windowId)
      addToast('Selection cleared', 'success')
      loadWindows()
    } catch (error) {
      addToast('Failed to clear selection', 'error')
    }
  }

  const handleMarkAsPrep = async (windowId: number) => {
    try {
      await windowsAPI.markSelfPrep(windowId)
      addToast('Marked as self-prep meal', 'success')
      loadWindows()
    } catch (error) {
      addToast('Failed to mark as prep', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-bold text-warmblack">Your Meal Plan</h2>

      {mealWindows.map((window) => (
        <div key={window.id} className="bg-cream-50 p-4 md:p-5 rounded-lg shadow-card border border-warmgray-300 hover:shadow-card-hover transition">
          <div className="flex flex-col md:flex-row md:justify-between md:items-start gap-4 md:gap-0 mb-4 md:mb-3">
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-sm md:text-base truncate text-warmblack">
                {format(new Date(window.start), 'EEE MMM d, h:mm a')} -{' '}
                {format(new Date(window.end), 'h:mm a')}
              </p>
              <p className="text-xs md:text-sm text-warmgray-600 mt-1">
                {window.available_minutes} min available
              </p>
            </div>
            <div className="flex gap-2 flex-wrap">
              {!window.is_self_prep && (
                <button
                  onClick={() => navigate(`/meal-slot/${window.id}`)}
                  className="px-4 py-2 bg-taupe-600 text-cream-50 rounded-lg hover:bg-taupe-700 text-xs md:text-sm font-medium transition shadow-card hover:shadow-card-hover"
                >
                  {window.selected_restaurant_id ? 'Change Restaurant' : 'Get Recommendations'}
                </button>
              )}
              {!window.is_self_prep && !window.selected_restaurant_id && (
                <button
                  onClick={() => handleMarkAsPrep(window.id)}
                  className="px-4 py-2 bg-warmgray-400 text-warmblack rounded-lg hover:bg-warmgray-500 text-xs md:text-sm font-medium transition shadow-card hover:shadow-card-hover"
                >
                  Prep Meal
                </button>
              )}
            </div>
          </div>

          {window.selected_restaurant_id && window.selected_restaurant && (
            <div className="mb-4 p-3 bg-green-50 border-l-4 border-green-600 rounded">
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-semibold text-warmblack">{window.selected_restaurant.name}</p>
                  <p className="text-sm text-warmgray-600">{window.selected_restaurant.cuisine}</p>
                </div>
                <button
                  onClick={() => handleClearSelection(window.id)}
                  className="text-xs text-warmgray-500 hover:text-red-600 transition"
                >
                  ✕
                </button>
              </div>
            </div>
          )}

          {window.is_self_prep && (
            <div className="mb-4 p-3 bg-blue-50 border-l-4 border-blue-600 rounded">
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-semibold text-warmblack">Prep Meal</p>
                  <p className="text-sm text-warmgray-600">{window.self_prep_name || 'Self-Prepared Meal'}</p>
                </div>
                <button
                  onClick={() => handleClearSelection(window.id)}
                  className="text-xs text-warmgray-500 hover:text-red-600 transition"
                >
                  ✕
                </button>
              </div>
              <button
                onClick={() => navigate(`/prep-planner/${window.id}`)}
                className="mt-2 text-xs px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 transition"
              >
                Manage Prep
              </button>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {window.can_cook && (
              <span className="px-3 py-1 bg-warmgray-300 text-warmblack rounded-lg text-sm font-medium">
                Cook
              </span>
            )}
            {window.can_pack && (
              <span className="px-3 py-1 bg-warmgray-300 text-warmblack rounded-lg text-sm font-medium">
                Pack
              </span>
            )}
            {window.can_pickup && (
              <span className="px-3 py-1 bg-warmgray-300 text-warmblack rounded-lg text-sm font-medium">
                Pickup
              </span>
            )}
            {window.can_dine_in && (
              <span className="px-3 py-1 bg-warmgray-300 text-warmblack rounded-lg text-sm font-medium">
                Dine-in
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
