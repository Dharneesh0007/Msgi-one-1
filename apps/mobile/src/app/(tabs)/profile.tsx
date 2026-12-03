/**
 * MSGI One — Mobile User Profile & Account Settings Screen
 * Features: View profile, role badge, privacy compliance indicators, editable fields, and Sign Out.
 */

import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
} from 'react-native';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../lib/api';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { Shield3D } from '../../components/three/Shield3D';
import { ResumeWorkspaceCard } from '../../components/profile/ResumeWorkspaceCard';
import {
  AvatarConfigState,
  AvatarPreviewBadge,
  DEFAULT_AVATAR_CONFIG,
  MSGIAvatarBuilder,
} from '../../components/avatar/MSGIAvatarBuilder';

export default function ProfileScreen() {
  const { user, activeRole, roles, switchRole, signOut, refreshProfile } = useAuth();

  const [isEditing, setIsEditing] = useState(false);
  const [editingAvatar, setEditingAvatar] = useState(false);
  const [avatarConfig, setAvatarConfig] = useState<AvatarConfigState>(DEFAULT_AVATAR_CONFIG);
  const [locationPrefs, setLocationPrefs] = useState<any | null>(null);
  const [learningEnrollments, setLearningEnrollments] = useState<any[]>([]);
  const [firstName, setFirstName] = useState(user?.first_name || '');
  const [lastName, setLastName] = useState(user?.last_name || '');
  const [isSaving, setIsSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  useEffect(() => {
    Promise.allSettled([
      api.getMyAvatar(),
      api.getLocationPreferences(),
      api.getMyLearning(),
    ]).then(([avRes, locRes, learnRes]) => {
      if (avRes.status === 'fulfilled' && avRes.value) setAvatarConfig(avRes.value);
      if (locRes.status === 'fulfilled' && locRes.value) setLocationPrefs(locRes.value);
      if (learnRes.status === 'fulfilled') {
        const list = Array.isArray((learnRes.value as any)?.data)
          ? (learnRes.value as any).data
          : Array.isArray(learnRes.value)
          ? learnRes.value
          : [];
        setLearningEnrollments(list);
      }
    });
  }, []);

  const handleSaveAvatar = async () => {
    setIsSaving(true);
    try {
      const saved = await api.saveMyAvatar(avatarConfig);
      setAvatarConfig(saved);
      setEditingAvatar(false);
      setSaveMessage('Custom avatar saved.');
    } catch (err: any) {
      setSaveMessage(err.message || 'Failed to save avatar.');
    } finally {
      setIsSaving(false);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    setSaveMessage(null);
    try {
      await api.updateMyProfile({
        first_name: firstName.trim(),
        last_name: lastName.trim(),
      });
      await refreshProfile();
      setSaveMessage('Profile successfully updated.');
      setIsEditing(false);
    } catch (err: any) {
      setSaveMessage(err.message || 'Failed to update profile.');
    } finally {
      setIsSaving(false);
    }
  };

  const handleSignOut = async () => {
    try {
      await signOut();
    } catch (err: any) {
      console.error('Sign out error:', err);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="profile"
      title="Institutional Profile"
      subtitle="Account details, role perspective & privacy compliance"
      icon="👤"
      rightSlot={<Shield3D size={44} />}
    >
      {/* LinkedIn-Style Institutional Identity Header */}
      <View style={styles.profileCard}>
        <AvatarPreviewBadge config={avatarConfig} size={82} />
        <TouchableOpacity onPress={() => setEditingAvatar(!editingAvatar)} style={{ marginTop: 6 }}>
          <Text style={styles.editActionText}>
            {editingAvatar ? 'Close Avatar Editor' : 'Customize Avatar'}
          </Text>
        </TouchableOpacity>

        <Text style={[styles.fullName, { marginTop: Spacing.xs }]}>
          {user?.first_name ? `${user.first_name} ${user.last_name || ''}` : 'Institutional Member'}
        </Text>
        <Text style={styles.emailText}>
          {user?.alumni_profile?.headline ||
            (activeRole === 'student' && user?.student_profile?.degree_program
              ? `${user.student_profile.degree_program} • ${user.student_profile.department || 'MSEC'}`
              : activeRole === 'admin'
              ? 'Institutional Administrator • MSEC'
              : 'Meenakshi Sundararajan Engineering College')}
        </Text>
        {locationPrefs && locationPrefs.sharing_mode !== 'hidden' && locationPrefs.city ? (
          <Text style={[styles.emailText, { marginBottom: 4 }]}>
            📍 {locationPrefs.city}
            {locationPrefs.country_name ? `, ${locationPrefs.country_name}` : ''} ({locationPrefs.sharing_mode})
          </Text>
        ) : (
          <Text style={[styles.emailText, { marginBottom: 4 }]}>🔒 Location Hidden (Default)</Text>
        )}

        <View style={styles.badgeRow}>
          <View style={styles.roleBadge}>
            <Text style={styles.roleBadgeText}>{activeRole.toUpperCase()}</Text>
          </View>
          {user?.is_verified ? (
            <View style={styles.verifiedBadge}>
              <Text style={styles.verifiedBadgeText}>✓ VERIFIED</Text>
            </View>
          ) : (
            <View style={styles.unverifiedBadge}>
              <Text style={styles.unverifiedBadgeText}>UNVERIFIED</Text>
            </View>
          )}
        </View>
      </View>

      {editingAvatar && (
        <View style={styles.sectionCard}>
          <MSGIAvatarBuilder value={avatarConfig} onChange={setAvatarConfig} showGlobeToggle />
          <TouchableOpacity style={[styles.saveButton, { marginTop: Spacing.sm }]} onPress={handleSaveAvatar}>
            <Text style={styles.saveButtonText}>Save Avatar Configuration</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Role-Adaptive LinkedIn-Style Identity Sections */}
      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>Education & Experience</Text>
        {user?.student_profile && (
          <View style={styles.fieldGroup}>
            <Text style={styles.fieldLabel}>Education</Text>
            <Text style={styles.fieldValue}>
              {user.student_profile.degree_program || 'B.E. / B.Tech'} — {user.student_profile.department || 'Engineering'}
              {user.student_profile.expected_graduation_year ? ` (Class of ${user.student_profile.expected_graduation_year})` : ''}
            </Text>
          </View>
        )}
        {user?.alumni_profile && (
          <>
            <View style={styles.fieldGroup}>
              <Text style={styles.fieldLabel}>Current Position</Text>
              <Text style={styles.fieldValue}>
                {user.alumni_profile.current_title || 'Professional'}
                {user.alumni_profile.current_company ? ` at ${user.alumni_profile.current_company}` : ''}
              </Text>
            </View>
            <View style={styles.fieldGroup}>
              <Text style={styles.fieldLabel}>Alma Mater</Text>
              <Text style={styles.fieldValue}>
                {user.alumni_profile.degree || 'B.Tech'} • {user.alumni_profile.major || 'Engineering'}
                {user.alumni_profile.graduation_year ? ` (${user.alumni_profile.graduation_year})` : ''}
              </Text>
            </View>
          </>
        )}
        {learningEnrollments.length > 0 && (
          <View style={styles.fieldGroup}>
            <Text style={styles.fieldLabel}>Learning & Courses</Text>
            <Text style={styles.fieldValue}>
              {learningEnrollments.length} active course enrollment(s) in Learning Academy
            </Text>
          </View>
        )}
      </View>

      {/* Multi-Role Switcher (Only for users holding multiple authorized roles) */}
      {roles.length > 1 && (
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Active Role Perspective</Text>
          <View style={[styles.badgeRow, { marginTop: Spacing.sm, flexWrap: 'wrap' }]}>
            {roles.map((r) => {
              const isSelected = r === activeRole;
              return (
                <TouchableOpacity
                  key={r}
                  onPress={() => switchRole(r)}
                  accessibilityRole="button"
                  accessibilityLabel={`Switch role to ${r}`}
                  style={[
                    styles.roleBadge,
                    isSelected
                      ? { backgroundColor: Colors.primary }
                      : { backgroundColor: Colors.borderLight, borderWidth: 1, borderColor: Colors.border },
                  ]}
                >
                  <Text
                    style={[
                      styles.roleBadgeText,
                      { color: isSelected ? '#FFFFFF' : Colors.text },
                    ]}
                  >
                    {r.toUpperCase()}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </View>
      )}

      {/* Edit Profile Section */}
      <View style={styles.sectionCard}>
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Profile Details</Text>
          <TouchableOpacity onPress={() => setIsEditing(!isEditing)}>
            <Text style={styles.editActionText}>{isEditing ? 'Cancel' : 'Edit'}</Text>
          </TouchableOpacity>
        </View>

        {saveMessage && (
          <View style={styles.messageBanner}>
            <Text style={styles.messageText}>{saveMessage}</Text>
          </View>
        )}

        <View style={styles.fieldGroup}>
          <Text style={styles.fieldLabel}>First Name</Text>
          {isEditing ? (
            <TextInput
              style={styles.input}
              value={firstName}
              onChangeText={setFirstName}
              autoCapitalize="words"
            />
          ) : (
            <Text style={styles.fieldValue}>{user?.first_name || 'Not set'}</Text>
          )}
        </View>

        <View style={styles.fieldGroup}>
          <Text style={styles.fieldLabel}>Last Name</Text>
          {isEditing ? (
            <TextInput
              style={styles.input}
              value={lastName}
              onChangeText={setLastName}
              autoCapitalize="words"
            />
          ) : (
            <Text style={styles.fieldValue}>{user?.last_name || 'Not set'}</Text>
          )}
        </View>

        <View style={styles.fieldGroup}>
          <Text style={styles.fieldLabel}>Registered Email</Text>
          <Text style={styles.fieldValueReadOnly}>{user?.email} (Institutional Read-Only)</Text>
        </View>

        <View style={styles.fieldGroup}>
          <Text style={styles.fieldLabel}>Assigned Roles</Text>
          <Text style={styles.fieldValueReadOnly}>
            {user?.roles?.join(', ') || 'student'} (Server-Enforced RBAC)
          </Text>
        </View>

        {isEditing && (
          <TouchableOpacity
            style={[styles.saveButton, isSaving && styles.buttonDisabled]}
            onPress={handleSave}
            disabled={isSaving}
          >
            {isSaving ? (
              <ActivityIndicator color="#FFFFFF" />
            ) : (
              <Text style={styles.saveButtonText}>Save Changes</Text>
            )}
          </TouchableOpacity>
        )}
      </View>

      {/* Resume Workspace */}
      <ResumeWorkspaceCard />

      {/* FERPA / GDPR Privacy Notice */}
      <View style={styles.privacyCard}>
        <Text style={styles.privacyTitle}>🔒 Privacy & Compliance Assurance</Text>
        <Text style={styles.privacyText}>
          Under FERPA and institutional data policy, your email address, phone number, and physical
          coordinates are never exposed to public directory searches without your explicit consent.
        </Text>
      </View>

      {/* Account Actions */}
      <View style={styles.actionsContainer}>
        <TouchableOpacity style={styles.signOutButton} onPress={handleSignOut}>
          <Text style={styles.signOutButtonText}>Sign Out</Text>
        </TouchableOpacity>
      </View>
    </ModulePageLayout>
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
    width: '100%',
    maxWidth: 720,
    alignSelf: 'center',
  },
  profileCard: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    alignItems: 'center',
    marginBottom: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.border,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 4,
    elevation: 2,
  },
  avatarCrest: {
    width: 72,
    height: 72,
    borderRadius: BorderRadius.full,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: Spacing.sm,
  },
  avatarText: {
    fontSize: Typography.fontSize.title,
    fontWeight: 'bold',
    color: Colors.accent,
  },
  fullName: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.xl,
    lineHeight: 28,
    color: Colors.primary,
    paddingHorizontal: 4,
    textAlign: 'center',
  },
  emailText: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginTop: 2,
    paddingHorizontal: 4,
  },
  badgeRow: {
    flexDirection: 'row',
    gap: Spacing.xs,
    marginTop: Spacing.sm,
  },
  roleBadge: {
    backgroundColor: '#EFF6FF',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: BorderRadius.sm,
  },
  roleBadgeText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
    color: Colors.primary,
  },
  verifiedBadge: {
    backgroundColor: '#DCFCE7',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: BorderRadius.sm,
  },
  verifiedBadgeText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
    color: '#15803D',
  },
  unverifiedBadge: {
    backgroundColor: '#F1F5F9',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: BorderRadius.sm,
  },
  unverifiedBadgeText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
    color: Colors.textMuted,
  },
  sectionCard: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  sectionTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.md,
    fontWeight: 'bold',
    color: Colors.text,
  },
  editActionText: {
    fontSize: Typography.fontSize.sm,
    fontWeight: 'bold',
    color: Colors.primary,
  },
  messageBanner: {
    backgroundColor: '#ECFDF5',
    padding: Spacing.sm,
    borderRadius: BorderRadius.sm,
    marginBottom: Spacing.md,
  },
  messageText: {
    color: '#065F46',
    fontSize: Typography.fontSize.xs,
  },
  fieldGroup: {
    marginBottom: Spacing.md,
  },
  fieldLabel: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
    color: Colors.textSecondary,
    marginBottom: 4,
    textTransform: 'uppercase',
  },
  fieldValue: {
    fontSize: Typography.fontSize.md,
    color: Colors.text,
  },
  fieldValueReadOnly: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    fontStyle: 'italic',
  },
  input: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.sm,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
    fontSize: Typography.fontSize.md,
    color: Colors.text,
  },
  saveButton: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.sm,
    paddingVertical: Spacing.sm,
    alignItems: 'center',
    marginTop: Spacing.xs,
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  saveButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
    fontSize: Typography.fontSize.sm,
  },
  privacyCard: {
    backgroundColor: '#F0FDF4',
    borderWidth: 1,
    borderColor: '#BBF7D0',
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.lg,
  },
  privacyTitle: {
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
    color: '#166534',
    marginBottom: 4,
  },
  privacyText: {
    fontSize: Typography.fontSize.xs,
    color: '#15803D',
    lineHeight: 16,
  },
  actionsContainer: {
    alignItems: 'center',
  },
  signOutButton: {
    width: '100%',
    backgroundColor: '#FEE2E2',
    borderWidth: 1,
    borderColor: '#FCA5A5',
    borderRadius: BorderRadius.md,
    paddingVertical: Spacing.md,
    alignItems: 'center',
  },
  signOutButtonText: {
    color: Colors.error,
    fontWeight: 'bold',
    fontSize: Typography.fontSize.md,
  },
});
