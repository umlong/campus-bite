import { Navigate, Outlet } from 'react-router-dom'
import { useAuthStore } from '../store/auth'

export default function PrivateRoute() {
  const isLoggedIn = useAuthStore((s) => s.isLoggedIn)
  const isLoading = useAuthStore((s) => s.isLoading)

  if (isLoading) {
    return <div className="flex items-center justify-center h-screen">Loading...</div>
  }

  return isLoggedIn ? <Outlet /> : <Navigate to="/login" />
}
