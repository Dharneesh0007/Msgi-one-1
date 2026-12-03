import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  ActivityIndicator,
  TextInput,
  StyleSheet,
} from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { MentorProfile } from '../../types/business';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { MSGIGlassCard } from '../../components/ui/MSGIGlassCard';
import { GlassTabs } from '../../components/ui/GlassTabs';
import { StatusBadge, EmptyState } from '../../components/ui/DesignSystem';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

type MentorCategory = 'All' | 'Career' | 'Higher Studies' | 'Startups';

const CATEGORY_KEYWORDS: Record<Exclude<MentorCategory, 'All'>, string[]> = {
  Career: ['career', 'engineering', 'cloud', 'architecture', 'data', 'security', 'java', 'product', 'resume', 'interview', 'ai', 'ml'],
  'Higher Studies': ['graduate', 'research', 'higher', 'studies', 'academic', 'ai', 'machine learning', 'data science'],
  Startups: ['startup', 'entrepreneurship', 'founder', 'mvp', 'product', 'fundraising', 'strategy'],
};

export default function MentorMatchScreen() {
  const router = useRouter();
  const { user } = useAuth();
  const [categoryTab, setCategoryTab] = useState<MentorCategory>('All');
  const [goalQuery, setGoalQuery] = useState('');
  const [mentors, setMentors] = useState<MentorProfile[]>([]);
  const [requests, setRequests] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedMentor, setSelectedMentor] = useState<MentorProfile | null>(null);
  const [topic, setTopic] = useState('AI Career Pathways');
  const [goal, setGoal] = useState('Prepare for engineering leadership and technical interviews');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ text: string; isError?: boolean } | null>(null);

  const loadData = useCallback(async (overrideGoal?: string) => {
    try {
      setLoading(true);
      const activeGoal = (overrideGoal ?? goalQuery).trim();
      const [mRes, rRes] = await Promise.allSettled([
        api.listMentors(activeGoal ? { student_goal: activeGoal } : {}),
        api.getMyMentorRequests(),
      ]);
      setMentors(mRes.status === 'fulfilled' && Array.isArray(mRes.value) ? mRes.value : []);
      setRequests(rRes.status === 'fulfilled' && Array.isArray(rRes.value) ? rRes.value : []);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [goalQuery]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const filteredMentors = useMemo(() => {
    if (categoryTab === 'All') return mentors;
    const keywords = CATEGORY_KEYWORDS[categoryTab] || [];
    return mentors.filter((m) => {
      const hay = `${(m.advisory_topics || []).join(' ')} ${m.headline || ''} ${(m as any).industry || ''}`.toLowerCase();
      return keywords.some((kw) => hay.includes(kw));
    });
  }, [mentors, categoryTab]);

  const handleRequest = async () => {
    if (!selectedMentor) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      await api.submitMentorRequest({
        mentor_id: selectedMentor.id,
        topic: topic.trim() || `${categoryTab} Mentorship`,
        career_goal: goal.trim() || 'Mentorship guidance',
      });
      setFeedback({ text: 'Mentorship request submitted!', isError: false });
      setSelectedMentor(null);
      loadData();
    } catch (err: any) {
      setFeedback({ text: err.message || 'Failed to submit mentorship request.', isError: true });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDecide = async (requestId: string, status: 'accepted' | 'declined' | 'cancelled') => {
    try {
      await api.updateMentorRequest(requestId, status);
      setFeedback({ text: `Mentorship request marked as ${status}.`, isError: false });
      loadData();
    } catch (err: any) {
      setFeedback({ text: err.message || 'Failed to update mentorship request.', isError: true });
    }
  };

  return (
    <ModulePageLayout
      activeNavId="mentors"
      title="MentorMatch"
      subtitle="Get guidance from MSGI alumni across Career, Higher Studies & Startups"
      icon="🎓"
      rightSlot={<StatusBadge label={`${mentors.length} Mentors`} tone="gold" />}
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadData();
      }}
    >
      <View style={styles.tabsWrap}>
        <GlassTabs
          options={[
            { id: 'All', label: 'All', badge: mentors.length },
            { id: 'Career', label: 'Career' },
            { id: 'Higher Studies', label: 'Studies' },
            { id: 'Startups', label: 'Startups' },
          ]}
          selected={categoryTab}
          onSelect={setCategoryTab}
        />
      </View>

      <View style={styles.goalSearchRow}>
        <TextInput
          style={styles.goalSearchInput}
          placeholder="Filter by goal or skill (e.g. Java, AI, Cloud, Startup)..."
          placeholderTextColor={Colors.textMuted}
          value={goalQuery}
          onChangeText={setGoalQuery}
          onSubmitEditing={() => loadData(goalQuery)}
        />
        <TouchableOpacity style={styles.primaryBtn} onPress={() => loadData(goalQuery)}>
          <Text style={styles.primaryBtnText}>Match</Text>
        </TouchableOpacity>
      </View>

      {feedback ? (
        <View style={[styles.feedbackBanner, feedback.isError && styles.errorBanner]}>
          <Text style={[styles.feedbackText, feedback.isError && styles.errorText]}>
            {feedback.text}
          </Text>
        </View>
      ) : null}

      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginVertical: 40 }} />
      ) : filteredMentors.length === 0 ? (
        <EmptyState
          title={`No ${categoryTab} mentors available`}
          description="No verified mentors are currently listed in this category."
        />
      ) : (
        filteredMentors.map((mentor) => (
          <MSGIGlassCard key={mentor.id}>
            <View style={styles.mentorHeader}>
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>{mentor.full_name?.[0] || 'M'}</Text>
              </View>
              <View style={{ flex: 1 }}>
                <View style={styles.nameRow}>
                  <Text style={styles.name}>{mentor.full_name}</Text>
                  <StatusBadge label="Synthetic Demo" tone="gold" />
                </View>
                <Text style={styles.headline}>
                  {mentor.current_title} at {mentor.current_company}
                </Text>
                <Text style={styles.bio}>{mentor.headline}</Text>
                {(mentor as any).match_reason ? (
                  <Text style={styles.matchReason}>
                    Why matched: {(mentor as any).match_reason}
                  </Text>
                ) : null}
              </View>
            </View>

            <View style={styles.topicsRow}>
              {(mentor.advisory_topics || []).map((t) => (
                <View key={t} style={styles.topicChip}>
                  <Text style={styles.topicText}>{t}</Text>
                </View>
              ))}
            </View>

            <View style={styles.footerRow}>
              <Text style={styles.slotsText}>
                {mentor.available_slots} of {mentor.max_active_mentees} slots open
              </Text>
              <View style={styles.actionBtns}>
                <TouchableOpacity
                  style={styles.secondaryBtn}
                  onPress={() => router.push(`/(tabs)/alumni-detail?id=${mentor.user_id}` as any)}
                >
                  <Text style={styles.secondaryBtnText}>View Profile</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.primaryBtn}
                  onPress={() => {
                    setSelectedMentor(mentor);
                    setTopic(mentor.advisory_topics?.[1] || categoryTab);
                    setFeedback(null);
                  }}
                >
                  <Text style={styles.primaryBtnText}>Request Mentorship</Text>
                </TouchableOpacity>
              </View>
            </View>
          </MSGIGlassCard>
        ))
      )}

      {requests.length > 0 && (
        <View style={{ marginTop: Spacing.md }}>
          <Text style={styles.sectionTitle}>My Mentorship Requests ({requests.length})</Text>
          {requests.map((req) => {
            const isStudent = req.student_id === user?.id;
            return (
              <MSGIGlassCard key={req.id}>
                <View style={styles.footerRow}>
                  <Text style={styles.name}>
                    {isStudent ? `To: ${req.mentor_name}` : `From: ${req.student_name}`}
                  </Text>
                  <StatusBadge label={String(req.status).toUpperCase()} tone="navy" />
                </View>
                <Text style={styles.headline}>
                  Topic: {req.topic} • Goal: {req.career_goal}
                </Text>
                {req.status === 'pending' && (
                  <View style={[styles.topicsRow, { marginTop: Spacing.sm }]}>
                    {!isStudent ? (
                      <>
                        <TouchableOpacity
                          style={[styles.primaryBtn, { backgroundColor: Colors.success }]}
                          onPress={() => handleDecide(req.id, 'accepted')}
                        >
                          <Text style={styles.primaryBtnText}>Accept</Text>
                        </TouchableOpacity>
                        <TouchableOpacity
                          style={[styles.primaryBtn, { backgroundColor: Colors.error }]}
                          onPress={() => handleDecide(req.id, 'declined')}
                        >
                          <Text style={styles.primaryBtnText}>Decline</Text>
                        </TouchableOpacity>
                      </>
                    ) : (
                      <TouchableOpacity
                        style={[styles.primaryBtn, { backgroundColor: Colors.textSecondary }]}
                        onPress={() => handleDecide(req.id, 'cancelled')}
                      >
                        <Text style={styles.primaryBtnText}>Cancel Request</Text>
                      </TouchableOpacity>
                    )}
                  </View>
                )}
              </MSGIGlassCard>
            );
          })}
        </View>
      )}

      {selectedMentor && (
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Request Mentorship</Text>
            <Text style={styles.headline}>Mentor: {selectedMentor.full_name}</Text>

            <Text style={styles.inputLabel}>Advisory Topic</Text>
            <TextInput style={styles.input} value={topic} onChangeText={setTopic} />

            <Text style={styles.inputLabel}>Career Goal</Text>
            <TextInput
              style={[styles.input, { minHeight: 72 }]}
              value={goal}
              onChangeText={setGoal}
              multiline
            />

            <View style={styles.modalActions}>
              <TouchableOpacity
                style={[styles.primaryBtn, { flex: 1, backgroundColor: Colors.textSecondary }]}
                onPress={() => setSelectedMentor(null)}
              >
                <Text style={styles.primaryBtnText}>Cancel</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.primaryBtn, { flex: 1 }]}
                onPress={handleRequest}
                disabled={submitting}
              >
                <Text style={styles.primaryBtnText}>{submitting ? 'Sending...' : 'Submit'}</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  tabsWrap: { alignItems: 'center', marginBottom: Spacing.md },
  feedbackBanner: {
    backgroundColor: '#ECFDF5',
    borderColor: '#6EE7B7',
    borderWidth: 1,
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.md,
  },
  errorBanner: { backgroundColor: '#FEE2E2', borderColor: Colors.error },
  feedbackText: { ...Typography.presets.label, color: '#065F46', fontSize: Typography.fontSize.sm },
  errorText: { color: '#991B1B' },
  mentorHeader: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: { color: Colors.accentLight, fontWeight: '700', fontSize: 18 },
  nameRow: { flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  name: { ...Typography.presets.label, fontSize: Typography.fontSize.md, color: Colors.primaryDark },
  headline: { ...Typography.presets.label, fontSize: 12.5, color: Colors.primary, marginTop: 2 },
  bio: { ...Typography.presets.body, fontSize: 12.5, color: Colors.textSecondary, marginTop: 3 },
  topicsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: Spacing.sm },
  topicChip: {
    backgroundColor: '#EFF6FF',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  topicText: { fontSize: 11, color: Colors.primary, fontWeight: '600' },
  footerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    marginTop: Spacing.md,
    gap: Spacing.sm,
  },
  slotsText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary },
  actionBtns: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  secondaryBtn: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  secondaryBtnText: { color: Colors.primary, fontSize: 12, fontWeight: '700' },
  primaryBtn: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 14,
    paddingVertical: 8,
    alignItems: 'center',
  },
  primaryBtnText: { color: '#FFFFFF', fontSize: 12, fontWeight: '700' },
  sectionTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.lg,
    color: Colors.primary,
    marginBottom: Spacing.sm,
  },
  modalBackdrop: {
    position: 'absolute',
    inset: 0 as any,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: Spacing.md,
  },
  modalCard: {
    width: '100%',
    maxWidth: 440,
    backgroundColor: '#FFFFFF',
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
  },
  modalTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.xl,
    color: Colors.primary,
    marginBottom: 4,
  },
  inputLabel: {
    ...Typography.presets.label,
    fontSize: Typography.fontSize.xs,
    color: Colors.text,
    marginTop: Spacing.md,
    marginBottom: 4,
  },
  input: {
    ...Typography.presets.body,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: 10,
    color: Colors.text,
  },
  modalActions: {
    flexDirection: 'row',
    gap: Spacing.sm,
    marginTop: Spacing.lg,
  },
  goalSearchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.xs,
    marginBottom: Spacing.md,
  },
  goalSearchInput: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: 9,
    color: Colors.text,
    fontSize: Typography.fontSize.sm,
  },
  matchReason: {
    fontSize: Typography.fontSize.xs,
    color: '#0F766E',
    fontWeight: '600',
    marginTop: 4,
  },
});
