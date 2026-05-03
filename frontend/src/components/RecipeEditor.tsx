import { useState } from 'react'
import axios from 'axios'
import { useAuthStore } from '../store/auth'
import { useToastStore } from './Toast'

interface Recipe {
  id: number
  name: string
  prep_minutes: number
  cook_minutes: number
  cost_per_serving: number
  servings: number
  diet: string
  macros: {calories: number; protein: number; fat: number; carbs: number}
}

interface RecipeEditorProps {
  baseRecipe: Recipe
  onSave: () => void
  onCancel: () => void
}

const API_BASE = '/api'

export default function RecipeEditor({ baseRecipe, onSave, onCancel }: RecipeEditorProps) {
  const token = useAuthStore((s) => s.token)
  const addToast = useToastStore((s) => s.addToast)

  const [name, setName] = useState(`${baseRecipe.name} - Custom`)
  const [servings, setServings] = useState(baseRecipe.servings)
  const [loading, setLoading] = useState(false)

  const handleSave = async () => {
    if (!name.trim()) {
      addToast('Please enter a recipe name', 'warning')
      return
    }

    setLoading(true)
    try {
      await axios.post(
        `${API_BASE}/recipes/${baseRecipe.id}/fork`,
        {
          name,
          servings,
          ingredient_adjustments: {},
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      )
      addToast('Recipe variant created!', 'success')
      onSave()
    } catch (error: any) {
      addToast('Failed to create recipe variant', 'error')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-cream-50 rounded-lg shadow-xl max-w-md w-full p-6 space-y-4">
        <h2 className="text-xl font-bold">Create Recipe Variant</h2>

        {/* Name Input */}
        <div>
          <label className="block text-sm font-medium text-warmblack mb-1">
            Recipe Name
          </label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full px-3 py-2 border border-warmgray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-600"
            placeholder="e.g., Extra Spicy Chicken & Rice"
          />
        </div>

        {/* Servings Input */}
        <div>
          <label className="block text-sm font-medium text-warmblack mb-1">
            Servings (Base: {baseRecipe.servings})
          </label>
          <input
            type="number"
            min="1"
            max="10"
            value={servings}
            onChange={(e) => setServings(parseInt(e.target.value) || 1)}
            className="w-full px-3 py-2 border border-warmgray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-600"
          />
        </div>

        {/* Info */}
        <div className="bg-blue-50 p-3 rounded-lg text-sm text-taupe-700">
          <p className="font-medium mb-1">Base Recipe: {baseRecipe.name}</p>
          <p>Cook time: {baseRecipe.cook_minutes} min | Cost: ${baseRecipe.cost_per_serving.toFixed(2)}/serving</p>
        </div>

        {/* Buttons */}
        <div className="flex gap-3 pt-4">
          <button
            onClick={onCancel}
            className="flex-1 px-4 py-2 bg-gray-200 text-gray-800 rounded-lg hover:bg-gray-300 transition font-medium"
            disabled={loading}
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="flex-1 px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700 transition font-medium disabled:opacity-50"
            disabled={loading}
          >
            {loading ? 'Creating...' : 'Save Variant'}
          </button>
        </div>
      </div>
    </div>
  )
}
