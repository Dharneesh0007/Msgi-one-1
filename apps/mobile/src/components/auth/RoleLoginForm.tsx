import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  ImageBackground,
  useWindowDimensions,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { useAuth, DemoAccountRole } from '../../context/AuthContext';
import { isDemoAuthEnabled } from '../../lib/supabase';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { MSGIOneWordmark } from './MSGIOneWordmark';
import { PremiumAuthButton } from './PremiumAuthButton';

const MSEC_CAMPUS_IMAGE = require('../../../assets/msec-campus.jpg');

interface RoleMeta {
  badge: string;
  title: string;
  subtitle: string;
  emailPlaceholder: string;
  allowRegister: boolean;
  demoLabel: string;
}

const ROLE_CONFIG: Record<DemoAccountRole, RoleMeta> = {
  student: {
    badge: 'STUDENT PORTAL',
    title: 'Student Sign In',
    subtitle: 'Continue your academic and career journey.',
    emailPlaceholder: 'student@example.msgi.edu',
    allowRegister: true,
    demoLabel: 'Demo Student (Alex)',
  },
  alumni: {
    badge: 'ALUMNI PORTAL',
    title: 'Alumni Sign In',
    subtitle: 'Reconnect, mentor and grow your professional network.',
    emailPlaceholder: 'alumni@example.msgi.edu',
    allowRegister: true,
    demoLabel: 'Demo Alumni (Kenji)',
  },
  admin: {
    badge: 'ADMINISTRATION',
    title: 'Admin Sign In',
    subtitle: 'Secure institutional administration.',
    emailPlaceholder: 'admin@example.msgi.edu',
    allowRegister: false,
    demoLabel: 'Demo Admin (Sarah)',
  },
};

export function RoleLoginForm({ role }: { role: DemoAccountRole }) {
  const router = useRouter();
  const { signIn, signInWithDemo, isLoading, error: authError } = useAuth();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const meta = ROLE_CONFIG[role];

  const isCompactWidth = width < 380;
  const isCompactHeight = height < 760;

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (!email.trim() || !password) {
      setLocalError('Please enter both institutional email and password.');
      return;
    }
    setLocalError(null);
    setIsSubmitting(true);
    try {
      await signIn(email.trim(), password, role);
    } catch (err: any) {
      setLocalError(err.message || 'Sign in failed. Please verify your credentials.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDemo = async () => {
    if (isSubmitting || isLoading) return;
    setLocalError(null);
    setIsSubmitting(true);
    try {
      await signInWithDemo(role);
    } catch (err: any) {
      setLocalError(err.message || 'Demo login failed. Please verify backend connectivity.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <ImageBackground
      source={MSEC_CAMPUS_IMAGE}
      style={styles.backgroundImage}
      resizeMode="cover"
    >
      <StatusBar style="light" />
      <View style={styles.continuousScrim} />

      <KeyboardAvoidingView
        style={styles.keyboardContainer}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ScrollView
          contentContainerStyle={[
            styles.scrollContent,
            {
              paddingTop: Math.max(insets.top + Spacing.sm, Spacing.md),
              paddingBottom: Math.max(insets.bottom + Spacing.md, Spacing.lg),
              paddingHorizontal: isCompactWidth ? Spacing.md : Spacing.lg,
            },
          ]}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.responsiveColumn}>
            {/* Top Navigation Row */}
            <View style={styles.topBar}>
              <TouchableOpacity
                onPress={() => (router.canGoBack() ? router.back() : router.replace('/(auth)/login'))}
                style={styles.backButton}
                accessibilityRole="button"
                accessibilityLabel="Back to Welcome"
              >
                <Text style={styles.backButtonText}>← Back</Text>
              </TouchableOpacity>

              <View style={styles.roleBadge}>
                <Text style={styles.roleBadgeText}>{meta.badge}</Text>
              </View>
            </View>

            {/* Brand Wordmark */}
            <View style={[styles.brandSection, isCompactHeight && styles.brandSectionCompact]}>
              <MSGIOneWordmark compact showInstitutionLine={false} showTagline={false} />
            </View>

            {/* Elevated Sign-In Card */}
            <View style={[styles.card, isCompactWidth && styles.cardCompact]}>
              <Text style={styles.cardTitle}>{meta.title}</Text>
              <Text style={styles.cardSubtitle}>{meta.subtitle}</Text>

              {(localError || authError) && (
                <View style={styles.errorBanner}>
                  <Text style={styles.errorText}>{localError || authError}</Text>
                </View>
              )}

              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>Institutional Email</Text>
                <TextInput
                  style={styles.input}
                  placeholder={meta.emailPlaceholder}
                  placeholderTextColor={Colors.textMuted}
                  value={email}
                  onChangeText={setEmail}
                  autoCapitalize="none"
                  keyboardType="email-address"
                  autoComplete="email"
                  accessibilityLabel="Institutional Email"
                />
              </View>

              <View style={styles.inputGroup}>
                <View style={styles.labelRow}>
                  <Text style={[styles.inputLabel, styles.labelInline]}>Password</Text>
                  <TouchableOpacity
                    onPress={() => router.push('/(auth)/forgot-password')}
                    hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
                  >
                    <Text style={styles.forgotPasswordLink}>Forgot Password?</Text>
                  </TouchableOpacity>
                </View>
                <View style={styles.passwordWrapper}>
                  <TextInput
                    style={[styles.input, styles.passwordInput]}
                    placeholder="••••••••••••"
                    placeholderTextColor={Colors.textMuted}
                    value={password}
                    onChangeText={setPassword}
                    secureTextEntry={!showPassword}
                    autoCapitalize="none"
                    accessibilityLabel="Password"
                  />
                  <TouchableOpacity
                    onPress={() => setShowPassword((prev) => !prev)}
                    style={styles.showPasswordButton}
                    hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
                  >
                    <Text style={styles.showPasswordText}>
                      {showPassword ? 'Hide' : 'Show'}
                    </Text>
                  </TouchableOpacity>
                </View>
              </View>

              <PremiumAuthButton
                label="Sign In"
                variant="navy"
                onPress={handleSubmit}
                loading={isSubmitting || isLoading}
                style={styles.submitButton}
              />

              {meta.allowRegister ? (
                <View style={styles.footerRow}>
                  <Text style={styles.footerText}>New to MSGI One?</Text>
                  <TouchableOpacity
                    onPress={() => router.push('/(auth)/register')}
                    hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
                  >
                    <Text style={styles.registerLink}>Create Account</Text>
                  </TouchableOpacity>
                </View>
              ) : (
                <Text style={styles.adminSecurityNote}>
                  Administrator access is verified server-side. Standard accounts cannot self-assign admin roles.
                </Text>
              )}
            </View>

            {/* Controlled Development-Only Demo Shortcut */}
            {isDemoAuthEnabled && (
              <View style={styles.demoWrap}>
                <PremiumAuthButton
                  label={meta.demoLabel}
                  variant="outline"
                  onPress={handleDemo}
                  disabled={isSubmitting || isLoading}
                />
              </View>
            )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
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
    backgroundColor: 'rgba(8, 22, 48, 0.72)',
  },
  keyboardContainer: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'center',
  },
  responsiveColumn: {
    width: '100%',
    maxWidth: 440,
    alignSelf: 'center',
  },
  topBar: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.sm,
  },
  backButton: {
    minHeight: 44,
    minWidth: 44,
    justifyContent: 'center',
    paddingHorizontal: Spacing.sm,
    borderRadius: BorderRadius.full,
    backgroundColor: 'rgba(15, 35, 66, 0.65)',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.25)',
  },
  backButtonText: {
    ...Typography.presets.label,
    color: '#FFFFFF',
    fontSize: Typography.fontSize.sm,
  },
  roleBadge: {
    paddingHorizontal: Spacing.md,
    paddingVertical: 6,
    borderRadius: BorderRadius.full,
    backgroundColor: 'rgba(212, 175, 55, 0.2)',
    borderWidth: 1,
    borderColor: Colors.accentLight,
  },
  roleBadgeText: {
    ...Typography.presets.label,
    fontSize: 11,
    color: Colors.accentLight,
    letterSpacing: 1,
  },
  brandSection: {
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  brandSectionCompact: {
    marginBottom: Spacing.sm,
  },
  card: {
    backgroundColor: 'rgba(255, 255, 255, 0.97)',
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: 'rgba(212, 175, 55, 0.35)',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 10 },
    shadowOpacity: 0.3,
    shadowRadius: 18,
    elevation: 8,
  },
  cardCompact: {
    padding: Spacing.md,
  },
  cardTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.xxl,
    lineHeight: 32,
    color: Colors.primary,
    paddingRight: 4,
  },
  cardSubtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: Colors.textSecondary,
    marginBottom: Spacing.md,
    paddingRight: 4,
  },
  errorBanner: {
    backgroundColor: '#FEE2E2',
    borderColor: Colors.error,
    borderWidth: 1,
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.md,
  },
  errorText: {
    ...Typography.presets.body,
    color: '#991B1B',
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
  },
  inputGroup: {
    marginBottom: Spacing.md,
  },
  labelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: Spacing.xs,
    marginBottom: Spacing.xs,
  },
  inputLabel: {
    ...Typography.presets.label,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: Colors.text,
    marginBottom: Spacing.xs,
  },
  labelInline: {
    marginBottom: 0,
  },
  forgotPasswordLink: {
    ...Typography.presets.label,
    fontSize: Typography.fontSize.xs,
    lineHeight: 18,
    color: Colors.primaryLight,
  },
  passwordWrapper: {
    position: 'relative',
    justifyContent: 'center',
  },
  passwordInput: {
    paddingRight: 64,
  },
  showPasswordButton: {
    position: 'absolute',
    right: 12,
    minHeight: 36,
    justifyContent: 'center',
    paddingHorizontal: 6,
  },
  showPasswordText: {
    ...Typography.presets.label,
    color: Colors.primary,
    fontSize: Typography.fontSize.xs,
  },
  input: {
    ...Typography.presets.body,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: Platform.OS === 'ios' ? 12 : 10,
    fontSize: Typography.fontSize.md,
    lineHeight: 22,
    color: Colors.text,
    minHeight: 46,
  },
  submitButton: {
    marginTop: Spacing.xs,
  },
  footerRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: Spacing.xs,
    marginTop: Spacing.lg,
  },
  footerText: {
    ...Typography.presets.body,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: Colors.textSecondary,
  },
  registerLink: {
    ...Typography.presets.button,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: Colors.accentDark,
  },
  adminSecurityNote: {
    ...Typography.presets.body,
    fontSize: Typography.fontSize.xs,
    lineHeight: 18,
    color: Colors.textSecondary,
    textAlign: 'center',
    marginTop: Spacing.md,
  },
  demoWrap: {
    marginTop: Spacing.md,
  },
});
