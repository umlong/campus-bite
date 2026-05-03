export function SkeletonCard() {
  return (
    <div className="bg-cream-50 p-4 rounded-lg border border-warmgray-300 shadow-sm animate-pulse">
      <div className="flex gap-4">
        <div className="w-20 h-20 bg-gray-300 rounded-lg flex-shrink-0" />
        <div className="flex-1 space-y-3">
          <div className="h-4 bg-gray-300 rounded-lg w-3/4" />
          <div className="h-3 bg-gray-300 rounded-lg w-1/2" />
          <div className="h-3 bg-gray-300 rounded-lg w-2/3" />
        </div>
      </div>
    </div>
  );
}

export function SkeletonText({ lines = 3 }: { lines?: number }) {
  return (
    <div className="space-y-2 animate-pulse">
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className={`h-3 bg-gray-300 rounded-lg ${i === lines - 1 ? 'w-2/3' : 'w-full'}`}
        />
      ))}
    </div>
  );
}

export function SkeletonBars() {
  return (
    <div className="space-y-2 animate-pulse">
      {Array.from({ length: 5 }).map((_, i) => (
        <div key={i} className="flex items-center gap-2">
          <div className="w-20 h-3 bg-gray-300 rounded" />
          <div className="flex-1 h-2 bg-gray-200 rounded-lg overflow-hidden">
            <div
              className="h-full bg-gray-300"
              style={{ width: `${Math.random() * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

export function SkeletonList({ count = 3 }: { count?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, i) => (
        <SkeletonCard key={i} />
      ))}
    </div>
  );
}

export function SkeletonMap() {
  return (
    <div className="w-full h-64 bg-gray-300 rounded-lg animate-pulse border border-warmgray-300" />
  );
}
