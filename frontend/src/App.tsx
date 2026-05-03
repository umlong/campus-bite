import { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useAuthStore } from './store/auth'
import { ToastContainer } from './components/Toast'
import Login from './pages/Login'
import Signup from './pages/Signup'
import Dashboard from './pages/Dashboard'
import SlotDetail from './components/SlotDetail'
import PrepPlanner from './components/PrepPlanner'
import PrivateRoute from './components/PrivateRoute'

const queryClient = new QueryClient()

function App() {
  const loadFromLocalStorage = useAuthStore((s) => s.loadFromLocalStorage)

  useEffect(() => {
    loadFromLocalStorage()
  }, [])

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <ToastContainer />
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route element={<PrivateRoute />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/meal-slot/:windowId" element={<SlotDetail />} />
            <Route path="/prep-planner/:windowId" element={<PrepPlanner />} />
          </Route>
          <Route path="/" element={<Navigate to="/dashboard" />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App
