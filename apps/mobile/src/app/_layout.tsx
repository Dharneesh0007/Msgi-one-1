/**
 * MSGI One — Mobile Root Layout & Protected Route Guard
 * Enforces authentication state machine and redirects according to role & onboarding status.
 */

import React, { useEffect } from 'react';
import { Stack, useRouter, useSegments } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { View, ActivityIndicator, StyleSheet, Text, Platform } from 'react-native';
import { AuthProvider, useAuth } from '../context/AuthContext';
import { Colors, Typography, Spacing } from '../constants/theme';
import { CampusBackground } from '../components/auth/CampusBackground';
import { MSGIOneWordmark } from '../components/auth/MSGIOneWordmark';

function RootNavigationLayout() {
  const { session, user, isLoading, isProfileComplete } = useAuth();
  const segments = useSegments();
  const router = useRouter();

  // Inject CEO-grade Google Fonts & crisp 3D surface transitions on web
  useEffect(() => {
    if (Platform.OS !== 'web' || typeof document === 'undefined') return;
    if (!document.getElementById('msgi-executive-fonts')) {
      const link = document.createElement('link');
      link.id = 'msgi-executive-fonts';
      link.rel = 'stylesheet';
      link.href =
        'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,700;1,700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap';
      document.head.appendChild(link);
    }
    if (!document.getElementById('msgi-3d-ui-styles')) {
      const style = document.createElement('style');
      style.id = 'msgi-3d-ui-styles';
      style.textContent = `
        html, body, #root {
          font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
          -webkit-font-smoothing: antialiased;
          -moz-osx-font-smoothing: grayscale;
        }
        [data-msgi-card="true"] {
          transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1), box-shadow 220ms cubic-bezier(0.22, 1, 0.36, 1), border-color 220ms ease !important;
        }
        [data-msgi-card="interactive"]:hover {
          transform: perspective(1100px) rotateX(1.2deg) rotateY(-1.2deg) translateY(-4px) scale(1.006);
          box-shadow: 0 24px 48px -14px rgba(15, 39, 75, 0.24), 0 8px 20px -4px rgba(212, 175, 55, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.96) !important;
          border-color: rgba(212, 175, 55, 0.5) !important;
        }
      `;
      document.head.appendChild(style);
    }
  }, []);

  useEffect(() => {
    if (isLoading) return;

    const inAuthGroup = segments[0] === '(auth)';
    const currentScreen = (segments as string[])[1];

    if (!session) {
      // User is unauthenticated — redirect to login if not already in auth stack
      if (!inAuthGroup) {
        router.replace('/(auth)/login');
      }
    } else {
      // User is authenticated
      if (!isProfileComplete) {
        // Must complete first/last name onboarding
        if (currentScreen !== 'complete-profile') {
          router.replace('/(auth)/complete-profile');
        }
      } else if (inAuthGroup && currentScreen !== 'verification-pending') {
        // Authenticated and complete profile — route to main dashboard tabs
        router.replace('/(tabs)');
      }
    }
  }, [session, user, isLoading, isProfileComplete, segments, router]);

  if (isLoading) {
    return (
      <CampusBackground>
        <View style={styles.loadingContainer}>
          <View style={styles.loadingGroup}>
            <MSGIOneWordmark showInstitutionLine={false} showTagline={false} />
            <Text style={styles.brandSubtitle}>Institutional Alumni Ecosystem</Text>
            <ActivityIndicator size="large" color={Colors.accent} style={styles.spinner} />
            <Text style={styles.loadingLabel}>Loading...</Text>
          </View>
          <StatusBar style="light" />
        </View>
      </CampusBackground>
    );
  }

  return (
    <>
      <StatusBar style="auto" />
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="(auth)" options={{ headerShown: false }} />
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      </Stack>
    </>
  );
}

export default function RootLayout() {
  return (
    <AuthProvider>
      <RootNavigationLayout />
    </AuthProvider>
  );
}

const styles = StyleSheet.create({
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: Spacing.xl,
  },
  loadingGroup: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  brandSubtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.md,
    lineHeight: 22,
    color: '#FFE9A0',
    marginTop: Spacing.xs,
    letterSpacing: 0.6,
    paddingHorizontal: 8,
    textAlign: 'center',
    textShadowColor: 'rgba(0, 0, 0, 0.45)',
    textShadowOffset: { width: 0, height: 1 },
    textShadowRadius: 4,
  },
  spinner: {
    marginTop: Spacing.lg,
  },
  loadingLabel: {
    ...Typography.presets.body,
    fontSize: Typography.fontSize.xs,
    lineHeight: 18,
    color: '#F8FAFC',
    marginTop: Spacing.sm,
    letterSpacing: 0.8,
    textAlign: 'center',
  },
});
