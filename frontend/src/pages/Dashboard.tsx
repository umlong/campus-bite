import { useState } from 'react'
import { useAuthStore } from '../store/auth'
import Preferences from '../components/Preferences'
import IcsUpload from '../components/IcsUpload'
import MealPlan from '../components/MealPlan'
import ShoppingListManager from '../components/ShoppingListManager'
import { WeeklyOptimizer } from '../components/WeeklyOptimizer'
import { FeaturesDashboard } from '../components/FeaturesDashboard'
import { AdvancedFeatures } from '../components/AdvancedFeatures'
import { Phase3Features } from '../components/Phase3Features'
import ResetData from '../components/ResetData'

type Tab = 'preferences' | 'upload' | 'plan' | 'prep' | 'optimize' | 'features' | 'advanced' | 'phase3' | 'reset'

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<Tab>('plan')
  const logout = useAuthStore((s) => s.logout)
  const email = useAuthStore((s) => s.email)

  return (
    <div className="min-h-screen bg-cream-100">
      <nav className="bg-cream-50 shadow-card border-b border-warmgray-300">
        <div className="max-w-6xl mx-auto px-3 md:px-4 py-3 md:py-4 flex flex-col md:flex-row md:justify-between md:items-center gap-3 md:gap-0">
          <h1 className="text-xl md:text-2xl font-bold text-warmblack">Campus Bites</h1>
          <div className="flex items-center gap-3 md:gap-4 text-sm md:text-base">
            <span className="text-warmgray-600 truncate">{email}</span>
            <button
              onClick={logout}
              className="px-3 md:px-4 py-1.5 md:py-2 bg-taupe-700 text-cream-50 rounded-lg hover:bg-taupe-800 text-sm md:text-base transition flex-shrink-0 shadow-card hover:shadow-card-hover"
            >
              Logout
            </button>
          </div>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-3 md:px-4 py-6 md:py-8">
        <div className="flex gap-2 md:gap-3 mb-6 overflow-x-auto pb-2 -mb-2">
          <button
            onClick={() => setActiveTab('plan')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'plan'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Weekly Plan
          </button>
          <button
            onClick={() => setActiveTab('prep')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'prep'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Prep Planner
          </button>
          <button
            onClick={() => setActiveTab('optimize')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'optimize'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Optimize Week
          </button>
          <button
            onClick={() => setActiveTab('features')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'features'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            More Features
          </button>
          <button
            onClick={() => setActiveTab('advanced')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'advanced'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Advanced
          </button>
          <button
            onClick={() => setActiveTab('phase3')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'phase3'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            AI & More
          </button>
          <button
            onClick={() => setActiveTab('preferences')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'preferences'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Preferences
          </button>
          <button
            onClick={() => setActiveTab('upload')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'upload'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Import Calendar
          </button>
          <button
            onClick={() => setActiveTab('reset')}
            className={`px-3 md:px-4 py-2 font-medium text-sm md:text-base whitespace-nowrap rounded-lg transition ${
              activeTab === 'reset'
                ? 'bg-taupe-600 text-cream-50 shadow-card-hover'
                : 'bg-cream-50 text-warmgray-600 shadow-card hover:shadow-card-hover'
            }`}
          >
            Reset Data
          </button>
        </div>

        <div>
          {activeTab === 'preferences' && <Preferences />}
          {activeTab === 'upload' && <IcsUpload />}
          {activeTab === 'plan' && <MealPlan key={activeTab} />}
          {activeTab === 'prep' && <ShoppingListManager />}
          {activeTab === 'optimize' && <WeeklyOptimizer />}
          {activeTab === 'features' && <FeaturesDashboard />}
          {activeTab === 'advanced' && <AdvancedFeatures />}
          {activeTab === 'phase3' && <Phase3Features />}
          {activeTab === 'reset' && <ResetData />}
        </div>
      </div>
    </div>
  )
}
