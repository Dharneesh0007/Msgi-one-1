/**
 * MSGI One — Premium Institutional Welcome & Role Entry Screen
 * Preserves the MSEC campus background with a single continuous scrim,
 * luxury white-and-gold MSGI One wordmark, centered portal section,
 * and animated glassmorphic role switching.
 */

import React, { useState } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  ImageBackground,
  Platform,
  useWindowDimensions,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { useAuth, DemoAccountRole } from '../../context/AuthContext';
import { isDemoAuthEnabled } from '../../lib/supabase';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { MSGIOneWordmark } from '../../components/auth/MSGIOneWordmark';
import { PremiumAuthButton } from '../../components/auth/PremiumAuthButton';
import { RoleSelector, LoginRoleOption } from '../../components/auth/RoleSelector';

const MSEC_CAMPUS_IMAGE = require('../../../assets/msec-campus.jpg');

const ROLE_ROUTE_MAP = {
  student: '/(auth)/student-login',
  alumni: '/(auth)/alumni-login',
  admin: '/(auth)/admin-login',
} as const;

export default function LoginScreen() {
  const router = useRouter();
  const { signInWithDemo, isLoading, error: authError } = useAuth();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  const isCompactWidth = width < 380;
  const isCompactHeight = height < 760;

  const [selectedRole, setSelectedRole] = useState<LoginRoleOption>('student');
  const [localError, setLocalError] = useState<string | null>(null);
  const [activeDemoRole, setActiveDemoRole] = useState<DemoAccountRole | null>(null);

  const navigateToRoleLogin = (role: LoginRoleOption = selectedRole) => {
    setLocalError(null);
    router.push(ROLE_ROUTE_MAP[role]);
  };

  const handleSelectRole = (role: LoginRoleOption) => {
    setSelectedRole(role);
    setLocalError(null);
  };

  const handleQuickDemo = async (role: DemoAccountRole) => {
    if (isLoading || activeDemoRole) return;
    setLocalError(null);
    setActiveDemoRole(role);
    try {
      await signInWithDemo(role);
    } catch (err: any) {
      setLocalError(err.message || 'Demo login failed. Please ensure the development backend is running.');
    } finally {
      setActiveDemoRole(null);
    }
  };

  const roleTitle = selectedRole.charAt(0).toUpperCase() + selectedRole.slice(1);
  const roleButtonLabel = `Continue with MSGI ID (${roleTitle})`;
  const emailButtonLabel = `Sign In with Email (${roleTitle})`;

  const webContinuousGradient =
    Platform.OS === 'web'
      ? ({
          backgroundColor: 'transparent',
          backgroundImage:
            'linear-gradient(180deg, rgba(8,22,48,0.66) 0%, rgba(10,24,50,0.34) 44%, rgba(8,20,44,0.78) 100%)',
        } as any)
      : undefined;

  return (
    <ImageBackground
      source={MSEC_CAMPUS_IMAGE}
      style={styles.backgroundImage}
      resizeMode="cover"
    >
      <StatusBar style="light" />
      <View style={[styles.continuousScrim, webContinuousGradient]} />

      <ScrollView
        contentContainerStyle={[
          styles.scrollContent,
          {
            paddingTop: Math.max(insets.top + Spacing.md, isCompactHeight ? Spacing.md : Spacing.xl),
            paddingBottom: Math.max(insets.bottom + Spacing.md, Spacing.lg),
            paddingHorizontal: isCompactWidth ? Spacing.md : Spacing.lg,
          },
        ]}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.responsiveColumn}>
          {/* Top Premium Institutional Branding */}
          <View style={styles.topBrandSection}>
            <MSGIOneWordmark compact={isCompactWidth || isCompactHeight} />
          </View>

          {/* Unified Centered Portal Interaction Group */}
          <View style={[styles.portalGroup, isCompactHeight && styles.portalGroupCompact]}>
            {(localError || authError) && (
              <View style={styles.errorBanner}>
                <Text style={styles.errorText}>{localError || authError}</Text>
              </View>
            )}

            <Text style={styles.portalPrompt}>Select your institutional portal</Text>

            <RoleSelector selectedRole={selectedRole} onSelectRole={handleSelectRole} />

            <View style={styles.buttonStack}>
              <PremiumAuthButton
                label={roleButtonLabel}
                icon="🎓"
                variant="gold"
                onPress={() => navigateToRoleLogin(selectedRole)}
              />

              <PremiumAuthButton
                label={emailButtonLabel}
                variant="outline"
                onPress={() => navigateToRoleLogin(selectedRole)}
              />

              <PremiumAuthButton
                label="Create Account"
                variant="outline"
                onPress={() => router.push('/(auth)/register')}
              />
            </View>

            <Text style={styles.audienceLine}>
              Student  |  Alumni  |  Admin
            </Text>

            {/* Quick Synthetic Demo Accounts (strictly gated to dev/demo builds) */}
            {isDemoAuthEnabled && (
              <View style={styles.demoSection}>
                <Text style={styles.demoTitle}>Quick Synthetic Demo Accounts</Text>
                <View style={styles.demoButtonRow}>
                  <TouchableOpacity
                    style={[styles.demoButton, (isLoading || Boolean(activeDemoRole)) && styles.buttonDisabled]}
                    onPress={() => handleQuickDemo('student')}
                    disabled={isLoading || Boolean(activeDemoRole)}
                  >
                    <Text style={styles.demoButtonText}>
                      {activeDemoRole === 'student' ? 'Signing in...' : 'Student (Alex)'}
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[styles.demoButton, (isLoading || Boolean(activeDemoRole)) && styles.buttonDisabled]}
                    onPress={() => handleQuickDemo('alumni')}
                    disabled={isLoading || Boolean(activeDemoRole)}
                  >
                    <Text style={styles.demoButtonText}>
                      {activeDemoRole === 'alumni' ? 'Signing in...' : 'Alumni (Kenji)'}
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[styles.demoButton, (isLoading || Boolean(activeDemoRole)) && styles.buttonDisabled]}
                    onPress={() => handleQuickDemo('admin')}
                    disabled={isLoading || Boolean(activeDemoRole)}
                  >
                    <Text style={styles.demoButtonText}>
                      {activeDemoRole === 'admin' ? 'Signing in...' : 'Admin (Sarah)'}
                    </Text>
                  </TouchableOpacity>
                </View>
              </View>
            )}
          </View>
        </View>
      </ScrollView>
    </ImageBackground>
  );
}

const styles = StyleSheet.create({
  backgroundImage: {
    flex: 1,
    width: '100%',
    height: '100%',
    backgroundColor: Colors.primaryDark,
  },
  continuousScrim: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(8, 22, 48, 0.50)',
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  responsiveColumn: {
    width: '100%',
    maxWidth: 440,
    alignSelf: 'center',
    alignItems: 'center',
  },
  topBrandSection: {
    width: '100%',
    alignItems: 'center',
  },
  portalGroup: {
    width: '100%',
    alignItems: 'center',
    marginTop: 36,
  },
  portalGroupCompact: {
    marginTop: 22,
  },
  portalPrompt: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: '#F1F5F9',
    textAlign: 'center',
    letterSpacing: 0.4,
    marginBottom: 12,
    width: '100%',
  },
  buttonStack: {
    width: '100%',
    gap: 10,
    marginTop: 16,
  },
  errorBanner: {
    width: '100%',
    backgroundColor: 'rgba(254, 226, 226, 0.96)',
    borderColor: Colors.error,
    borderWidth: 1,
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: 12,
  },
  errorText: {
    ...Typography.presets.body,
    color: '#991B1B',
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    textAlign: 'center',
  },
  audienceLine: {
    ...Typography.presets.body,
    fontSize: 12,
    lineHeight: 18,
    color: 'rgba(226, 232, 240, 0.88)',
    textAlign: 'center',
    marginTop: 14,
    letterSpacing: 0.4,
    width: '100%',
  },
  demoSection: {
    width: '100%',
    marginTop: 14,
    alignItems: 'center',
    backgroundColor: 'rgba(10, 24, 48, 0.68)',
    borderRadius: BorderRadius.md,
    paddingVertical: Spacing.sm,
    paddingHorizontal: Spacing.md,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.18)',
  },
  demoTitle: {
    ...Typography.presets.label,
    fontSize: 11,
    lineHeight: 16,
    color: '#E2E8F0',
    textTransform: 'uppercase',
    letterSpacing: 1,
    marginBottom: Spacing.xs,
    textAlign: 'center',
  },
  demoButtonRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    gap: Spacing.xs,
  },
  demoButton: {
    backgroundColor: 'rgba(255, 255, 255, 0.14)',
    borderRadius: BorderRadius.full,
    paddingVertical: 7,
    paddingHorizontal: Spacing.md,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.28)',
    minHeight: 36,
    justifyContent: 'center',
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  demoButtonText: {
    ...Typography.presets.label,
    color: '#FFFFFF',
    fontSize: Typography.fontSize.xs,
    lineHeight: 16,
  },
});
