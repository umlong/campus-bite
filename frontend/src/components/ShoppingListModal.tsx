import { useState } from 'react'

interface ShoppingListItem {
  ingredient_id: number
  name: string
  quantity_g: number
  category: string
  prices: Array<{store: string; price_per_unit: number; url: string}>
  best_price: number
}

interface ShoppingListData {
  by_category: {[category: string]: ShoppingListItem[]}
  total_cost_by_store: {[store: string]: number}
  best_store: string
  allergen_warnings: string[]
}

interface ShoppingListModalProps {
  shoppingList: ShoppingListData
  onClose: () => void
  onSave?: () => void
}

export default function ShoppingListModal({ shoppingList, onClose, onSave }: ShoppingListModalProps) {
  const [selectedStore, setSelectedStore] = useState(shoppingList.best_store)
  const [checkedItems, setCheckedItems] = useState<Set<number>>(new Set())

  const toggleItem = (id: number) => {
    const newChecked = new Set(checkedItems)
    if (newChecked.has(id)) {
      newChecked.delete(id)
    } else {
      newChecked.add(id)
    }
    setCheckedItems(newChecked)
  }

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        width: '100vw',
        height: '100vh',
        backgroundColor: 'rgba(0,0,0,0.7)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 99999
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          backgroundColor: 'white',
          borderRadius: '8px',
          boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
          maxWidth: '600px',
          width: '90%',
          maxHeight: '90vh',
          padding: '24px',
          overflowY: 'auto'
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>Shopping List</h2>
          <button
            onClick={onClose}
            style={{ fontSize: '1.5rem', cursor: 'pointer', background: 'none', border: 'none', color: '#999' }}
          >
            ×
          </button>
        </div>

        {/* Allergen Warnings */}
        {shoppingList.allergen_warnings.length > 0 && (
          <div className="p-3 bg-warmgray-300 border border-red-300 rounded-lg text-sm text-warmblack">
            <strong>⚠️ Allergen Warnings:</strong> {shoppingList.allergen_warnings.join(', ')}
          </div>
        )}

        {/* Store Selector */}
        <div className="space-y-2">
          <label className="block text-sm font-medium">Choose a store:</label>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
            {Object.entries(shoppingList.total_cost_by_store).map(([store, total]) => (
              <button
                key={store}
                onClick={() => setSelectedStore(store)}
                className={`p-2 rounded-lg border-2 transition text-center ${
                  selectedStore === store
                    ? 'border-taupe-600 bg-blue-50'
                    : 'border-warmgray-300 hover:border-warmgray-300'
                }`}
              >
                <div className="font-semibold text-sm">{store}</div>
                <div className={`text-sm ${
                  selectedStore === store
                    ? 'text-taupe-700 font-bold'
                    : 'text-warmgray-600'
                }`}>
                  ${total.toFixed(2)}
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* Shopping List by Category */}
        <div className="space-y-4 max-h-96 overflow-y-auto">
          {Object.entries(shoppingList.by_category).map(([category, items]) => (
            <div key={category}>
              <h3 className="font-semibold text-warmblack mb-2 capitalize">{category}</h3>
              <ul className="space-y-2">
                {items.map((item) => {
                  const storePrice = item.prices.find((p) => p.store === selectedStore)
                  const isChecked = checkedItems.has(item.ingredient_id)

                  return (
                    <li key={item.ingredient_id} className="flex items-start gap-2">
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleItem(item.ingredient_id)}
                        className="mt-1 w-4 h-4 rounded-lg cursor-pointer"
                      />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className={`text-sm ${
                              isChecked ? 'line-through text-warmgray-500' : 'text-warmblack'
                            }`}>
                              {item.name}
                            </p>
                            <p className="text-xs text-warmgray-600">{item.quantity_g}g</p>
                          </div>
                          {storePrice && (
                            <a
                              href={storePrice.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-taupe-600 hover:text-blue-800 font-semibold text-sm whitespace-nowrap"
                            >
                              ${storePrice.price_per_unit.toFixed(2)}
                            </a>
                          )}
                        </div>
                      </div>
                    </li>
                  )
                })}
              </ul>
            </div>
          ))}
        </div>

        {/* Total */}
        <div className="border-t pt-4">
          <div className="flex items-center justify-between">
            <span className="text-lg font-bold">Total at {selectedStore}:</span>
            <span className="text-2xl font-bold text-taupe-600">
              ${shoppingList.total_cost_by_store[selectedStore]?.toFixed(2) || '0.00'}
            </span>
          </div>
        </div>

        {/* Action Buttons */}
        <div style={{ display: 'flex', gap: '8px' }}>
          {onSave && (
            <button
              onClick={() => {
                onSave()
                onClose()
              }}
              style={{
                flex: 1,
                padding: '0.5rem 1rem',
                backgroundColor: '#90c695',
                color: 'white',
                borderRadius: '0.5rem',
                border: 'none',
                cursor: 'pointer',
                fontWeight: '500',
                fontSize: '1rem'
              }}
              onMouseOver={(e) => (e.currentTarget.style.backgroundColor = '#7db383')}
              onMouseOut={(e) => (e.currentTarget.style.backgroundColor = '#90c695')}
            >
              Save Shopping List
            </button>
          )}
          <button
            onClick={onClose}
            style={{
              flex: 1,
              padding: '0.5rem 1rem',
              backgroundColor: '#8b7c6e',
              color: 'white',
              borderRadius: '0.5rem',
              border: 'none',
              cursor: 'pointer',
              fontWeight: '500',
              fontSize: '1rem'
            }}
            onMouseOver={(e) => (e.currentTarget.style.backgroundColor = '#7a6d61')}
            onMouseOut={(e) => (e.currentTarget.style.backgroundColor = '#8b7c6e')}
          >
            Done
          </button>
        </div>
      </div>
    </div>
  )
}
