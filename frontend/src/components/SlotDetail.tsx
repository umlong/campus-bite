import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { useToastStore } from './Toast'
import { Map } from './Map'
import { SkeletonList, SkeletonMap } from './Skeleton'
import { NoRestaurants } from './EmptyState'
import axios from 'axios'
import { format } from 'date-fns'

interface Recommendation {
  restaurant: {
    id: number
    name: string
    lat: number
    lng: number
    cuisine: string
    price_tier: number
    rating: number | null
    rating_count: number | null
    hours: string | null
  }
  score: number
  reason: string
  walk_minutes: number
  breakdown: {
    time_fit: number
    travel_penalty: number
    price_fit: number
    novelty_bonus: number
    quality_bonus: number
  }
}

interface MealWindow {
  id: number
  start: string
  end: string
  available_minutes: number
  can_cook: boolean
  can_pack: boolean
  can_pickup: boolean
  can_dine_in: boolean
  origin_lat?: number
  origin_lng?: number
}

const API_BASE = '/api'

export default function SlotDetail() {
  const { windowId } = useParams<{ windowId: string }>()
  const navigate = useNavigate()
  const token = useAuthStore((s) => s.token)
  const addToast = useToastStore((s) => s.addToast)

  const [window, setWindow] = useState<MealWindow | null>(null)
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [selectedRestaurant, setSelectedRestaurant] = useState<number | null>(null)

  useEffect(() => {
    loadWindowAndRecommendations()
  }, [windowId])

  const loadWindowAndRecommendations = async () => {
    setLoading(true)
    setError('')

    try {
      // Fetch window
      const windowsRes = await axios.get(`${API_BASE}/windows/`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const foundWindow = windowsRes.data.find((w: MealWindow) => w.id === parseInt(windowId!))
      if (foundWindow) {
        setWindow(foundWindow)
      }

      // Fetch recommendations
      const recsRes = await axios.get(
        `${API_BASE}/recommendations/windows/${windowId}/restaurants`,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      )
      setRecommendations(recsRes.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load recommendations')
    } finally {
      setLoading(false)
    }
  }

  const handleChooseRestaurant = async (restaurantId: number) => {
    try {
      await axios.post(
        `${API_BASE}/recommendations/windows/${windowId}/choose-restaurant/${restaurantId}`,
        {},
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      )

      addToast('Restaurant added to your meal plan!', 'success')
      setSelectedRestaurant(restaurantId)
      setTimeout(() => navigate('/dashboard'), 1500)
    } catch (err: any) {
      const message = err.response?.data?.detail || 'Failed to choose restaurant'
      setError(message)
      addToast(message, 'error')
    }
  }

  const handleFeedback = async (restaurantId: number, feedback: 'thumbs_up' | 'thumbs_down') => {
    try {
      await axios.post(
        `${API_BASE}/recommendations/restaurants/${restaurantId}/feedback`,
        { feedback },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      )

      addToast(`Feedback saved - preferences updated!`, 'success')

      // Reload recommendations
      loadWindowAndRecommendations()
    } catch (err: any) {
      addToast('Feedback failed', 'error')
      console.error('Feedback failed:', err)
    }
  }

  const getPriceDisplay = (tier: number) => {
    return '$'.repeat(Math.min(tier, 4))
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-cream-100">
        <div className="max-w-4xl mx-auto px-4 py-8">
          <div className="mb-8">
            <div className="h-8 bg-gray-300 rounded-lg w-1/2 mb-4 animate-pulse" />
            <div className="h-4 bg-gray-300 rounded-lg w-1/3 animate-pulse" />
          </div>
          <SkeletonMap />
          <div className="mt-8 space-y-4">
            <SkeletonList count={3} />
          </div>
        </div>
      </div>
    )
  }

  if (!window) {
    return (
      <div className="min-h-screen bg-cream-100 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-600">{error || 'Meal window not found'}</p>
          <button
            onClick={() => navigate('/dashboard')}
            className="mt-4 px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700"
          >
            Back to Dashboard
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-cream-100">
      <div className="max-w-4xl mx-auto px-3 md:px-4 py-6 md:py-8">
        {/* Header */}
        <div className="mb-6 md:mb-8">
          <button
            onClick={() => navigate('/dashboard')}
            className="text-taupe-600 hover:text-blue-800 mb-3 md:mb-4 text-sm"
          >
            ← Back
          </button>
          <h1 className="text-xl md:text-3xl font-bold mb-2">
            Meal Window – {format(new Date(window.start), 'EEE MMM d, h:mm a')}
          </h1>
          <p className="text-warmgray-600 text-sm md:text-base">
            {window.available_minutes} minutes available •{' '}
            {[
              window.can_cook && 'Cook',
              window.can_pack && 'Pack',
              window.can_pickup && 'Pickup',
              window.can_dine_in && 'Dine-in',
            ]
              .filter(Boolean)
              .join(' • ')}
          </p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded">
            {error}
          </div>
        )}

        {selectedRestaurant && (
          <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded">
            ✓ Restaurant selected! Redirecting...
          </div>
        )}

        {/* Map */}
        {recommendations.length > 0 && (
          <div className="mb-8">
            <h2 className="text-lg font-semibold mb-3">Restaurant Locations</h2>
            <Map
              userLat={window.origin_lat || 42.2791}
              userLng={window.origin_lng || -83.7383}
              restaurants={recommendations.map((r) => r.restaurant)}
              selectedRestaurantId={selectedRestaurant || undefined}
              onRestaurantClick={setSelectedRestaurant}
            />
          </div>
        )}

        {/* Recommendations List */}
        <div className="space-y-4">
          {recommendations.length === 0 ? (
            <NoRestaurants />
          ) : (
            recommendations.map((rec) => (
              <div
                key={rec.restaurant.id}
                className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300 hover:shadow-card-hover transition"
              >
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <h3 className="text-xl font-bold">{rec.restaurant.name}</h3>
                    <p className="text-sm text-warmgray-600">{rec.restaurant.cuisine}</p>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-bold text-taupe-600">
                      {(rec.score * 100).toFixed(0)}%
                    </div>
                    <div className="text-xs text-warmgray-500">match</div>
                  </div>
                </div>

                {/* Why This */}
                <div className="mb-4 p-3 bg-blue-50 border-l-4 border-taupe-600 rounded">
                  <p className="text-sm font-medium">{rec.reason}</p>
                </div>

                {/* Details */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4 text-sm">
                  <div>
                    <span className="text-warmgray-500 block text-xs">Walk</span>
                    <div className="font-semibold">{rec.walk_minutes.toFixed(0)} min</div>
                  </div>
                  <div>
                    <span className="text-warmgray-500 block text-xs">Price</span>
                    <div className="font-semibold">{getPriceDisplay(rec.restaurant.price_tier)}</div>
                  </div>
                  <div>
                    <span className="text-warmgray-500 block text-xs">Rating</span>
                    <div className="font-semibold">
                      {rec.restaurant.rating ? `${rec.restaurant.rating.toFixed(1)}★` : 'N/A'}
                    </div>
                  </div>
                  <div>
                    <span className="text-warmgray-500 block text-xs">Hours</span>
                    <div className="font-semibold text-xs">{rec.restaurant.hours || 'N/A'}</div>
                  </div>
                </div>

                {/* Scoring Breakdown */}
                <div className="mb-4 space-y-2">
                  {Object.entries(rec.breakdown).map(([factor, score]) => (
                    <div key={factor} className="flex justify-between items-center text-xs">
                      <span className="text-warmgray-600 capitalize">{factor.replace(/_/g, ' ')}</span>
                      <div className="w-32 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-taupe-600 h-2 rounded-full"
                          style={{ width: `${score * 100}%` }}
                        ></div>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Actions */}
                <div className="flex flex-col md:flex-row gap-2">
                  <button
                    onClick={() => handleChooseRestaurant(rec.restaurant.id)}
                    disabled={selectedRestaurant !== null}
                    className="flex-1 px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700 disabled:opacity-50 transition text-sm md:text-base"
                  >
                    Choose This
                  </button>
                  <button
                    onClick={() => handleFeedback(rec.restaurant.id, 'thumbs_up')}
                    className="px-4 py-2 md:px-3 bg-warmgray-300 text-warmblack rounded-lg hover:bg-green-200 transition text-lg"
                    title="I like this"
                  >
                    👍
                  </button>
                  <button
                    onClick={() => handleFeedback(rec.restaurant.id, 'thumbs_down')}
                    className="px-4 py-2 md:px-3 bg-warmgray-300 text-warmblack rounded-lg hover:bg-red-200 transition text-lg"
                    title="Not interested"
                  >
                    👎
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
