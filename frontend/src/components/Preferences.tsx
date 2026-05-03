import { useState, useEffect } from 'react'
import { preferencesAPI } from '../api/client'
import { useDataStore } from '../store/data'

interface PreferenceFormData {
  timezone?: string
  budget_per_meal?: number
  diet?: string
  allergens?: string
  max_walk_minutes?: number
  has_kitchen?: boolean
}

export default function Preferences() {
  const [loading, setLoading] = useState(false)
  const [saved, setSaved] = useState(false)
  const preferences = useDataStore((s) => s.preferences)
  const setPreferences = useDataStore((s) => s.setPreferences)
  const [formData, setFormData] = useState<PreferenceFormData>(preferences || {})

  useEffect(() => {
    loadPreferences()
  }, [])

  const loadPreferences = async () => {
    try {
      const response = await preferencesAPI.get()
      setPreferences(response.data)
      setFormData(response.data)
    } catch (error) {
      console.error('Failed to load preferences', error)
    }
  }

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value, type } = e.target
    const finalValue = type === 'checkbox' ? (e.target as HTMLInputElement).checked : value
    setFormData({ ...formData, [name]: finalValue })
    setSaved(false)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)

    try {
      const response = await preferencesAPI.update(formData)
      setPreferences(response.data)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (error) {
      console.error('Failed to save preferences', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300">
      <h2 className="text-xl font-bold mb-6 text-warmblack">Your Preferences</h2>

      {saved && (
        <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded-lg border border-warmgray-400">
          Preferences saved successfully!
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-1 text-warmblack">Timezone</label>
            <input
              type="text"
              name="timezone"
              value={formData?.timezone || ''}
              onChange={handleChange}
              className="w-full px-3 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack focus:outline-none focus:border-taupe-600"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-1 text-warmblack">Budget per Meal ($)</label>
            <input
              type="number"
              name="budget_per_meal"
              value={formData?.budget_per_meal || 0}
              onChange={handleChange}
              step="0.01"
              className="w-full px-3 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack focus:outline-none focus:border-taupe-600"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-1 text-warmblack">Diet</label>
            <select
              name="diet"
              value={formData?.diet || ''}
              onChange={handleChange}
              className="w-full px-3 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack focus:outline-none focus:border-taupe-600"
            >
              <option value="omnivore">Omnivore</option>
              <option value="vegetarian">Vegetarian</option>
              <option value="vegan">Vegan</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1 text-warmblack">Max Walk Time (min)</label>
            <input
              type="number"
              name="max_walk_minutes"
              value={formData?.max_walk_minutes || 0}
              onChange={handleChange}
              className="w-full px-3 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack focus:outline-none focus:border-taupe-600"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1 text-warmblack">Allergens (comma-separated)</label>
          <input
            type="text"
            name="allergens"
            value={formData?.allergens || ''}
            onChange={handleChange}
            className="w-full px-3 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack focus:outline-none focus:border-taupe-600"
          />
        </div>

        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            name="has_kitchen"
            checked={formData?.has_kitchen || false}
            onChange={handleChange}
            className="w-4 h-4 accent-taupe-600"
          />
          <label className="text-sm font-medium text-warmblack">I have access to a kitchen</label>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full bg-taupe-600 text-cream-50 py-2 rounded-lg hover:bg-taupe-700 disabled:opacity-50 font-medium shadow-card hover:shadow-card-hover transition"
        >
          {loading ? 'Saving...' : 'Save Preferences'}
        </button>
      </form>
    </div>
  )
}
