import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

export interface MapAlumniPin {
  id: string;
  user_id?: string;
  full_name: string;
  city: string;
  country_name: string;
  latitude: number;
  longitude: number;
  current_title?: string | null;
  current_company?: string | null;
  graduation_year?: number | null;
  industry?: string | null;
  skills?: string[];
  avatar_url?: string | null;
  avatar?: {
    base_style?: string;
    skin_tone?: string;
    outfit_color?: string;
    accessory?: string;
  } | null;
  sharing_mode?: string;
  location_source?: string;
  has_live_presence?: boolean;
  is_synthetic?: boolean;
}

export interface MapFocusTarget {
  lat: number;
  lng: number;
  zoom?: number;
  key: number;
}

export function AlumniMap({
  pins,
  selectedCity,
  selectedPin,
  onSelectCity,
  onSelectPin,
}: {
  pins: MapAlumniPin[];
  selectedCity: string | null;
  selectedPin?: MapAlumniPin | null;
  focusTarget?: MapFocusTarget | null;
  height?: number;
  onSelectCity: (city: string | null) => void;
  onSelectPin?: (pin: MapAlumniPin | null) => void;
}) {
  return (
    <View style={styles.fallbackBox}>
      <Text style={styles.title}>MSGI Global Connect Map</Text>
      <Text style={styles.subtitle}>
        {pins.length} alumni pins across {new Set(pins.map((p) => p.city)).size} cities
        {selectedPin ? ` • Selected: ${selectedPin.full_name}` : selectedCity ? ` • Selected: ${selectedCity}` : ''}
      </Text>
      {onSelectPin && pins[0] ? (
        <Text style={styles.hint} onPress={() => onSelectPin(pins[0])}>
          Tap to preview {pins[0].full_name}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  fallbackBox: {
    backgroundColor: Colors.primaryDark,
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    marginBottom: Spacing.md,
  },
  title: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.lg,
    fontWeight: '700',
  },
  subtitle: {
    color: Colors.accentLight,
    fontSize: Typography.fontSize.sm,
    marginTop: 4,
  },
  hint: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.xs,
    marginTop: 8,
    textDecorationLine: 'underline',
  },
});
