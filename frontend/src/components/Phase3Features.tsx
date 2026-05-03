import { useState } from "react";
import { useQuery } from "@tanstack/react-query";

type Phase3Tab = "ai-recipes" | "inventory" | "prep" | "realtime" | "fitness" | "chef" | "subscriptions" | "gamification";

export function Phase3Features() {
  const [activeTab, setActiveTab] = useState<Phase3Tab>("ai-recipes");

  return (
    <div className="space-y-6">
      {/* Tab Navigation */}
      <div className="flex gap-2 overflow-x-auto pb-2 border-b">
        {[
          { id: "ai-recipes", label: "🤖 AI Recipes" },
          { id: "inventory", label: "📦 Inventory" },
          { id: "prep", label: "🍳 Prep Templates" },
          { id: "realtime", label: "⏱️ Live Status" },
          { id: "fitness", label: "💪 Fitness Sync" },
          { id: "chef", label: "👨‍🍳 Chef AI" },
          { id: "subscriptions", label: "📅 Subscriptions" },
          { id: "gamification", label: "🎮 Gamification" },
        ].map(({ id, label }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id as Phase3Tab)}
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
        {activeTab === "ai-recipes" && <AIRecipesTab />}
        {activeTab === "inventory" && <InventoryTab />}
        {activeTab === "prep" && <PrepTemplatesTab />}
        {activeTab === "realtime" && <RealtimeTab />}
        {activeTab === "fitness" && <FitnessSyncTab />}
        {activeTab === "chef" && <ChefAITab />}
        {activeTab === "subscriptions" && <SubscriptionsTab />}
        {activeTab === "gamification" && <GamificationTab />}
      </div>
    </div>
  );
}

function AIRecipesTab() {
  const { data, isLoading } = useQuery({
    queryKey: ["ai-recipes"],
    queryFn: async () => {
      const res = await fetch("/api/phase3/recipes/generate", {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      return res.json();
    },
  });

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold">🤖 AI Recipe Generator</h2>
        <button className="px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Generate New
        </button>
      </div>

      {isLoading ? (
        <div className="text-center py-8">Loading recipes...</div>
      ) : data?.recipes ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {data.recipes.map((recipe: any) => (
            <div key={recipe.id} className="bg-cream-100 p-4 rounded-lg border">
              <h3 className="font-semibold text-lg">{recipe.name}</h3>
              <p className="text-sm text-warmgray-600 mb-2">{recipe.description}</p>
              <div className="grid grid-cols-2 gap-2 text-sm mb-3">
                <div>⏱️ {recipe.time_minutes} min</div>
                <div>💰 ${recipe.cost.toFixed(2)}</div>
                <div>📊 {recipe.difficulty}</div>
                <div>⭐ Rating: {recipe.rating?.toFixed(1) || "N/A"}</div>
              </div>
              <div className="space-y-1 text-sm mb-3">
                <div>Calories: {recipe.macros.calories}</div>
                <div>Protein: {recipe.macros.protein}g</div>
              </div>
              <div className="flex gap-2">
                <button className="flex-1 px-2 py-1 bg-taupe-600 text-white rounded-lg text-sm hover:bg-taupe-700">
                  Save
                </button>
                <button className="flex-1 px-2 py-1 bg-yellow-600 text-white rounded-lg text-sm hover:bg-yellow-700">
                  Rate
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-8 text-warmgray-600">No recipes yet. Click "Generate New" to create recipes from your inventory!</div>
      )}
    </div>
  );
}

function InventoryTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold">📦 Inventory Management</h2>
        <button className="px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Add Item
        </button>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="bg-blue-50 p-4 rounded">
          <div className="text-sm text-warmgray-600">Total Items</div>
          <div className="text-3xl font-bold">12</div>
        </div>
        <div className="bg-yellow-50 p-4 rounded">
          <div className="text-sm text-warmgray-600">Expiring Soon</div>
          <div className="text-3xl font-bold">2</div>
        </div>
        <div className="bg-red-50 p-4 rounded">
          <div className="text-sm text-warmgray-600">Expired</div>
          <div className="text-3xl font-bold">0</div>
        </div>
      </div>

      <div>
        <h3 className="font-semibold mb-3">Locations</h3>
        <div className="space-y-2">
          {["🧊 Fridge (8)", "❄️ Freezer (3)", "🗄️ Pantry (1)"].map((loc) => (
            <div key={loc} className="bg-cream-100 p-3 rounded-lg flex justify-between">
              <span>{loc}</span>
              <button className="text-taupe-600 text-sm hover:underline">View</button>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-yellow-50 p-4 rounded">
        <p className="font-semibold mb-2">⚠️ Expiring Soon</p>
        <p className="text-sm">Milk - expires in 2 days</p>
        <p className="text-sm">Spinach - expires in 1 day</p>
      </div>
    </div>
  );
}

function PrepTemplatesTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">🍳 Prep Templates</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[
          { name: "30-Min Chicken Prep", time: 30, rating: 4.8, difficulty: "Easy" },
          { name: "Vegan Meal Prep", time: 45, rating: 4.5, difficulty: "Medium" },
          { name: "Budget Batch Cook", time: 60, rating: 4.7, difficulty: "Easy" },
        ].map((template) => (
          <div key={template.name} className="bg-cream-100 p-4 rounded-lg border">
            <h3 className="font-semibold">{template.name}</h3>
            <div className="grid grid-cols-2 gap-2 text-sm my-2 text-warmgray-600">
              <div>⏱️ {template.time} min</div>
              <div>⭐ {template.rating}</div>
              <div>📊 {template.difficulty}</div>
              <div>👥 Serves 4</div>
            </div>
            <button className="w-full px-3 py-2 bg-taupe-600 text-white rounded-lg text-sm hover:bg-taupe-700">
              View & Use
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

function RealtimeTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">⏱️ Live Restaurant Status</h2>

      <div className="space-y-3">
        {[
          { name: "North Quad Dining", wait: "5 min", status: "✅ Quiet", capacity: "30%" },
          { name: "South Quad Dining", wait: "15 min", status: "🟡 Normal", capacity: "65%" },
          { name: "Central Campus Cafe", wait: "25 min", status: "⚠️ Busy", capacity: "85%" },
        ].map((restaurant) => (
          <div key={restaurant.name} className="bg-cream-100 p-4 rounded-lg border-l-4 border-taupe-600">
            <div className="flex justify-between items-start mb-2">
              <h3 className="font-semibold">{restaurant.name}</h3>
              <span className={`text-sm font-semibold ${
                restaurant.status.includes("Quiet") ? "text-green-600" :
                restaurant.status.includes("Normal") ? "text-yellow-600" : "text-red-600"
              }`}>
                {restaurant.status}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm text-warmgray-600">
              <div>⏳ Wait: {restaurant.wait}</div>
              <div>👥 Capacity: {restaurant.capacity}</div>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-green-50 p-4 rounded">
        <p className="text-sm font-semibold text-green-800">💡 Best time to visit now: North Quad Dining (5 min wait, quiet)</p>
      </div>
    </div>
  );
}

function FitnessSyncTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">💪 Fitness Sync</h2>

      <div className="grid grid-cols-2 gap-4">
        <div className="bg-blue-50 p-4 rounded">
          <div className="text-sm text-warmgray-600">Connected Devices</div>
          <div className="text-3xl font-bold">1</div>
          <button className="mt-2 text-taupe-600 text-sm hover:underline">
            + Add Device
          </button>
        </div>
        <div className="bg-green-50 p-4 rounded">
          <div className="text-sm text-warmgray-600">This Week</div>
          <div className="text-xl font-semibold">Moderate Activity</div>
          <div className="text-sm mt-1">12,500 steps/day avg</div>
        </div>
      </div>

      <div>
        <h3 className="font-semibold mb-3">Connected Accounts</h3>
        <div className="bg-cream-100 p-4 rounded-lg flex justify-between items-center">
          <div>
            <p className="font-medium">Apple Health</p>
            <p className="text-sm text-warmgray-600">Last synced: Today, 8:30 AM</p>
          </div>
          <button className="text-red-600 text-sm hover:underline">Disconnect</button>
        </div>
      </div>

      <div className="bg-blue-50 p-4 rounded">
        <p className="font-semibold mb-2">📈 Nutrition Adjustment</p>
        <p className="text-sm">Based on your moderate activity level, we recommend increasing your meal budget by 15% for better recovery.</p>
      </div>
    </div>
  );
}

function ChefAITab() {
  const [message, setMessage] = useState("");

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">👨‍🍳 Chef AI Assistant</h2>

      <div className="border rounded-lg p-4 h-96 overflow-y-auto bg-cream-100 space-y-3">
        <div className="text-sm">
          <div className="bg-warmgray-300 p-3 rounded-lg inline-block">
            👨‍🍳 Hi! I'm your AI Chef. What would you like to cook today?
          </div>
        </div>
      </div>

      <div className="flex gap-2">
        <input
          type="text"
          placeholder="Ask me anything about cooking..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          className="flex-1 p-2 border rounded"
        />
        <button className="px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Send
        </button>
      </div>

      <div>
        <h3 className="font-semibold mb-2">Quick Tips</h3>
        <div className="space-y-2 text-sm">
          <p>• How to properly season a dish?</p>
          <p>• Best protein sources for vegans?</p>
          <p>• Time-saving cooking techniques?</p>
        </div>
      </div>
    </div>
  );
}

function SubscriptionsTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">📅 Meal Subscriptions</h2>

      <div className="bg-green-50 p-4 rounded">
        <p className="font-semibold mb-1">Active Subscriptions</p>
        <p className="text-2xl font-bold">0</p>
        <button className="mt-3 px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Browse Plans
        </button>
      </div>

      <div>
        <h3 className="font-semibold mb-3">Featured Plans</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            { name: "Budget Weekly", price: "$35", meals: "5 meals", diet: "Omnivore", rating: 4.7 },
            { name: "Keto Plan", price: "$45", meals: "6 meals", diet: "Keto", rating: 4.8 },
          ].map((plan) => (
            <div key={plan.name} className="bg-cream-100 p-4 rounded-lg border">
              <h4 className="font-semibold text-lg">{plan.name}</h4>
              <p className="text-sm text-warmgray-600 mb-2">{plan.diet}</p>
              <div className="flex justify-between items-center mb-3">
                <div>
                  <p className="text-2xl font-bold">{plan.price}</p>
                  <p className="text-sm text-warmgray-600">/week</p>
                </div>
                <div className="text-right">
                  <p className="font-semibold">{plan.meals}</p>
                  <p className="text-sm text-warmgray-600">⭐ {plan.rating}</p>
                </div>
              </div>
              <button className="w-full px-3 py-2 bg-taupe-600 text-white rounded-lg text-sm hover:bg-taupe-700">
                Subscribe
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function GamificationTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">🎮 Gamification</h2>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-purple-50 p-4 rounded-lg text-center">
          <div className="text-3xl font-bold">1250</div>
          <div className="text-sm text-warmgray-600 mt-1">Total Points</div>
        </div>
        <div className="bg-blue-50 p-4 rounded-lg text-center">
          <div className="text-3xl font-bold">8</div>
          <div className="text-sm text-warmgray-600 mt-1">Achievements</div>
        </div>
        <div className="bg-green-50 p-4 rounded-lg text-center">
          <div className="text-3xl font-bold">2</div>
          <div className="text-sm text-warmgray-600 mt-1">Active Challenges</div>
        </div>
        <div className="bg-yellow-50 p-4 rounded-lg text-center">
          <div className="text-3xl font-bold">#47</div>
          <div className="text-sm text-warmgray-600 mt-1">Leaderboard Rank</div>
        </div>
      </div>

      <div>
        <h3 className="font-semibold mb-3">🏆 Recent Achievements</h3>
        <div className="space-y-2">
          {[
            { icon: "🍽️", title: "First Meal", date: "2 weeks ago" },
            { icon: "💰", title: "Budget Master", date: "1 week ago" },
            { icon: "🌮", title: "Culinary Explorer", date: "3 days ago" },
          ].map((ach) => (
            <div key={ach.title} className="bg-cream-100 p-3 rounded-lg flex justify-between">
              <span className="font-medium">{ach.icon} {ach.title}</span>
              <span className="text-sm text-warmgray-600">{ach.date}</span>
            </div>
          ))}
        </div>
      </div>

      <div>
        <h3 className="font-semibold mb-3">📋 Active Challenges</h3>
        <div className="space-y-3">
          {[
            { name: "🌮 Culinary Explorer", progress: 3, target: 5 },
            { name: "💪 Nutrition Champion", progress: 6, target: 10 },
          ].map((challenge) => (
            <div key={challenge.name} className="bg-cream-100 p-3 rounded">
              <p className="font-medium mb-2">{challenge.name}</p>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-gradient-to-r from-blue-400 to-blue-600 h-2 rounded-full"
                  style={{ width: `${(challenge.progress / challenge.target) * 100}%` }}
                />
              </div>
              <p className="text-xs text-warmgray-600 mt-1">
                {challenge.progress} / {challenge.target}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
