import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";

type AdvancedTab = "notifications" | "personalization" | "social" | "budget" | "goals" | "history" | "accessibility" | "feedback";

export function AdvancedFeatures() {
  const [activeTab, setActiveTab] = useState<AdvancedTab>("notifications");

  return (
    <div className="space-y-6">
      {/* Tab Navigation */}
      <div className="flex gap-2 overflow-x-auto pb-2 border-b">
        {[
          { id: "notifications", label: "🔔 Notifications" },
          { id: "personalization", label: "⚙️ Personalize" },
          { id: "social", label: "👥 Social" },
          { id: "budget", label: "💰 Budget" },
          { id: "goals", label: "🎯 Goals" },
          { id: "history", label: "📜 History" },
          { id: "accessibility", label: "♿ Accessibility" },
          { id: "feedback", label: "👍 Feedback" },
        ].map(({ id, label }) => (
          <button
            key={id}
            onClick={() => setActiveTab(id as AdvancedTab)}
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
        {activeTab === "notifications" && <NotificationsTab />}
        {activeTab === "personalization" && <PersonalizationTab />}
        {activeTab === "social" && <SocialTab />}
        {activeTab === "budget" && <BudgetTab />}
        {activeTab === "goals" && <GoalsTab />}
        {activeTab === "history" && <HistoryTab />}
        {activeTab === "accessibility" && <AccessibilityTab />}
        {activeTab === "feedback" && <FeedbackTab />}
      </div>
    </div>
  );
}

function NotificationsTab() {
  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: async () => {
      const res = await fetch("/api/notifications", {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      return res.json();
    },
  });

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-4">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-2xl font-bold">🔔 Notifications</h2>
        <button className="px-3 py-1 bg-warmgray-300 text-taupe-700 rounded-lg text-sm hover:bg-blue-200">
          Mark All Read
        </button>
      </div>
      <div className="space-y-2">
        {data?.notifications?.slice(0, 5).map((n: any) => (
          <div key={n.id} className="bg-cream-100 p-4 rounded-lg border-l-4 border-taupe-600">
            <div className="flex justify-between items-start">
              <div>
                <p className="font-semibold">{n.title}</p>
                <p className="text-sm text-warmgray-600">{n.message}</p>
              </div>
              <span className="text-xs text-warmgray-500">Just now</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function PersonalizationTab() {
  const [weights, setWeights] = React.useState({
    weight_time: 0.2,
    weight_price: 0.2,
    weight_novelty: 0.2,
    weight_quality: 0.2,
    weight_nutrition: 0.2,
  });

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">⚙️ Personalize Recommendations</h2>
      <div>
        <h3 className="font-semibold mb-3">Recommendation Weights</h3>
        <div className="space-y-3">
          <WeightSlider
            label="Time Fit"
            value={weights.weight_time}
            onChange={(v) => setWeights({ ...weights, weight_time: v })}
            emoji="🕐"
          />
          <WeightSlider
            label="Price"
            value={weights.weight_price}
            onChange={(v) => setWeights({ ...weights, weight_price: v })}
            emoji="💰"
          />
          <WeightSlider
            label="Novelty"
            value={weights.weight_novelty}
            onChange={(v) => setWeights({ ...weights, weight_novelty: v })}
            emoji="✨"
          />
          <WeightSlider
            label="Quality"
            value={weights.weight_quality}
            onChange={(v) => setWeights({ ...weights, weight_quality: v })}
            emoji="⭐"
          />
          <WeightSlider
            label="Nutrition"
            value={weights.weight_nutrition}
            onChange={(v) => setWeights({ ...weights, weight_nutrition: v })}
            emoji="💪"
          />
        </div>
      </div>
      <button className="w-full px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
        Save Preferences
      </button>
    </div>
  );
}

function SocialTab() {
  const [groupName, setGroupName] = React.useState("");

  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">👥 Social Meal Planning</h2>

      <div className="border rounded-lg p-4">
        <h3 className="font-semibold mb-3">Create Group Meal</h3>
        <input
          type="text"
          placeholder="Group name"
          value={groupName}
          onChange={(e) => setGroupName(e.target.value)}
          className="w-full p-2 border rounded-lg mb-2"
        />
        <button className="w-full px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Create Group
        </button>
      </div>

      <div className="border-t pt-4">
        <h3 className="font-semibold mb-3">Public Groups</h3>
        <div className="space-y-2">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-cream-100 p-4 rounded-lg flex justify-between items-center">
              <div>
                <p className="font-medium">Group {i}</p>
                <p className="text-sm text-warmgray-600">5/8 members</p>
              </div>
              <button className="px-3 py-1 bg-warmgray-300 text-taupe-700 rounded-lg text-sm">
                Join
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function BudgetTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">💰 Budget Forecasting</h2>

      <div className="bg-blue-50 p-4 rounded">
        <p className="text-sm text-warmgray-600">March 2026 Forecast</p>
        <p className="text-3xl font-bold text-taupe-600">$385.50</p>
        <div className="mt-2 flex gap-4 text-sm">
          <span>📈 Trend: Stable</span>
          <span>🎯 Goal: $400</span>
        </div>
      </div>

      <div className="border rounded-lg p-4">
        <p className="font-semibold mb-2">Set Budget Goal</p>
        <input type="number" placeholder="$0.00" className="w-full p-2 border rounded-lg mb-2" />
        <button className="w-full px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
          Set Goal
        </button>
      </div>
    </div>
  );
}

function GoalsTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">🎯 Monthly Nutrition Goals</h2>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-1">Target Meals</label>
          <input type="number" defaultValue="60" className="w-full p-2 border rounded" />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Target Calories</label>
          <input type="number" defaultValue="120000" className="w-full p-2 border rounded" />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Target Protein (g)</label>
          <input type="number" defaultValue="3000" className="w-full p-2 border rounded" />
        </div>
      </div>

      <button className="w-full px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700">
        Save Goals
      </button>

      <div className="border-t pt-4">
        <h3 className="font-semibold mb-3">Progress</h3>
        <ProgressBar label="Meals" current={42} target={60} />
        <ProgressBar label="Calories" current={75000} target={120000} />
        <ProgressBar label="Protein" current={2100} target={3000} />
      </div>
    </div>
  );
}

function HistoryTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">📜 Meal History</h2>

      <div className="space-y-2">
        {[1, 2, 3].map((i) => (
          <div key={i} className="bg-cream-100 p-4 rounded">
            <div className="flex justify-between items-start">
              <div>
                <p className="font-medium">Restaurant {i}</p>
                <p className="text-sm text-warmgray-600">Mar {i}, 2026 • $12.50</p>
              </div>
              <p className="text-sm">⭐⭐⭐⭐⭐</p>
            </div>
          </div>
        ))}
      </div>

      <div className="border-t pt-4">
        <h3 className="font-semibold mb-3">Saved Weeks</h3>
        <div className="space-y-2">
          <div className="bg-blue-50 p-4 rounded-lg flex justify-between">
            <span>Beach Vacation Week</span>
            <button className="text-taupe-600 text-sm hover:underline">Replay</button>
          </div>
        </div>
      </div>
    </div>
  );
}

function AccessibilityTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">♿ Accessibility Info</h2>

      <input
        type="text"
        placeholder="Search restaurants..."
        className="w-full p-2 border rounded"
      />

      <div className="bg-cream-100 p-4 rounded-lg space-y-3">
        <h3 className="font-semibold">Restaurant Accessibility</h3>
        <div className="space-y-2">
          <label className="flex items-center gap-2">
            <input type="checkbox" defaultChecked />
            <span>Wheelchair Accessible</span>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" defaultChecked />
            <span>Public Transit</span>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" defaultChecked />
            <span>Vegan Options</span>
          </label>
          <label className="flex items-center gap-2">
            <input type="checkbox" defaultChecked />
            <span>Gluten Free Options</span>
          </label>
        </div>
      </div>
    </div>
  );
}

function FeedbackTab() {
  return (
    <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6 space-y-6">
      <h2 className="text-2xl font-bold">👍 Recommendation Feedback</h2>

      <p className="text-warmgray-600 text-sm">
        Help us improve recommendations by rating them. Your feedback helps personalize future suggestions.
      </p>

      <div className="bg-blue-50 p-4 rounded">
        <p className="font-semibold mb-2">Did you like this recommendation?</p>
        <div className="flex gap-2">
          <button className="flex-1 px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-taupe-600">
            👍 Loved it
          </button>
          <button className="flex-1 px-4 py-2 bg-gray-300 text-warmblack rounded-lg hover:bg-gray-400">
            👎 Not for me
          </button>
        </div>
      </div>
    </div>
  );
}

function WeightSlider({
  label,
  value,
  onChange,
  emoji,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  emoji: string;
}) {
  return (
    <div>
      <div className="flex justify-between items-center mb-1">
        <label className="text-sm font-medium">
          {emoji} {label}
        </label>
        <span className="text-sm font-bold">{Math.round(value * 100)}%</span>
      </div>
      <input
        type="range"
        min="0"
        max="1"
        step="0.05"
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full"
      />
    </div>
  );
}

function ProgressBar({ label, current, target }: { label: string; current: number; target: number }) {
  const percentage = (current / target) * 100;
  return (
    <div className="mb-3">
      <div className="flex justify-between text-sm mb-1">
        <span>{label}</span>
        <span>{Math.round(percentage)}%</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className="bg-gradient-to-r from-blue-400 to-blue-600 h-2 rounded-full transition-all"
          style={{ width: `${Math.min(percentage, 100)}%` }}
        />
      </div>
      <p className="text-xs text-warmgray-600 mt-1">
        {current} / {target}
      </p>
    </div>
  );
}
