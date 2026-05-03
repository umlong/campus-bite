import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { authAPI } from '../api/client'
import { useAuthStore } from '../store/auth'

export default function Signup() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const setAuth = useAuthStore((s) => s.setAuth)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')

    if (password !== confirmPassword) {
      setError('Passwords do not match')
      setLoading(false)
      return
    }

    try {
      const response = await authAPI.signup(email, password)
      setAuth(response.data.access_token, email)
      navigate('/dashboard')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Signup failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-cream-100">
      <div className="max-w-md w-full bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300-hover border border-warmgray-300">
        <h1 className="text-2xl font-bold mb-6 text-center text-warmblack">Campus Bites</h1>
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="p-3 bg-warmgray-300 text-warmblack rounded-lg border border-warmgray-400">
              {error}
            </div>
          )}
          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-4 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack placeholder-warmgray-500 focus:outline-none focus:border-taupe-600"
            required
          />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full px-4 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack placeholder-warmgray-500 focus:outline-none focus:border-taupe-600"
            required
          />
          <input
            type="password"
            placeholder="Confirm Password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="w-full px-4 py-2 border border-warmgray-300 rounded-lg bg-cream-50 text-warmblack placeholder-warmgray-500 focus:outline-none focus:border-taupe-600"
            required
          />
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-taupe-600 text-cream-50 py-2 rounded-lg hover:bg-taupe-700 disabled:opacity-50 font-medium shadow-card hover:shadow-card-hover transition"
          >
            {loading ? 'Signing up...' : 'Sign Up'}
          </button>
        </form>
        <p className="mt-4 text-center text-sm text-warmgray-600">
          Already have an account?{' '}
          <Link to="/login" className="text-taupe-600 hover:underline font-medium">
            Login
          </Link>
        </p>
      </div>
    </div>
  )
}
