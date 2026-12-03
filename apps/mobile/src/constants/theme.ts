/**
 * MSGI One — Institutional Mobile Design Tokens
 * Institutional Palette: MSGI Navy (#1A365D), MSGI Gold (#D4AF37), Slate neutrals.
 */

import { Platform } from 'react-native';

export const Colors = {
  primary: '#1A365D',        // MSGI Deep Navy
  primaryLight: '#2A4365',
  primaryDark: '#0F2942',
  accent: '#D4AF37',         // MSGI Gold
  accentLight: '#E6C65C',
  accentDark: '#B8972E',
  background: '#F8FAFC',
  card: '#FFFFFF',
  text: '#0F172A',
  textSecondary: '#475569',
  textMuted: '#64748B',
  border: '#E2E8F0',
  borderLight: '#F1F5F9',
  success: '#10B981',
  warning: '#F59E0B',
  error: '#EF4444',
  info: '#3B82F6',
};

const displayFamily = Platform.select({
  ios: 'System',
  android: 'sans-serif-medium',
  web: '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  default: 'System',
});

const serifFamily = Platform.select({
  ios: 'Georgia',
  android: 'serif',
  web: '"Playfair Display", Georgia, "Times New Roman", serif',
  default: 'serif',
});

const sansFamily = Platform.select({
  ios: 'System',
  android: 'sans-serif',
  web: '"Inter", "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  default: 'System',
});

export const Typography = {
  fontFamily: {
    regular: sansFamily,
    medium: sansFamily,
    bold: displayFamily,
    sans: sansFamily,
    display: displayFamily,
    serif: serifFamily,
  },
  fontSize: {
    xs: 12,
    sm: 14,
    md: 16,
    lg: 18,
    xl: 20,
    xxl: 24,
    title: 28,
    hero: 32,
  },
  presets: {
    displayHeading: {
      fontFamily: displayFamily,
      fontWeight: '800' as const,
      fontStyle: 'normal' as const,
      letterSpacing: -0.35,
    },
    secondaryHighlight: {
      fontFamily: sansFamily,
      fontWeight: '500' as const,
      fontStyle: 'normal' as const,
      letterSpacing: 0.1,
    },
    editorialAccent: {
      fontFamily: serifFamily,
      fontWeight: '700' as const,
      fontStyle: 'italic' as const,
    },
    body: {
      fontFamily: sansFamily,
      fontWeight: '400' as const,
      fontStyle: 'normal' as const,
    },
    label: {
      fontFamily: sansFamily,
      fontWeight: '600' as const,
      fontStyle: 'normal' as const,
    },
    button: {
      fontFamily: displayFamily,
      fontWeight: '700' as const,
      fontStyle: 'normal' as const,
      letterSpacing: 0.1,
    },
  },
};

export const Spacing = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
};

export const BorderRadius = {
  xs: 4,
  sm: 6,
  md: 10,
  lg: 16,
  full: 9999,
};

export const Elevation = {
  sm: {
    shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.06,
    shadowRadius: 3,
    elevation: 1,
  },
  md: {
    shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 3,
  },
};

export const Layout = {
  maxContentWidth: 1120,
  cardPadding: 16,
  sectionGap: 20,
};

export const Glass = {
  radius: 20,
  border: 'rgba(255, 255, 255, 0.68)',
  borderSubtle: 'rgba(203, 213, 225, 0.55)',
  background: 'rgba(255, 255, 255, 0.78)',
  backgroundStrong: 'rgba(255, 255, 255, 0.88)',
  tintNavy: 'rgba(16, 39, 75, 0.08)',
  goldAccent: '#D4AF37',
  navyAccent: '#10274B',
  blurPx: 16,
};
