import { create } from 'zustand'

interface Preferences {
  timezone: string
  budget_per_meal: number
  diet: string
  allergens: string
  max_walk_minutes: number
  has_kitchen: boolean
  home_lat: number | null
  home_lng: number | null
}

interface Restaurant {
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

interface MealWindow {
  id: number
  week_start: string
  start: string
  end: string
  origin_lat: number | null
  origin_lng: number | null
  destination_lat: number | null
  destination_lng: number | null
  available_minutes: number
  can_cook: boolean
  can_pack: boolean
  can_pickup: boolean
  can_dine_in: boolean
  selected_restaurant_id: number | null
  selected_restaurant: Restaurant | null
  is_self_prep: boolean
  self_prep_name?: string
}

interface DataStore {
  preferences: Preferences | null
  mealWindows: MealWindow[]
  setPreferences: (prefs: Preferences) => void
  setMealWindows: (windows: MealWindow[]) => void
  isLoading: boolean
  setIsLoading: (loading: boolean) => void
  error: string | null
  setError: (error: string | null) => void
}

const defaultPreferences: Preferences = {
  timezone: 'America/Detroit',
  budget_per_meal: 15,
  diet: 'omnivore',
  allergens: '',
  max_walk_minutes: 15,
  has_kitchen: true,
  home_lat: null,
  home_lng: null,
}

export const useDataStore = create<DataStore>((set) => ({
  preferences: defaultPreferences,
  mealWindows: [],
  setPreferences: (prefs) => set({ preferences: prefs }),
  setMealWindows: (windows) => set({ mealWindows: windows }),
  isLoading: false,
  setIsLoading: (loading) => set({ isLoading: loading }),
  error: null,
  setError: (error) => set({ error }),
}))
