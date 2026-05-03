import { create } from 'zustand'

interface AuthStore {
  token: string | null
  email: string | null
  isLoggedIn: boolean
  isLoading: boolean
  setAuth: (token: string, email: string) => void
  logout: () => void
  loadFromLocalStorage: () => void
}

export const useAuthStore = create<AuthStore>((set) => ({
  token: null,
  email: null,
  isLoggedIn: false,
  isLoading: true,

  setAuth: (token: string, email: string) => {
    localStorage.setItem('access_token', token)
    localStorage.setItem('email', email)
    set({ token, email, isLoggedIn: true, isLoading: false })
  },

  logout: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('email')
    set({ token: null, email: null, isLoggedIn: false, isLoading: false })
  },

  loadFromLocalStorage: () => {
    const token = localStorage.getItem('access_token')
    const email = localStorage.getItem('email')
    if (token && email) {
      set({ token, email, isLoggedIn: true, isLoading: false })
    } else {
      set({ isLoading: false })
    }
  },
}))
