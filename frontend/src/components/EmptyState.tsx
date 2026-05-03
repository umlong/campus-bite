import { ReactNode } from 'react';

interface EmptyStateProps {
  icon?: string;
  title: string;
  description: string;
  action?: {
    label: string;
    onClick: () => void;
  };
  children?: ReactNode;
}

export function EmptyState({
  icon = '📋',
  title,
  description,
  action,
  children,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
      <div className="text-4xl mb-4">{icon}</div>
      <h3 className="text-lg font-semibold text-warmblack mb-2">{title}</h3>
      <p className="text-sm text-warmgray-600 max-w-sm mb-6">{description}</p>
      {action && (
        <button
          onClick={action.onClick}
          className="px-4 py-2 bg-taupe-600 text-white rounded-lg hover:bg-taupe-700 transition font-medium"
        >
          {action.label}
        </button>
      )}
      {children}
    </div>
  );
}

export function NoRestaurants() {
  return (
    <EmptyState
      icon="🍽️"
      title="No restaurants available"
      description="No nearby restaurants are open during this meal window. Try adjusting your preferences or expanding your walking distance."
    />
  );
}

export function NoMealWindows() {
  return (
    <EmptyState
      icon="📅"
      title="No meal windows yet"
      description="Upload your calendar to see available meal times between your classes and activities."
      action={{
        label: 'Upload Calendar',
        onClick: () => {
          const tab = document.querySelector('[data-tab="import"]') as HTMLElement;
          tab?.click();
        },
      }}
    />
  );
}

export function NoEvents() {
  return (
    <EmptyState
      icon="📅"
      title="No events uploaded"
      description="Import your calendar (ICS file) to get started with personalized meal planning."
      action={{
        label: 'Upload Calendar',
        onClick: () => {
          const input = document.querySelector('input[type="file"]') as HTMLInputElement;
          input?.click();
        },
      }}
    />
  );
}

export function LoadingError({ onRetry }: { onRetry: () => void }) {
  return (
    <EmptyState
      icon="⚠️"
      title="Failed to load"
      description="Something went wrong. Please try again."
      action={{
        label: 'Retry',
        onClick: onRetry,
      }}
    />
  );
}
