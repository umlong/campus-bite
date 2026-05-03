import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { createPortal } from 'react-dom'
import axios from 'axios'
import { useAuthStore } from '../store/auth'
import { useToastStore } from './Toast'
import RecipeEditor from './RecipeEditor'
import ShoppingListModal from './ShoppingListModal'
import SaveShoppingListModal from './SaveShoppingListModal'
import { SkeletonList } from './Skeleton'
import { EmptyState } from './EmptyState'
import { format } from 'date-fns'

interface Recipe {
  id: number
  name: string
  prep_minutes: number
  cook_minutes: number
  cost_per_serving: number
  servings: number
  diet: string
  macros: {calories: number; protein: number; fat: number; carbs: number}
  allergen_conflicts: string[]
}

const API_BASE = '/api'

interface MealWindow {
  id: number
  start: string
  end: string
  available_minutes: number
}

export default function PrepPlanner() {
  const { windowId } = useParams<{ windowId: string }>()
  const navigate = useNavigate()
  const token = useAuthStore((s) => s.token)
  const addToast = useToastStore((s) => s.addToast)

  const [mealWindow, setMealWindow] = useState<MealWindow | null>(null)
  const [recipes, setRecipes] = useState<Recipe[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedRecipes, setSelectedRecipes] = useState<Map<number, number>>(new Map())
  const [showRecipeEditor, setShowRecipeEditor] = useState(false)
  const [editingRecipe, setEditingRecipe] = useState<Recipe | null>(null)
  const [showShoppingList, setShowShoppingList] = useState(false)
  const [shoppingList, setShoppingList] = useState<any>(null)
  const [savedLists, setSavedLists] = useState<Array<{id: number, name: string, total_cost: number}>>([])
  const [showSaveModal, setShowSaveModal] = useState(false)
  const [saveName, setSaveName] = useState('')

  useEffect(() => {
    if (token) {
      loadWindowAndRecipes()
      loadSavedLists()
    }
  }, [windowId, token])

  const loadWindowAndRecipes = async () => {
    setLoading(true)
    try {
      // Load meal window
      const windowsRes = await axios.get(`${API_BASE}/windows/`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const found = windowsRes.data.find((w: MealWindow) => w.id === parseInt(windowId!))
      if (found) {
        setMealWindow(found)
      }

      // Load recipes
      const response = await axios.get(`${API_BASE}/recipes/window/${windowId}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setRecipes(response.data)
    } catch (error: any) {
      addToast('Failed to load recipes', 'error')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const loadSavedLists = async () => {
    try {
      const response = await axios.get(`${API_BASE}/shopping-lists/`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      setSavedLists(response.data)
    } catch (error: any) {
      if (error.response?.status !== 401) {
        console.error('Failed to load saved lists', error)
      }
    }
  }

  const handleSaveShoppingList = async () => {
    if (!saveName.trim()) {
      addToast('Please enter a name', 'error')
      return
    }
    try {
      await axios.post(`${API_BASE}/shopping-lists/`, {
        name: saveName,
        recipe_ids: Array.from(selectedRecipes.keys()),
        servings_map: Object.fromEntries(selectedRecipes),
        shopping_list_data: shoppingList
      }, { headers: { Authorization: `Bearer ${token}` } })
      addToast('Shopping list saved!', 'success')
      setSaveName('')
      setShowSaveModal(false)
      loadSavedLists()
    } catch (error) {
      addToast('Failed to save shopping list', 'error')
      console.error(error)
    }
  }

  const handleLoadSavedList = async (listId: number) => {
    try {
      const response = await axios.get(`${API_BASE}/shopping-lists/${listId}`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      setShoppingList(response.data.shopping_list_data)
      setShowShoppingList(true)
      addToast('Shopping list loaded!', 'success')
    } catch (error: any) {
      addToast('Failed to load shopping list', 'error')
      console.error(error)
    }
  }

  const handleDeleteSavedList = async (listId: number) => {
    try {
      await axios.delete(`${API_BASE}/shopping-lists/${listId}`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      addToast('Shopping list deleted', 'success')
      loadSavedLists()
    } catch (error) {
      addToast('Failed to delete shopping list', 'error')
      console.error(error)
    }
  }

  const toggleRecipeSelection = (recipeId: number, servings: number) => {
    const newSelected = new Map(selectedRecipes)
    if (newSelected.has(recipeId)) {
      newSelected.delete(recipeId)
    } else {
      newSelected.set(recipeId, servings)
    }
    setSelectedRecipes(newSelected)
  }

  const handleGenerateShoppingList = async () => {
    if (selectedRecipes.size === 0) {
      addToast('Please select recipes first', 'warning')
      return
    }

    try {
      const servingsMap = Object.fromEntries(selectedRecipes)
      const response = await axios.post(
        `${API_BASE}/recipes/shopping-list`,
        {
          recipe_ids: Array.from(selectedRecipes.keys()),
          servings_map: servingsMap,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      )
      console.log('Shopping list response:', response.data)
      setShoppingList(response.data)
      setShowShoppingList(true)
      addToast('Shopping list generated!', 'success')
    } catch (error: any) {
      addToast('Failed to generate shopping list', 'error')
      console.error(error)
    }
  }

  const handleForkRecipe = (recipe: Recipe) => {
    setEditingRecipe(recipe)
    setShowRecipeEditor(true)
  }

  const handleRecipeVariantCreated = () => {
    setShowRecipeEditor(false)
    setEditingRecipe(null)
    addToast('Recipe variant created!', 'success')
  }

  const renderContent = () => {
    if (loading) {
      return <SkeletonList count={3} />
    }

    if (recipes.length === 0) {
      return (
        <EmptyState
          icon="🍳"
          title="No recipes available"
          description="No recipes match your dietary preferences for this meal window."
        />
      )
    }

    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold">Select Recipes for Prep</h2>
          <div className="text-sm text-warmgray-600">
            {selectedRecipes.size} selected
          </div>
        </div>

        {/* Saved Shopping Lists */}
        {savedLists.length > 0 && (
          <div className="bg-cream-50 p-4 rounded-lg border border-warmgray-300">
            <h3 className="font-semibold mb-3">Saved Shopping Lists</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
              {savedLists.map(list => (
                <div key={list.id} className="bg-white p-3 rounded-lg border border-warmgray-300">
                  <p className="font-medium text-sm mb-1">{list.name}</p>
                  <p className="text-xs text-warmgray-600 mb-2">${list.total_cost.toFixed(2)}</p>
                  <div className="flex gap-1">
                    <button
                      onClick={() => handleLoadSavedList(list.id)}
                      className="flex-1 px-2 py-1 text-xs bg-taupe-600 text-white rounded hover:bg-taupe-700 transition"
                    >
                      Load
                    </button>
                    <button
                      onClick={() => handleDeleteSavedList(list.id)}
                      className="px-2 py-1 text-xs bg-warmgray-300 text-warmblack rounded hover:bg-warmgray-400 transition"
                    >
                      ✕
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      {/* Recipe Cards */}
      <div className="space-y-3">
        {recipes.map((recipe) => {
          const isSelected = selectedRecipes.has(recipe.id)
          const servings = selectedRecipes.get(recipe.id) || recipe.servings

          return (
            <div
              key={recipe.id}
              className={`bg-cream-50 p-4 rounded-lg border-2 transition cursor-pointer ${
                isSelected
                  ? 'border-taupe-600 shadow-card-hover'
                  : 'border-warmgray-300 hover:border-warmgray-300'
              }`}
              onClick={() => toggleRecipeSelection(recipe.id, servings)}
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <h3 className="font-semibold text-lg">{recipe.name}</h3>
                  <p className="text-sm text-warmgray-600">{recipe.diet}</p>
                </div>
                <input
                  type="checkbox"
                  checked={isSelected}
                  onChange={() => toggleRecipeSelection(recipe.id, servings)}
                  className="w-5 h-5 rounded"
                  onClick={(e) => e.stopPropagation()}
                />
              </div>

              {/* Recipe Details Grid */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-3 text-sm">
                <div>
                  <span className="text-warmgray-500 text-xs block">Prep Time</span>
                  <div className="font-semibold">{recipe.prep_minutes} min</div>
                </div>
                <div>
                  <span className="text-warmgray-500 text-xs block">Cost</span>
                  <div className="font-semibold">${recipe.cost_per_serving.toFixed(2)}</div>
                </div>
                <div>
                  <span className="text-warmgray-500 text-xs block">Calories</span>
                  <div className="font-semibold">{recipe.macros?.calories ?? 0}</div>
                </div>
                <div>
                  <span className="text-warmgray-500 text-xs block">Protein</span>
                  <div className="font-semibold">{recipe.macros?.protein ?? 0}g</div>
                </div>
              </div>

              {/* Allergen Warnings */}
              {recipe.allergen_conflicts.length > 0 && (
                <div className="mb-3 p-2 bg-warmgray-300 border border-red-300 rounded-lg text-xs text-warmblack">
                  ⚠️ Contains: {recipe.allergen_conflicts.join(', ')}
                </div>
              )}

              {/* Actions */}
              <div className="flex gap-2">
                {isSelected && (
                  <div className="flex-1">
                    <label className="text-xs text-warmgray-600">Servings</label>
                    <input
                      type="number"
                      min="1"
                      value={servings}
                      onChange={(e) => {
                        const newServings = parseInt(e.target.value) || 1
                        const newSelected = new Map(selectedRecipes)
                        newSelected.set(recipe.id, newServings)
                        setSelectedRecipes(newSelected)
                      }}
                      onClick={(e) => e.stopPropagation()}
                      className="w-full px-2 py-1 border rounded-lg text-sm"
                    />
                  </div>
                )}
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    handleForkRecipe(recipe)
                  }}
                  className="px-3 py-2 text-sm bg-cream-100 hover:bg-gray-200 rounded-lg transition"
                  title="Create custom variant"
                >
                  Fork
                </button>
              </div>
            </div>
          )
        })}
      </div>

      {/* Action Buttons */}
      {selectedRecipes.size > 0 && (
        <button
          onClick={handleGenerateShoppingList}
          className="w-full px-4 py-3 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700 font-medium transition"
        >
          Generate Shopping List ({selectedRecipes.size} recipes)
        </button>
      )}

      {/* Recipe Editor Modal */}
      {showRecipeEditor && editingRecipe && (
        <RecipeEditor
          baseRecipe={editingRecipe}
          onSave={handleRecipeVariantCreated}
          onCancel={() => setShowRecipeEditor(false)}
        />
      )}

      </div>
    )
  }

  return (
    <div className="min-h-screen bg-cream-100">
      <nav className="bg-cream-50 shadow-card border-b border-warmgray-300">
        <div className="max-w-4xl mx-auto px-4 py-4 flex justify-between items-center">
          <button
            onClick={() => navigate('/dashboard')}
            className="px-4 py-2 bg-warmgray-300 text-warmblack rounded-lg hover:bg-warmgray-400 text-sm font-medium transition"
          >
            ← Back to Meal Plan
          </button>
          {mealWindow && (
            <div className="text-sm text-warmgray-600">
              {format(new Date(mealWindow.start), 'EEE MMM d, h:mm a')} - {format(new Date(mealWindow.end), 'h:mm a')}
            </div>
          )}
        </div>
      </nav>

      <div className="max-w-4xl mx-auto px-4 py-8">
        {renderContent()}
      </div>

      {/* Shopping List Modal */}
      {(() => {
        if (showShoppingList && shoppingList) {
          return createPortal(
            <ShoppingListModal
              shoppingList={shoppingList}
              onClose={() => {
                console.log('🛒 Modal closing...')
                setShowShoppingList(false)
              }}
              onSave={() => setShowSaveModal(true)}
            />,
            document.body
          )
        }
        return null
      })()}

      {/* Save Shopping List Modal */}
      {(() => {
        if (showSaveModal) {
          return createPortal(
            <SaveShoppingListModal
              saveName={saveName}
              setSaveName={setSaveName}
              onSave={handleSaveShoppingList}
              onCancel={() => setShowSaveModal(false)}
            />,
            document.body
          )
        }
        return null
      })()}
    </div>
  )
}
