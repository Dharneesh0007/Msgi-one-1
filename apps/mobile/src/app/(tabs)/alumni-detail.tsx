import React, { useCallback, useEffect, useState } from 'react';
import { View, Text, TouchableOpacity, ActivityIndicator, StyleSheet } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { api } from '../../lib/api';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { MSGIGlassCard } from '../../components/ui/MSGIGlassCard';
import { StatusBadge, EmptyState } from '../../components/ui/DesignSystem';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

export default function AlumniDetailScreen() {
  const { id } = useLocalSearchParams<{ id?: string }>();
  const router = useRouter();
  const [alumnus, setAlumnus] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [requesting, setRequesting] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadDetail = useCallback(async () => {
    if (!id) {
      setLoading(false);
      return;
    }
    try {
      setLoading(true);
      const data = await api.getAlumniDetails(String(id));
      setAlumnus(data || null);
    } catch {
      setAlumnus(null);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  const handleRequestMentorship = async () => {
    if (!alumnus) return;
    setRequesting(true);
    setFeedback(null);
    try {
      const mentors = await api.listMentors();
      const match = (mentors || []).find(
        (m: any) => m.user_id === alumnus.user_id || m.full_name === alumnus.full_name
      );
      if (!match) {
        setFeedback('No active MentorMatch profile found for this alumnus.');
        return;
      }
      await api.submitMentorRequest({
        mentor_id: match.id,
        topic: alumnus.skills?.[0] || alumnus.industry || 'Career Mentorship',
        career_goal: `Connect with ${alumnus.full_name} regarding ${alumnus.major}`,
      });
      setFeedback('Mentorship request submitted!');
    } catch (err: any) {
      setFeedback(err.message || 'Failed to submit mentorship request.');
    } finally {
      setRequesting(false);
    }
  };

  const locationText =
    alumnus?.city && alumnus?.country
      ? `${alumnus.city}, ${alumnus.country}`
      : alumnus?.country || 'Location Not Available';

  return (
    <ModulePageLayout
      activeNavId="network"
      title={alumnus?.full_name || 'Alumni Profile'}
      subtitle={alumnus?.headline || 'Verified Institutional Alumnus'}
      icon="🎓"
    >
      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginVertical: 40 }} />
      ) : !alumnus ? (
        <EmptyState
          title="Alumni profile unavailable"
          description="This profile could not be found or is restricted by institutional privacy rules."
        />
      ) : (
        <>
          {feedback ? (
            <View style={styles.feedbackBanner}>
              <Text style={styles.feedbackText}>{feedback}</Text>
            </View>
          ) : null}

          <MSGIGlassCard variant="strong">
            <View style={styles.headerRow}>
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>{alumnus.full_name?.[0] || 'A'}</Text>
              </View>
              <View style={{ flex: 1 }}>
                <View style={styles.nameRow}>
                  <Text style={styles.name}>{alumnus.full_name}</Text>
                  {alumnus.is_verified && <StatusBadge label="✓ Verified" tone="success" />}
                </View>
                <Text style={styles.role}>
                  {alumnus.current_title || 'Alumni'}
                  {alumnus.current_company ? ` at ${alumnus.current_company}` : ''}
                </Text>
                <Text style={styles.meta}>📍 {locationText}</Text>
              </View>
            </View>
          </MSGIGlassCard>

          <MSGIGlassCard>
            <Text style={styles.sectionTitle}>Education & Career</Text>
            <Text style={styles.detailLine}>
              Degree: {alumnus.degree || 'Degree'} in {alumnus.major || 'Engineering'} (Class of {alumnus.graduation_year})
            </Text>
            {alumnus.industry ? (
              <Text style={styles.detailLine}>Industry: {alumnus.industry}</Text>
            ) : null}
            {alumnus.bio ? <Text style={styles.bio}>{alumnus.bio}</Text> : null}
          </MSGIGlassCard>

          {Array.isArray(alumnus.skills) && alumnus.skills.length > 0 && (
            <MSGIGlassCard>
              <Text style={styles.sectionTitle}>Skills</Text>
              <View style={styles.skillsRow}>
                {alumnus.skills.map((s: string) => (
                  <View key={s} style={styles.skillChip}>
                    <Text style={styles.skillText}>{s}</Text>
                  </View>
                ))}
              </View>
            </MSGIGlassCard>
          )}

          <View style={styles.actionsRow}>
            <TouchableOpacity
              style={styles.primaryBtn}
              onPress={handleRequestMentorship}
              disabled={requesting}
            >
              <Text style={styles.primaryBtnText}>
                {requesting ? 'Submitting...' : 'Request Mentorship'}
              </Text>
            </TouchableOpacity>
            {alumnus.current_company ? (
              <TouchableOpacity
                style={styles.secondaryBtn}
                onPress={() =>
                  router.push(`/(tabs)/company-detail?name=${encodeURIComponent(alumnus.current_company)}` as any)
                }
              >
                <Text style={styles.secondaryBtnText}>View Company</Text>
              </TouchableOpacity>
            ) : null}
          </View>
        </>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  feedbackBanner: {
    backgroundColor: '#EFF6FF',
    borderColor: '#93C5FD',
    borderWidth: 1,
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.md,
  },
  feedbackText: { ...Typography.presets.label, color: Colors.primary, fontSize: Typography.fontSize.sm },
  headerRow: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md },
  avatar: {
    width: 60,
    height: 60,
    borderRadius: 30,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: { color: Colors.accent, fontSize: 24, fontWeight: '700' },
  nameRow: { flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  name: { ...Typography.presets.displayHeading, fontSize: 20, color: Colors.primaryDark },
  role: { ...Typography.presets.label, fontSize: 14, color: Colors.textSecondary, marginTop: 2 },
  meta: { ...Typography.presets.body, fontSize: 12.5, color: Colors.primary, marginTop: 4 },
  sectionTitle: { ...Typography.presets.displayHeading, fontSize: 16, color: Colors.primary, marginBottom: 8 },
  detailLine: { ...Typography.presets.body, fontSize: 14, color: Colors.text, marginBottom: 4 },
  bio: { ...Typography.presets.body, fontSize: 13.5, color: Colors.textSecondary, marginTop: 8, lineHeight: 20 },
  skillsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  skillChip: { backgroundColor: '#EFF6FF', borderRadius: BorderRadius.full, paddingHorizontal: 10, paddingVertical: 5 },
  skillText: { fontSize: 12, color: Colors.primary, fontWeight: '600' },
  actionsRow: { flexDirection: 'row', gap: Spacing.sm, flexWrap: 'wrap' },
  primaryBtn: {
    flex: 1,
    minWidth: 160,
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingVertical: 13,
    alignItems: 'center',
  },
  primaryBtnText: { ...Typography.presets.button, color: '#FFFFFF', fontSize: 14 },
  secondaryBtn: {
    flex: 1,
    minWidth: 140,
    backgroundColor: 'rgba(255, 255, 255, 0.85)',
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingVertical: 13,
    alignItems: 'center',
  },
  secondaryBtnText: { ...Typography.presets.button, color: Colors.primary, fontSize: 14 },
});
