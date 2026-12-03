/**
 * MSGI One — Mobile Account Registration Screen
 * Enforces role self-assignment guard: student is default; privileged roles require institutional verification.
 */

import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  ScrollView,
} from 'react-native';
import { useRouter } from 'expo-router';
import { useAuth } from '../../context/AuthContext';
import { supabase, isSupabaseConfigured } from '../../lib/supabase';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

const AVAILABLE_ROLES = [
  { id: 'student', label: 'Student', description: 'Currently enrolled institutional student' },
  { id: 'alumni', label: 'Alumni', description: 'Graduated alumnus/alumna (Requires verification)' },
];

export default function RegisterScreen() {
  const router = useRouter();
  const { signUp, isLoading } = useAuth();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [requestedRole, setRequestedRole] = useState('student');
  const [wizardStep, setWizardStep] = useState<1 | 2 | 3 | 4>(1);
  // Role-specific optional profile fields
  const [department, setDepartment] = useState('');
  const [degreeProgramme, setDegreeProgramme] = useState('');
  const [graduationYear, setGraduationYear] = useState('');
  const [skillsText, setSkillsText] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [localError, setLocalError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [needsConfirmation, setNeedsConfirmation] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const passwordStrength = !password
    ? null
    : password.length >= 10 && /[A-Z]/.test(password) && /\d/.test(password)
      ? { label: 'Strong', color: '#137333' }
      : password.length >= 8
        ? { label: 'Fair — add an uppercase letter and number for stronger security', color: '#B06000' }
        : { label: 'Weak — minimum 8 characters required', color: Colors.error };

  const handleRegister = async () => {
    if (!fullName.trim() || !email.trim() || !password || !confirmPassword) {
      setLocalError('All fields are required.');
      return;
    }

    if (password !== confirmPassword) {
      setLocalError('Passwords do not match.');
      return;
    }

    if (password.length < 8) {
      setLocalError('Password must contain at least 8 characters.');
      return;
    }

    setLocalError(null);
    setSuccessMessage(null);
    setNeedsConfirmation(false);
    setIsSubmitting(true);
    try {
      const result = await signUp(email.trim(), password, requestedRole, fullName.trim());
      if (result.emailConfirmationRequired) {
        setNeedsConfirmation(true);
        setSuccessMessage('Account created! Please check your email inbox to confirm your address before signing in.');
      } else if (requestedRole !== 'student') {
        router.push('/(auth)/verification-pending');
      } else {
        setSuccessMessage('Account created and profile provisioned!');
      }
    } catch (err: any) {
      setLocalError(err.message || 'Registration failed. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleResendVerification = async () => {
    if (!isSupabaseConfigured || !email.trim()) return;
    setLocalError(null);
    try {
      const { error: resendErr } = await supabase.auth.resend({
        type: 'signup',
        email: email.trim().toLowerCase(),
      });
      if (resendErr) throw resendErr;
      setSuccessMessage('Verification email resent. Please check your inbox.');
    } catch (err: any) {
      setLocalError(err.message || 'Could not resend verification email.');
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.scrollContent}>
      <View style={styles.card}>
        <Text style={styles.title}>Join MSGI One</Text>
        <Text style={styles.subtitle}>
          Step {wizardStep} of 4 —{' '}
          {wizardStep === 1
            ? 'Account Credentials'
            : wizardStep === 2
              ? 'Account Type'
              : wizardStep === 3
                ? `${requestedRole.charAt(0).toUpperCase() + requestedRole.slice(1)} Profile Details (Optional)`
                : 'Review & Submit'}
        </Text>

        {/* Wizard Step Progress Bar */}
        <View style={{ flexDirection: 'row', gap: 6, marginBottom: Spacing.md }}>
          {[1, 2, 3, 4].map((step) => (
            <View
              key={step}
              style={{
                flex: 1,
                height: 4,
                borderRadius: 2,
                backgroundColor: step <= wizardStep ? Colors.primary : Colors.border,
              }}
            />
          ))}
        </View>

        {localError && (
          <View style={styles.errorBanner}>
            <Text style={styles.errorText}>{localError}</Text>
          </View>
        )}

        {successMessage && (
          <View style={[styles.errorBanner, { backgroundColor: '#E6F4EA', borderColor: '#34A853' }]}>
            <Text style={[styles.errorText, { color: '#137333' }]}>{successMessage}</Text>
            {needsConfirmation && isSupabaseConfigured && (
              <TouchableOpacity onPress={handleResendVerification} style={{ marginTop: 8 }}>
                <Text style={{ color: Colors.primary, fontWeight: '600', fontSize: Typography.fontSize.xs }}>
                  Resend Verification Email
                </Text>
              </TouchableOpacity>
            )}
          </View>
        )}

        {wizardStep === 1 && (
          <>
            <View style={styles.inputGroup}>
              <Text style={styles.label}>Full Name</Text>
              <TextInput
                style={styles.input}
                placeholder="Alex Rivera"
                placeholderTextColor={Colors.textMuted}
                value={fullName}
                onChangeText={setFullName}
                autoCapitalize="words"
              />
            </View>

            <View style={styles.inputGroup}>
              <Text style={styles.label}>Institutional Email</Text>
              <TextInput
                style={styles.input}
                placeholder="student@example.msgi.edu"
                placeholderTextColor={Colors.textMuted}
                value={email}
                onChangeText={setEmail}
                autoCapitalize="none"
                keyboardType="email-address"
              />
            </View>

            <View style={styles.inputGroup}>
              <Text style={styles.label}>Password (minimum 8 characters)</Text>
              <View style={{ position: 'relative', justifyContent: 'center' }}>
                <TextInput
                  style={[styles.input, { paddingRight: 64 }]}
                  placeholder="••••••••••••"
                  placeholderTextColor={Colors.textMuted}
                  value={password}
                  onChangeText={setPassword}
                  secureTextEntry={!showPassword}
                  autoCapitalize="none"
                />
                <TouchableOpacity
                  onPress={() => setShowPassword((prev) => !prev)}
                  style={{ position: 'absolute', right: 12, paddingVertical: 6 }}
                >
                  <Text style={{ color: Colors.primary, fontSize: Typography.fontSize.xs, fontWeight: '600' }}>
                    {showPassword ? 'Hide' : 'Show'}
                  </Text>
                </TouchableOpacity>
              </View>
              {passwordStrength && (
                <Text style={{ color: passwordStrength.color, fontSize: Typography.fontSize.xs, marginTop: 4 }}>
                  Strength: {passwordStrength.label}
                </Text>
              )}
            </View>

            <View style={styles.inputGroup}>
              <Text style={styles.label}>Confirm Password</Text>
              <View style={{ position: 'relative', justifyContent: 'center' }}>
                <TextInput
                  style={[styles.input, { paddingRight: 64 }]}
                  placeholder="••••••••••••"
                  placeholderTextColor={Colors.textMuted}
                  value={confirmPassword}
                  onChangeText={setConfirmPassword}
                  secureTextEntry={!showConfirmPassword}
                  autoCapitalize="none"
                />
                <TouchableOpacity
                  onPress={() => setShowConfirmPassword((prev) => !prev)}
                  style={{ position: 'absolute', right: 12, paddingVertical: 6 }}
                >
                  <Text style={{ color: Colors.primary, fontSize: Typography.fontSize.xs, fontWeight: '600' }}>
                    {showConfirmPassword ? 'Hide' : 'Show'}
                  </Text>
                </TouchableOpacity>
              </View>
            </View>
          </>
        )}

        {wizardStep === 2 && (
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Select Primary Affiliation</Text>
            {AVAILABLE_ROLES.map((role) => {
              const isSelected = requestedRole === role.id;
              return (
                <TouchableOpacity
                  key={role.id}
                  style={[styles.roleOption, isSelected && styles.roleOptionSelected]}
                  onPress={() => setRequestedRole(role.id)}
                >
                  <View style={[styles.radioCircle, isSelected && styles.radioCircleSelected]}>
                    {isSelected && <View style={styles.radioDot} />}
                  </View>
                  <View style={styles.roleTextContainer}>
                    <Text style={[styles.roleLabel, isSelected && styles.roleLabelSelected]}>
                      {role.label}
                    </Text>
                    <Text style={styles.roleDescription}>{role.description}</Text>
                  </View>
                </TouchableOpacity>
              );
            })}
          </View>
        )}

        {wizardStep === 3 && (
          <View>
            <View style={styles.inputGroup}>
              <Text style={styles.label}>Department</Text>
              <TextInput
                style={styles.input}
                placeholder="Computer Science & AI"
                placeholderTextColor={Colors.textMuted}
                value={department}
                onChangeText={setDepartment}
              />
            </View>
            {requestedRole === 'student' && (
              <View style={styles.inputGroup}>
                <Text style={styles.label}>Degree Programme</Text>
                <TextInput
                  style={styles.input}
                  placeholder="B.Tech / M.S."
                  placeholderTextColor={Colors.textMuted}
                  value={degreeProgramme}
                  onChangeText={setDegreeProgramme}
                />
              </View>
            )}
            <View style={styles.inputGroup}>
              <Text style={styles.label}>Graduation Year</Text>
              <TextInput
                style={styles.input}
                placeholder="2026"
                placeholderTextColor={Colors.textMuted}
                value={graduationYear}
                onChangeText={setGraduationYear}
                keyboardType="numeric"
              />
            </View>
            {requestedRole === 'alumni' && (
              <View style={styles.inputGroup}>
                <Text style={styles.label}>Current Job Title & Company</Text>
                <TextInput
                  style={styles.input}
                  placeholder="Senior ML Engineer at AetherCloud Labs"
                  placeholderTextColor={Colors.textMuted}
                  value={companyName}
                  onChangeText={setCompanyName}
                />
              </View>
            )}
            <View style={styles.inputGroup}>
              <Text style={styles.label}>Skills & Interests</Text>
              <TextInput
                style={styles.input}
                placeholder="Python, FastAPI, LangGraph, Cloud Architecture"
                placeholderTextColor={Colors.textMuted}
                value={skillsText}
                onChangeText={setSkillsText}
              />
            </View>
          </View>
        )}

        {wizardStep === 4 && (
          <View style={styles.disclaimerBox}>
            <Text style={[styles.disclaimerText, { fontWeight: '700', marginBottom: 6 }]}>
              Review Registration Summary
            </Text>
            <Text style={styles.disclaimerText}>Name: {fullName}</Text>
            <Text style={styles.disclaimerText}>Email: {email}</Text>
            <Text style={styles.disclaimerText}>Affiliation: {requestedRole.toUpperCase()}</Text>
            {department ? <Text style={styles.disclaimerText}>Department: {department}</Text> : null}
            {companyName ? <Text style={styles.disclaimerText}>Organization: {companyName}</Text> : null}
            <Text style={[styles.disclaimerText, { marginTop: 8 }]}>
              Institutional Security Notice: Alumni affiliations require administrative verification
              before elevated mentoring and referral permissions are granted.
            </Text>
          </View>
        )}

        <View style={{ flexDirection: 'row', gap: 10 }}>
          {wizardStep > 1 && (
            <TouchableOpacity
              style={[styles.primaryButton, { flex: 1, backgroundColor: Colors.textSecondary }]}
              onPress={() => {
                setLocalError(null);
                setWizardStep((prev) => (prev - 1) as 1 | 2 | 3 | 4);
              }}
            >
              <Text style={styles.primaryButtonText}>Back</Text>
            </TouchableOpacity>
          )}
          {wizardStep < 4 ? (
            <TouchableOpacity
              style={[styles.primaryButton, { flex: 1 }]}
              onPress={() => {
                if (wizardStep === 1) {
                  if (!fullName.trim() || !email.trim() || !password || !confirmPassword) {
                    setLocalError('All fields are required.');
                    return;
                  }
                  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
                    setLocalError('Please enter a valid institutional email address.');
                    return;
                  }
                  if (password !== confirmPassword) {
                    setLocalError('Passwords do not match.');
                    return;
                  }
                  if (password.length < 8) {
                    setLocalError('Password must contain at least 8 characters.');
                    return;
                  }
                }
                setLocalError(null);
                setWizardStep((prev) => (prev + 1) as 1 | 2 | 3 | 4);
              }}
            >
              <Text style={styles.primaryButtonText}>Next</Text>
            </TouchableOpacity>
          ) : (
            <TouchableOpacity
              style={[styles.primaryButton, { flex: 1 }, (isSubmitting || isLoading) && styles.buttonDisabled]}
              onPress={handleRegister}
              disabled={isSubmitting || isLoading}
            >
              {isSubmitting || isLoading ? (
                <ActivityIndicator color="#FFFFFF" />
              ) : (
                <Text style={styles.primaryButtonText}>Create Account</Text>
              )}
            </TouchableOpacity>
          )}
        </View>

        <View style={styles.footerRow}>
          <Text style={styles.footerText}>Already have an account?</Text>
          <TouchableOpacity onPress={() => router.push('/(auth)/login')}>
            <Text style={styles.loginLink}>Sign In</Text>
          </TouchableOpacity>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  scrollContent: {
    padding: Spacing.md,
    paddingBottom: Spacing.xxl,
  },
  card: {
    width: '100%',
    maxWidth: 520,
    alignSelf: 'center',
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    borderWidth: 1,
    borderColor: Colors.border,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 6,
    elevation: 3,
  },
  title: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.xxl,
    lineHeight: 32,
    color: Colors.primary,
    paddingRight: 4,
  },
  subtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: Colors.textSecondary,
    marginBottom: Spacing.lg,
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
    color: Colors.error,
    fontSize: Typography.fontSize.sm,
  },
  inputGroup: {
    marginBottom: Spacing.md,
  },
  label: {
    fontSize: Typography.fontSize.sm,
    fontWeight: '600',
    color: Colors.text,
    marginBottom: Spacing.xs,
  },
  input: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
    fontSize: Typography.fontSize.md,
    color: Colors.text,
  },
  roleOption: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    marginBottom: Spacing.xs,
  },
  roleOptionSelected: {
    borderColor: Colors.primary,
    backgroundColor: '#F0F4F8',
  },
  radioCircle: {
    width: 20,
    height: 20,
    borderRadius: 10,
    borderWidth: 2,
    borderColor: Colors.border,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: Spacing.md,
  },
  radioCircleSelected: {
    borderColor: Colors.primary,
  },
  radioDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: Colors.primary,
  },
  roleTextContainer: {
    flex: 1,
  },
  roleLabel: {
    fontSize: Typography.fontSize.sm,
    fontWeight: '600',
    color: Colors.text,
  },
  roleLabelSelected: {
    color: Colors.primary,
  },
  roleDescription: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  disclaimerBox: {
    backgroundColor: '#FEF3C7',
    borderWidth: 1,
    borderColor: '#F59E0B',
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.lg,
  },
  disclaimerText: {
    fontSize: Typography.fontSize.xs,
    color: '#92400E',
    lineHeight: 16,
  },
  primaryButton: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingVertical: Spacing.md,
    alignItems: 'center',
    shadowColor: Colors.primary,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 4,
    elevation: 2,
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  primaryButtonText: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.md,
    fontWeight: 'bold',
  },
  footerRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: Spacing.lg,
  },
  footerText: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginRight: Spacing.xs,
  },
  loginLink: {
    fontSize: Typography.fontSize.sm,
    color: Colors.accentDark,
    fontWeight: 'bold',
  },
});
