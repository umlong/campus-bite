import { useState } from "react";

type FeatureTab = "analytics" | "favorites" | "nutrition" | "search" | "prep" | "export" | "admin" | "slack";

export function FeaturesDashboard() {
  const [activeTab, setActiveTab] = useState<FeatureTab>("analytics");

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-800">
          Advanced features (Analytics, Nutrition, Admin) are demo views. Core app features (Preferences, Calendar, Recommendations) are fully functional.
        </p>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 overflow-x-auto pb-2 border-b">
        {[
          { id: "analytics", label: "Analytics" },
          { id: "favorites", label: "Favorites" },
          { id: "nutrition", label: "Nutrition" },
          { id: "search", label: "Search" },
          { id: "prep", label: "Prep" },
          { id: "export", label: "Export" },
          { id: "admin", label: "Admin" },
          { id: "slack", label: "Slack" },
        ].map(({ id, label }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id as FeatureTab)}
            className={`px-4 py-2 whitespace-nowrap transition ${
              activeTab === id
                ? "border-b-2 border-taupe-600 text-taupe-600 font-medium"
                : "text-warmgray-600 hover:text-warmblack"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div>
        {activeTab === "analytics" && <AnalyticsTab />}
        {activeTab === "favorites" && <FavoritesTab />}
        {activeTab === "nutrition" && <NutritionTab />}
        {activeTab === "search" && <SearchTab />}
        {activeTab === "prep" && <PrepTab />}
        {activeTab === "export" && <ExportTab />}
        {activeTab === "admin" && <AdminTab />}
        {activeTab === "slack" && <SlackTab />}
      </div>
    </div>
  );
}

function AnalyticsTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">Your Statistics</h2>
      <p className="text-warmgray-600 mb-4">This is a demo view. Make meal choices to see real analytics.</p>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Total Spent" value="$0.00" icon="💰" />
        <StatCard label="Meals" value={0} icon="🍽️" />
        <StatCard label="Avg Cost" value="$0.00" icon="💵" />
        <StatCard label="Total Calories" value={0} icon="🔥" />
      </div>
    </div>
  );
}

function FavoritesTab() {
  const [rating, setRating] = useState(5);

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">⭐ Favorites & Reviews</h2>
      <div className="space-y-4">
        <div className="border rounded-lg p-4">
          <h3 className="font-semibold mb-2">Leave a Review</h3>
          <div className="flex items-center gap-2 mb-3">
            {[1, 2, 3, 4, 5].map((star) => (
              <button
                key={star}
                onClick={() => setRating(star)}
                className={`text-2xl ${star <= rating ? "text-yellow-400" : "text-gray-300"}`}
              >
                ★
              </button>
            ))}
          </div>
          <textarea
            placeholder="Add your comment..."
            className="w-full p-2 border rounded-lg text-sm"
            rows={3}
          />
          <button className="mt-2 px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
            Post Review
          </button>
        </div>
      </div>
    </div>
  );
}

function NutritionTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">Nutrition Tracker</h2>
      <p className="text-warmgray-600 mb-4">This is a demo view. Track your nutrition goals with real meal data.</p>
      <div className="space-y-4">
        <NutritionBar label="Calories" current={0} goal={2000} emoji="🔥" />
        <NutritionBar label="Protein" current={0} goal={50} emoji="💪" />
        <NutritionBar label="Fat" current={0} goal={65} emoji="🥑" />
        <NutritionBar label="Carbs" current={0} goal={300} emoji="🌾" />
      </div>
    </div>
  );
}

function SearchTab() {
  const [query, setQuery] = useState("");

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">🔍 Recipe Search</h2>
      <div className="space-y-3">
        <input
          type="text"
          placeholder="Search recipes..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="w-full p-2 border rounded"
        />
        <div className="grid gap-2">
          <label className="flex items-center gap-2">
            <input type="checkbox" />
            <span>Vegetarian</span>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" />
            <span>Vegan</span>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" />
            <span>Gluten-Free</span>
          </label>
        </div>
        <button className="w-full px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Search Recipes
        </button>
      </div>
    </div>
  );
}

function PrepTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">👨‍🍳 Meal Prep Suggestions</h2>
      <div className="space-y-3 border-t pt-4">
        <div className="bg-blue-50 p-4 rounded">
          <h3 className="font-semibold mb-2">Batch Cooking Ideas</h3>
          <p className="text-sm text-warmblack">Cook grilled chicken, roasted veggies, and rice together for 3 meals</p>
          <div className="mt-2 text-sm">
            <p>⏱️ Save 30 minutes</p>
            <p>💰 Save $10.80 (15% off)</p>
          </div>
        </div>
        <button className="w-full px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Get Details
        </button>
      </div>
    </div>
  );
}

function ExportTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">📥 Export & Share</h2>
      <div className="space-y-3">
        <ExportButton format="PDF" icon="📄" />
        <ExportButton format="Calendar (.ics)" icon="📅" />
        <ExportButton format="Shopping List" icon="📋" />
        <button className="w-full px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700">
          📧 Email Weekly Summary
        </button>
      </div>
    </div>
  );
}

function AdminTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">Admin Dashboard</h2>
      <p className="text-warmgray-600 mb-4">This is a demo view. View system metrics and user analytics here.</p>
      <div className="grid grid-cols-2 gap-4">
        <StatCard label="Total Users" value={1} icon="👥" />
        <StatCard label="Active (7d)" value={1} icon="⚡" />
        <StatCard label="Total Spent" value="$0.00" icon="💰" />
        <StatCard label="Avg Meal Cost" value="$0.00" icon="💵" />
      </div>
    </div>
  );
}

function SlackTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <h2 className="text-2xl font-bold">💬 Slack Integration</h2>
      <div className="bg-cream-100 p-4 rounded-lg space-y-2 text-sm">
        <p className="font-semibold">Available Slack Commands:</p>
        <code className="block">/cb-recommend</code>
        <p className="text-warmgray-600">Get meal recommendation</p>
        <hr className="my-2" />
        <code className="block">/cb-shopping</code>
        <p className="text-warmgray-600">View shopping list</p>
        <hr className="my-2" />
        <code className="block">/cb-progress</code>
        <p className="text-warmgray-600">Check nutrition progress</p>
      </div>
      <button className="w-full px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700">
        Connect to Slack
      </button>
    </div>
  );
}

function StatCard({ label, value, icon }: { label: string; value: string | number; icon: string }) {
  return (
    <div className="bg-gradient-to-br from-blue-50 to-indigo-50 p-4 rounded-lg">
      <p className="text-3xl mb-1">{icon}</p>
      <p className="text-sm text-warmgray-600">{label}</p>
      <p className="text-xl font-bold">{value}</p>
    </div>
  );
}

function NutritionBar({
  label,
  current,
  goal,
  emoji,
}: {
  label: string;
  current: number;
  goal: number;
  emoji: string;
}) {
  const percentage = Math.min((current / goal) * 100, 100);
  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span>{emoji} {label}</span>
        <span>{Math.round(percentage)}%</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className="bg-gradient-to-r from-blue-400 to-blue-600 h-2 rounded-full transition-all"
          style={{ width: `${percentage}%` }}
        />
      </div>
      <p className="text-xs text-warmgray-600 mt-1">
        {current} / {goal}
      </p>
    </div>
  );
}

function ExportButton({ format, icon }: { format: string; icon: string }) {
  return (
    <button className="w-full px-4 py-2 bg-cream-100 text-warmblack rounded-lg hover:bg-gray-200 text-left">
      {icon} {format}
    </button>
  );
}
