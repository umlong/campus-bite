import { useState, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { format, startOfWeek, addDays } from "date-fns";
import { useAuthStore } from "../store/auth";

interface OptimizationResult {
  status: "success" | "partial" | "failed";
  plan: { [key: number]: number };
  total_cost: number;
  satisfaction: number;
  message: string;
}

interface Restaurant {
  id: number;
  name: string;
}

interface RestaurantMenu {
  [key: number]: {
    name: string;
    items: string[];
  };
}

interface MealWindow {
  id: number;
  start: string;
  end: string;
}

interface MealWindowMap {
  [key: number]: MealWindow;
}

export function WeeklyOptimizer() {
  const token = useAuthStore((s) => s.token)
  const [weekStart, setWeekStart] = useState<Date>(
    startOfWeek(new Date())
  );
  const [targetBudget, setTargetBudget] = useState<number | null>(null);
  const [result, setResult] = useState<OptimizationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [restaurants, setRestaurants] = useState<RestaurantMenu>({});
  const [mealWindows, setMealWindows] = useState<MealWindowMap>({});

  const optimizeMutation = useMutation({
    mutationFn: async () => {
      setLoading(true);
      const params = new URLSearchParams();
      params.append("week_start", format(weekStart, "yyyy-MM-dd"));
      if (targetBudget) {
        params.append("target_budget", targetBudget.toString());
      }

      const response = await fetch(`/api/recipes/optimize/week?${params}`, {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        console.error("Backend error:", data);
        throw new Error(data?.detail || "Failed to optimize week");
      }

      setResult(data);
      return data;
    },
    onError: (error) => {
      console.error("Optimization failed:", error);
      setResult({
        status: "failed",
        plan: {},
        total_cost: 0,
        satisfaction: 0,
        message: error instanceof Error ? error.message : "Unknown error",
      });
    },
    onSettled: () => {
      setLoading(false);
    },
  });

  const handleOptimize = () => {
    optimizeMutation.mutate();
  };

  const handlePreviousWeek = () => {
    setWeekStart(addDays(weekStart, -7));
    setResult(null);
  };

  const handleNextWeek = () => {
    setWeekStart(addDays(weekStart, 7));
    setResult(null);
  };

  useEffect(() => {
    const fetchMealWindows = async () => {
      if (!token) return;
      try {
        const response = await fetch("/api/windows/", {
          headers: {
            "Authorization": `Bearer ${token}`,
          },
        });
        const data = await response.json();
        const windowMap: MealWindowMap = {};
        data.forEach((window: MealWindow) => {
          windowMap[window.id] = window;
        });
        setMealWindows(windowMap);
      } catch (error) {
        console.error("Failed to fetch meal windows:", error);
      }
    };

    fetchMealWindows();
  }, [token]);

  useEffect(() => {
    const fetchRestaurants = async () => {
      if (!result || !token) return;
      try {
        const windowIds = Object.keys(result.plan);
        const restaurantMap: RestaurantMenu = {};

        for (const windowId of windowIds) {
          const response = await fetch(`/api/recommendations/windows/${windowId}/restaurants`, {
            headers: {
              "Authorization": `Bearer ${token}`,
            },
          });
          const data = await response.json();
          data.forEach((item: any) => {
            const menuItems = item.restaurant.menu_items
              ? JSON.parse(item.restaurant.menu_items)
              : [];
            restaurantMap[item.restaurant.id] = {
              name: item.restaurant.name,
              items: menuItems,
            };
          });
        }
        setRestaurants(restaurantMap);
      } catch (error) {
        console.error("Failed to fetch restaurants:", error);
      }
    };

    fetchRestaurants();
  }, [result, token]);

  const handleApplyOptimization = async () => {
    if (!result || !token) return;

    try {
      setLoading(true);
      // Apply each recommendation
      for (const [windowId, restaurantId] of Object.entries(result.plan)) {
        await fetch(`/api/recommendations/windows/${windowId}/choose-restaurant/${restaurantId}`, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${token}`,
          },
        });
      }
      alert(`✅ Applied optimization! ${Object.keys(result.plan).length} meals updated.`);
      setResult(null);
    } catch (error) {
      console.error("Failed to apply optimization:", error);
      alert("❌ Failed to apply optimization");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Week Selection */}
      <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6">
        <h2 className="text-2xl font-bold mb-4">Weekly Meal Optimizer</h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <div>
            <label className="block text-sm font-medium text-warmblack mb-2">
              Week Starting
            </label>
            <div className="flex items-center gap-2">
              <button
                onClick={handlePreviousWeek}
                className="px-3 py-2 bg-gray-200 rounded-lg hover:bg-gray-300"
              >
                ←
              </button>
              <input
                type="date"
                value={format(weekStart, "yyyy-MM-dd")}
                onChange={(e) => setWeekStart(new Date(e.target.value))}
                className="flex-1 px-3 py-2 border border-warmgray-300 rounded-lg"
              />
              <button
                onClick={handleNextWeek}
                className="px-3 py-2 bg-gray-200 rounded-lg hover:bg-gray-300"
              >
                →
              </button>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-warmblack mb-2">
              Target Budget (Optional)
            </label>
            <input
              type="number"
              value={targetBudget ?? ""}
              onChange={(e) =>
                setTargetBudget(e.target.value ? parseFloat(e.target.value) : null)
              }
              placeholder="Leave empty for no limit"
              className="w-full px-3 py-2 border border-warmgray-300 rounded-lg"
              step="0.01"
              min="0"
            />
          </div>

          <div className="flex items-end">
            <button
              onClick={handleOptimize}
              disabled={loading}
              className="w-full px-6 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700 disabled:bg-gray-400"
            >
              {loading ? "Optimizing..." : "Optimize Week"}
            </button>
          </div>
        </div>
      </div>

      {/* Results */}
      {result && (
        <div className="bg-cream-50 rounded-lg shadow-card border border-warmgray-300 p-6">
          <div className="mb-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-xl font-bold">Optimization Results</h3>
              <span
                className={`px-3 py-1 rounded-full text-sm font-medium ${
                  result.status === "success"
                    ? "bg-warmgray-300 text-green-800"
                    : result.status === "partial"
                    ? "bg-warmgray-300 text-yellow-800"
                    : "bg-warmgray-300 text-red-800"
                }`}
              >
                {result.status.toUpperCase()}
              </span>
            </div>

            <p className="text-warmgray-600 mb-4">{result.message}</p>

            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-6">
              <div className="bg-blue-50 p-4 rounded-lg">
                <p className="text-sm text-warmgray-600">Total Cost</p>
                <p className="text-2xl font-bold text-taupe-600">
                  ${result.total_cost.toFixed(2)}
                </p>
              </div>
              <div className="bg-green-50 p-4 rounded-lg">
                <p className="text-sm text-warmgray-600">Satisfaction Score</p>
                <p className="text-2xl font-bold text-green-600">
                  {(result.satisfaction * 100).toFixed(0)}%
                </p>
              </div>
              <div className="bg-purple-50 p-4 rounded-lg">
                <p className="text-sm text-warmgray-600">Meals Planned</p>
                <p className="text-2xl font-bold text-purple-600">
                  {Object.keys(result.plan).length}
                </p>
              </div>
            </div>
          </div>

          {/* Plan Details */}
          {Object.keys(result.plan).length > 0 && (
            <div>
              <h4 className="text-lg font-semibold mb-4">Recommended Plan</h4>
              <div className="space-y-3">
                {Object.entries(result.plan).map(([windowId, restaurantId], index) => {
                  const restId = parseInt(restaurantId as string);
                  const restaurant = restaurants[restId];
                  const restaurantName = restaurant?.name || `Restaurant ${restaurantId}`;
                  const menuItems = restaurant?.items || [];
                  const windowIdNum = parseInt(windowId);
                  const window = mealWindows[windowIdNum];
                  const mealTime = window ? format(new Date(window.start), "EEE MMM d, h:mm a") : `Meal ${windowIdNum}`;

                  return (
                    <div
                      key={windowId}
                      className="border-2 border-warmgray-300 rounded-lg p-4 hover:border-taupe-400 hover:bg-cream-100 transition"
                    >
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <p className="font-bold text-lg text-warmblack">
                            {mealTime}
                          </p>
                          <p className="text-base font-semibold text-taupe-600 mt-1">
                            📍 {restaurantName}
                          </p>
                          {menuItems.length > 0 && (
                            <div className="mt-3 text-sm text-warmgray-700">
                              <p className="font-medium text-warmgray-800 mb-2">Menu highlights:</p>
                              <div className="flex flex-wrap gap-2">
                                {menuItems.slice(0, 3).map((item) => (
                                  <span key={item} className="inline-block px-2 py-1 bg-warmgray-200 text-warmgray-700 rounded text-xs">
                                    {item}
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                        <div className="text-right text-sm text-warmgray-600">
                          <span className="inline-block px-2 py-1 bg-taupe-100 text-taupe-700 rounded">
                            {restaurantName}
                          </span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          <div className="mt-6 flex gap-3">
            <button
              onClick={handleApplyOptimization}
              disabled={loading}
              className="flex-1 px-6 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700 disabled:bg-gray-400"
            >
              {loading ? "Applying..." : "Accept & Apply"}
            </button>
            <button
              onClick={() => setResult(null)}
              disabled={loading}
              className="flex-1 px-6 py-2 bg-gray-300 text-warmblack rounded-lg hover:bg-gray-400 disabled:bg-gray-200"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Info Box */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h4 className="font-semibold text-blue-900 mb-2">How It Works</h4>
        <ul className="text-sm text-blue-800 space-y-1 list-disc list-inside">
          <li>
            Uses Mixed Integer Linear Programming (MILP) to optimize across all
            meal windows
          </li>
          <li>
            Maximizes overall satisfaction while respecting budget and variety
            constraints
          </li>
          <li>
            Ensures no restaurant is selected more than 2x per week for variety
          </li>
          <li>Falls back to greedy approach if MILP solver is unavailable</li>
        </ul>
      </div>
    </div>
  );
}
