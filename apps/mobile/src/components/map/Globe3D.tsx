import React from 'react';
import { AlumniMap, MapAlumniPin } from './AlumniMap';

export function Globe3D({
  pins,
  selectedCity = null,
  onSelectPin,
  onSelectCity,
}: {
  pins: MapAlumniPin[];
  selectedCity?: string | null;
  onSelectPin: (pin: MapAlumniPin) => void;
  onSelectCity?: (city: string | null) => void;
}) {
  return (
    <AlumniMap
      pins={pins}
      selectedCity={selectedCity}
      onSelectCity={(city) => {
        onSelectCity?.(city);
        const match = pins.find((p) => p.city === city);
        if (match) onSelectPin(match);
      }}
    />
  );
}
