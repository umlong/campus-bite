import { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

interface MapProps {
  userLat: number;
  userLng: number;
  restaurants: Array<{
    id: number;
    name: string;
    lat: number;
    lng: number;
    cuisine?: string;
  }>;
  selectedRestaurantId?: number;
  onRestaurantClick?: (id: number) => void;
}

export function Map({
  userLat,
  userLng,
  restaurants,
  selectedRestaurantId,
  onRestaurantClick,
}: MapProps) {
  const mapContainer = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);

  useEffect(() => {
    if (!mapContainer.current) return;

    const mapboxgl = (maplibregl as any).default || maplibregl;
    map.current = new mapboxgl.Map({
      container: mapContainer.current,
      style:
        'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json',
      center: [userLng, userLat],
      zoom: 15,
      pitch: 0,
      bearing: 0,
    });

    // User marker
    const userMarker = document.createElement('div');
    userMarker.className = 'w-4 h-4 bg-taupe-600 rounded-full border-2 border-white shadow-lg';
    new mapboxgl.Marker({ element: userMarker })
      .setLngLat([userLng, userLat])
      .addTo(map.current);

    // Restaurant markers
    restaurants.forEach((restaurant) => {
      const isSelected = restaurant.id === selectedRestaurantId;
      const el = document.createElement('div');
      el.className = `w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white cursor-pointer transition-all ${
        isSelected
          ? 'bg-red-600 ring-2 ring-red-300 scale-125'
          : 'bg-taupe-600 hover:scale-110'
      }`;
      el.textContent = '📍';
      el.onclick = () => onRestaurantClick?.(restaurant.id);

      new mapboxgl.Marker({ element: el })
        .setLngLat([restaurant.lng, restaurant.lat])
        .setPopup(
          new mapboxgl.Popup({ offset: 25 }).setHTML(
            `<div class="text-sm font-semibold">${restaurant.name}</div>
             <div class="text-xs text-warmgray-600">${restaurant.cuisine || 'Restaurant'}</div>`
          )
        )
        .addTo(map.current);
    });

    return () => {
      map.current?.remove();
    };
  }, [userLat, userLng, restaurants, selectedRestaurantId, onRestaurantClick]);

  return (
    <div
      ref={mapContainer}
      className="w-full h-64 rounded-lg border border-warmgray-300 shadow-card-hover"
    />
  );
}
