import { useState, useEffect } from 'react'
import axios from 'axios'
import { useAuthStore } from '../store/auth'
import { useToastStore } from './Toast'
import ShoppingListModal from './ShoppingListModal'
import { createPortal } from 'react-dom'

const API_BASE = '/api'

export default function ShoppingListManager() {
  const token = useAuthStore((s) => s.token)
  const addToast = useToastStore((s) => s.addToast)

  const [savedLists, setSavedLists] = useState<Array<{id: number; name: string; total_cost: number; best_store: string; created_at: string}>>([])
  const [loading, setLoading] = useState(false)
  const [showShoppingList, setShowShoppingList] = useState(false)
  const [selectedList, setSelectedList] = useState<any>(null)
  const [selectedListIds, setSelectedListIds] = useState<Set<number>>(new Set())
  const [mergedList, setMergedList] = useState<any>(null)
  const [showMerged, setShowMerged] = useState(false)

  useEffect(() => {
    if (token) {
      loadSavedLists()
    }
  }, [token])

  const loadSavedLists = async () => {
    setLoading(true)
    try {
      const response = await axios.get(`${API_BASE}/shopping-lists/`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      setSavedLists(response.data)
    } catch (error: any) {
      if (error.response?.status !== 401) {
        console.error('Failed to load saved lists', error)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleLoadList = async (listId: number) => {
    try {
      console.log('Loading shopping list:', listId, 'Token:', token?.slice(0, 20))
      const response = await axios.get(`${API_BASE}/shopping-lists/${listId}`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      console.log('Response:', response.data)
      if (response.data?.shopping_list_data) {
        setSelectedList(response.data.shopping_list_data)
        setShowShoppingList(true)
        addToast('Shopping list loaded!', 'success')
      } else {
        console.error('No shopping_list_data in response:', response.data)
        addToast('Invalid shopping list data', 'error')
      }
    } catch (error: any) {
      console.error('Failed to load shopping list:', error?.response?.status, error?.message)
      addToast(`Failed to load shopping list: ${error?.response?.status || error?.message}`, 'error')
    }
  }

  const handleDeleteList = async (listId: number) => {
    try {
      console.log('Deleting shopping list:', listId)
      const response = await axios.delete(`${API_BASE}/shopping-lists/${listId}`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      console.log('Delete response:', response.data)
      addToast('Shopping list deleted', 'success')
      loadSavedLists()
    } catch (error: any) {
      console.error('Failed to delete shopping list:', error?.response?.status, error?.message)
      addToast(`Failed to delete: ${error?.response?.status || error?.message}`, 'error')
    }
  }

  const saveMergedList = async (name: string, mergedListData: any) => {
    try {
      console.log('Saving merged list:', name)
      const response = await axios.post(`${API_BASE}/shopping-lists/`, {
        name: name,
        recipe_ids: [],
        servings_map: {},
        shopping_list_data: mergedListData
      }, {
        headers: { Authorization: `Bearer ${token}` }
      })
      console.log('Merged list saved:', response.data)
      addToast(`Merged list "${name}" saved! You can now delete the original lists if desired.`, 'success')

      // Close modal and reload lists
      setShowMerged(false)
      setMergedList(null)
      setSelectedListIds(new Set())
      loadSavedLists()
    } catch (error: any) {
      console.error('Failed to save merged list:', error?.response?.data)
      addToast(`Failed to save merged list: ${error?.message}`, 'error')
    }
  }

  const toggleListSelection = (listId: number) => {
    console.log('Toggling selection for list:', listId)
    const newSelected = new Set(selectedListIds)
    if (newSelected.has(listId)) {
      newSelected.delete(listId)
    } else {
      newSelected.add(listId)
    }
    setSelectedListIds(newSelected)
    console.log('Selected lists now:', newSelected)
  }

  const handleMergeLists = async () => {
    window.alert(`Merging ${selectedListIds.size} lists...`)
    console.log('=== MERGE START ===')
    console.log('Selected list IDs:', Array.from(selectedListIds))
    console.log('Number of lists to merge:', selectedListIds.size)

    if (selectedListIds.size < 2) {
      console.log('Not enough lists selected')
      addToast('Select at least 2 lists to merge', 'warning')
      return
    }

    try {
      console.log('Fetching shopping lists...')
      const listsToMerge = await Promise.all(
        Array.from(selectedListIds).map((id) =>
          axios.get(`${API_BASE}/shopping-lists/${id}`, {
            headers: { Authorization: `Bearer ${token}` }
          })
        )
      )
      console.log('Fetched', listsToMerge.length, 'lists')

      // Merge all shopping list data
      const merged: any = {
        by_category: {},
        total_cost_by_store: {},
        best_store: '',
        allergen_warnings: []
      }

      // Track items by name to consolidate duplicates
      const itemsByCategory: { [category: string]: { [name: string]: any } } = {}

      listsToMerge.forEach((res, idx) => {
        console.log(`Processing list ${idx + 1}:`, res.data)
        const data = res.data.shopping_list_data

        // Merge categories and consolidate duplicate items
        Object.entries(data.by_category || {}).forEach(([category, items]: [string, any]) => {
          if (!itemsByCategory[category]) {
            itemsByCategory[category] = {}
          }

          items.forEach((item: any) => {
            if (itemsByCategory[category][item.name]) {
              // Item already exists - consolidate quantities and prices
              const existing = itemsByCategory[category][item.name]
              existing.quantity_g += item.quantity_g

              // Consolidate prices from different stores
              item.prices.forEach((price: any) => {
                const existingPrice = existing.prices.find((p: any) => p.store === price.store)
                if (!existingPrice) {
                  existing.prices.push(price)
                }
              })
            } else {
              // New item - add it
              itemsByCategory[category][item.name] = {
                ...item,
                quantity_g: item.quantity_g,
                prices: [...(item.prices || [])]
              }
            }
          })
        })

        // Merge costs by store
        Object.entries(data.total_cost_by_store || {}).forEach(([store, cost]: [string, any]) => {
          merged.total_cost_by_store[store] = (merged.total_cost_by_store[store] || 0) + cost
        })

        // Merge allergen warnings
        if (data.allergen_warnings) {
          merged.allergen_warnings.push(...data.allergen_warnings)
        }
      })

      console.log('After merging:', 'Categories:', Object.keys(itemsByCategory), 'Stores:', Object.keys(merged.total_cost_by_store))

      // Convert consolidated items back to array format
      Object.entries(itemsByCategory).forEach(([category, items]: [string, any]) => {
        merged.by_category[category] = Object.values(items)
      })

      // Set best store (lowest total cost store becomes default for viewing)
      const stores = Object.entries(merged.total_cost_by_store).sort((a: any, b: any) => a[1] - b[1])
      merged.best_store = stores.length > 0 ? stores[0][0] : 'Unknown'

      console.log('Best store (cheapest):', merged.best_store)

      // Remove duplicates from allergen warnings
      merged.allergen_warnings = [...new Set(merged.allergen_warnings)]

      console.log('Merged list created, setting state...')
      setMergedList(merged)
      setShowMerged(true)
      console.log('State updated, merged:', merged)
      console.log('showMerged:', true, 'mergedList:', !!merged)

      addToast(`Merged ${selectedListIds.size} shopping lists with consolidated items!`, 'success')
      console.log('=== MERGE COMPLETE ===')
    } catch (error: any) {
      console.error('=== MERGE ERROR ===')
      console.error('Full error:', error)
      console.error('Error response:', error?.response?.data)
      console.error('Error status:', error?.response?.status)
      console.error('Error message:', error?.message)
      addToast(`Failed to merge shopping lists: ${error?.message}`, 'error')
    }
  }

  if (loading) {
    return (
      <div className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300">
        <p className="text-warmgray-600">Loading shopping lists...</p>
      </div>
    )
  }

  if (savedLists.length === 0) {
    return (
      <div className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300">
        <p className="text-warmgray-600">No saved shopping lists yet.</p>
        <p className="text-sm text-warmgray-500 mt-2">Go to Weekly Plan → Select a meal window → Click "Prep Meal" → Generate and save a shopping list to get started.</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-warmblack">My Saved Shopping Lists</h2>
          {selectedListIds.size > 0 && (
            <span className="text-sm font-medium text-taupe-600">{selectedListIds.size} selected</span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {savedLists.map((list) => {
            const isSelected = selectedListIds.has(list.id)
            return (
              <div
                key={list.id}
                className={`p-4 rounded-lg border-2 transition cursor-pointer ${
                  isSelected
                    ? 'bg-taupe-50 border-taupe-600'
                    : 'bg-white border-warmgray-300 hover:shadow-card-hover'
                }`}
                onClick={() => toggleListSelection(list.id)}
              >
                <div className="flex items-start gap-3 mb-3">
                  <input
                    type="checkbox"
                    checked={isSelected}
                    onChange={() => toggleListSelection(list.id)}
                    className="mt-1 w-4 h-4 rounded cursor-pointer"
                    onClick={(e) => e.stopPropagation()}
                  />
                  <div className="flex-1">
                    <h3 className="font-semibold text-warmblack">{list.name}</h3>
                    <div className="space-y-1 text-sm mt-2">
                      <p className="text-warmgray-600">
                        <span className="font-medium text-warmblack">${list.total_cost.toFixed(2)}</span>
                        {' '}at {list.best_store}
                      </p>
                      <p className="text-xs text-warmgray-500">
                        {new Date(list.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="flex gap-2 pt-3 border-t border-warmgray-300">
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleLoadList(list.id)
                    }}
                    className="flex-1 px-2 py-1.5 text-xs font-medium bg-taupe-600 text-white rounded hover:bg-taupe-700 transition"
                  >
                    View
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      handleDeleteList(list.id)
                    }}
                    className="px-2 py-1.5 text-xs font-medium bg-warmgray-300 text-warmblack rounded hover:bg-warmgray-400 transition"
                  >
                    Delete
                  </button>
                </div>
              </div>
            )
          })}
        </div>

        {selectedListIds.size >= 2 && (
          <button
            onClick={handleMergeLists}
            className="mt-6 w-full px-4 py-3 bg-green-600 text-white font-bold rounded-lg hover:bg-green-700 transition"
          >
            Merge {selectedListIds.size} Shopping Lists
          </button>
        )}
      </div>

      {/* Shopping List Modal */}
      {showShoppingList && selectedList ? (
        createPortal(
          <ShoppingListModal
            shoppingList={selectedList}
            onClose={() => {
              console.log('Closing shopping list modal')
              setShowShoppingList(false)
              setSelectedList(null)
            }}
          />,
          document.body
        )
      ) : null}

      {/* Merged Shopping List Modal */}
      {showMerged && mergedList ? (
        createPortal(
          <ShoppingListModal
            shoppingList={mergedList}
            onClose={() => {
              console.log('Closing merged shopping list modal')
              setShowMerged(false)
              setMergedList(null)
              setSelectedListIds(new Set())
            }}
            onSave={() => {
              console.log('Save merged list clicked')
              // Prompt for merged list name
              const mergeName = window.prompt('Enter a name for the merged shopping list:',
                `Merged List (${new Date().toLocaleDateString()})`)
              if (mergeName) {
                saveMergedList(mergeName, mergedList)
              }
            }}
          />,
          document.body
        )
      ) : null}
    </div>
  )
}
