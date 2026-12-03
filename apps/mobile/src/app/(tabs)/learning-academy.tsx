import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ActivityIndicator,
  Modal,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { api } from '@/lib/api';
import { CourseEnrollmentItem, LearningResourceItem } from '@/types/business';
import { Colors, Glass, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { GlassTabs } from '@/components/ui/GlassTabs';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';
import { ExternalCoursesPanel } from '@/components/learning/ExternalCoursesPanel';

type LearningTab = 'external' | 'catalog' | 'my_learning';

function getProgressLabel(pct: number): { label: string; tone: 'muted' | 'gold' | 'success' } {
  if (pct >= 100) return { label: 'Completed', tone: 'success' };
  if (pct > 0) return { label: `In Progress (${pct}%)`, tone: 'gold' };
  return { label: 'Not Started', tone: 'muted' };
}

export default function LearningAcademyScreen() {
  const [courses, setCourses] = useState<LearningResourceItem[]>([]);
  const [enrollments, setEnrollments] = useState<CourseEnrollmentItem[]>([]);
  const [tab, setTab] = useState<LearningTab>('external');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [selected, setSelected] = useState<LearningResourceItem | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [resList, myRes] = await Promise.all([
        api.listLearningResources(),
        api.getMyLearning().catch(() => ({ data: [] as CourseEnrollmentItem[] })),
      ]);
      setCourses(Array.isArray((resList as any)?.data) ? (resList as any).data : Array.isArray(resList) ? resList : []);
      setEnrollments(Array.isArray((myRes as any)?.data) ? (myRes as any).data : Array.isArray(myRes) ? myRes : []);
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to load Learning Academy.' });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const enrollmentByResource = useMemo(() => {
    const map: Record<string, CourseEnrollmentItem> = {};
    enrollments.forEach((e) => {
      map[e.resource_id] = e;
    });
    return map;
  }, [enrollments]);

  const filteredCourses = useMemo(() => {
    const q = search.trim().toLowerCase();
    return courses.filter((c) => {
      if (tab === 'my_learning' && !enrollmentByResource[c.resource_id]) return false;
      if (!q) return true;
      return (
        c.title.toLowerCase().includes(q) ||
        c.target_skill.toLowerCase().includes(q) ||
        c.provider.toLowerCase().includes(q) ||
        c.difficulty.toLowerCase().includes(q)
      );
    });
  }, [courses, tab, search, enrollmentByResource]);

  const handleEnroll = async (resourceId: string) => {
    setBusyId(resourceId);
    setFeedback(null);
    try {
      const res = await api.enrollInCourse(resourceId);
      const updatedEnr = (res as any)?.data ?? res; if (updatedEnr?.id) {
        setEnrollments((prev) => [...prev.filter((e) => e.resource_id !== resourceId), updatedEnr]);
      }
      setFeedback({ type: 'success', text: 'Enrolled successfully! Track your progress below.' });
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to enroll in course.' });
    } finally {
      setBusyId(null);
    }
  };

  const handleUpdateProgress = async (enrollment: CourseEnrollmentItem, pct: number) => {
    setBusyId(enrollment.resource_id);
    setFeedback(null);
    try {
      const res = await api.updateLearningProgress(enrollment.id, pct);
      const updatedEnr = (res as any)?.data ?? res; if (updatedEnr?.id) {
        setEnrollments((prev) =>
          prev.map((e) => (e.id === enrollment.id ? updatedEnr : e))
        );
      }
      setFeedback({
        type: 'success',
        text: pct >= 100 ? 'Course marked Completed!' : `Progress updated to ${pct}%.`,
      });
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to update course progress.' });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="learning"
      title="Learning Academy"
      subtitle="Skill-gap courses, certifications & alumni-curated tracks"
      icon="📚"
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadData();
      }}
      rightSlot={
        <View style={styles.countPill}>
          <Text style={styles.countPillText}>{courses.length} Courses</Text>
        </View>
      }
    >
      <GlassTabs
        selected={tab}
        onSelect={setTab}
        options={[
          { id: 'external', label: 'External Providers' },
          { id: 'catalog', label: 'All Courses', badge: courses.length },
          { id: 'my_learning', label: 'My Learning', badge: enrollments.length },
        ]}
      />

      {tab === 'external' ? (
        <ExternalCoursesPanel />
      ) : (
        <>

      <MSGIGlassCard style={styles.searchCard}>
        <TextInput
          style={styles.searchInput}
          placeholder="Search courses by title, skill, or difficulty..."
          placeholderTextColor={Colors.textMuted}
          value={search}
          onChangeText={setSearch}
        />
      </MSGIGlassCard>

      {feedback && (
        <View style={[styles.banner, feedback.type === 'success' ? styles.bannerSuccess : styles.bannerError]}>
          <Text style={feedback.type === 'success' ? styles.bannerSuccessText : styles.bannerErrorText}>
            {feedback.text}
          </Text>
        </View>
      )}

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={Colors.primary} />
        </View>
      ) : filteredCourses.length === 0 ? (
        <EmptyState
          title={tab === 'my_learning' ? 'No enrolled courses yet' : 'No matching courses'}
          description={
            tab === 'my_learning'
              ? 'Enroll in any course from All Courses to track your learning progress.'
              : 'Try a different search keyword.'
          }
        />
      ) : (
        <View style={styles.list}>
          {filteredCourses.map((course) => {
            const enr = enrollmentByResource[course.resource_id];
            const progressInfo = enr ? getProgressLabel(enr.progress_percentage) : null;
            const isBusy = busyId === course.resource_id;

            return (
              <MSGIGlassCard key={course.resource_id} variant="strong" style={styles.card}>
                <View style={styles.cardTop}>
                  <View style={styles.badgeRow}>
                    <StatusBadge label={course.difficulty} tone="navy" />
                    <StatusBadge label={course.target_skill} tone="gold" />
                    {progressInfo && (
                      <StatusBadge label={progressInfo.label} tone={progressInfo.tone} />
                    )}
                  </View>
                  <Text style={styles.ratingText}>★ {course.rating.toFixed(1)}</Text>
                </View>

                <Text style={styles.cardTitle}>{course.title}</Text>
                <Text style={styles.metaText}>
                  {course.provider} • {course.duration_hours} hrs • Provenance: synthetic_demo
                </Text>

                {enr && (
                  <View style={styles.progressTrack}>
                    <View style={[styles.progressFill, { width: `${enr.progress_percentage}%` }]} />
                  </View>
                )}

                <View style={styles.actionRow}>
                  <Pressable style={styles.secondaryBtn} onPress={() => setSelected(course)}>
                    <Text style={styles.secondaryBtnText}>Course Details</Text>
                  </Pressable>

                  {!enr ? (
                    <Pressable
                      style={styles.primaryBtn}
                      disabled={isBusy}
                      onPress={() => handleEnroll(course.resource_id)}
                    >
                      {isBusy ? (
                        <ActivityIndicator size="small" color={Colors.card} />
                      ) : (
                        <Text style={styles.primaryBtnText}>Enroll</Text>
                      )}
                    </Pressable>
                  ) : (
                    <>
                      {enr.progress_percentage < 50 && (
                        <Pressable
                          style={styles.secondaryBtn}
                          disabled={isBusy}
                          onPress={() => handleUpdateProgress(enr, 50)}
                        >
                          <Text style={styles.secondaryBtnText}>Mark 50%</Text>
                        </Pressable>
                      )}
                      {enr.progress_percentage < 100 && (
                        <Pressable
                          style={styles.primaryBtn}
                          disabled={isBusy}
                          onPress={() => handleUpdateProgress(enr, 100)}
                        >
                          <Text style={styles.primaryBtnText}>Mark Completed</Text>
                        </Pressable>
                      )}
                    </>
                  )}
                </View>
              </MSGIGlassCard>
            );
          })}
        </View>
      )}

      <Modal visible={Boolean(selected)} transparent animationType="fade" onRequestClose={() => setSelected(null)}>
        <View style={styles.modalOverlay}>
          <MSGIGlassCard variant="strong" style={styles.modalCard}>
            {selected && (
              <>
                <View style={styles.modalHeader}>
                  <Text style={styles.modalTitle}>{selected.title}</Text>
                  <Pressable onPress={() => setSelected(null)}>
                    <Text style={styles.closeText}>✕</Text>
                  </Pressable>
                </View>
                <Text style={styles.modalSub}>
                  {selected.provider} • {selected.difficulty} • {selected.duration_hours} hours
                </Text>
                <Text style={styles.modalBody}>
                  Target Skill: {selected.target_skill}. Curated for MSGI students and alumni to build production-ready mastery.
                </Text>
                <Text style={styles.modalMeta}>
                  Resource ID: {selected.resource_id} • Rating: {selected.rating.toFixed(1)}/5.0
                </Text>
                <View style={styles.actionRow}>
                  <Pressable style={styles.secondaryBtn} onPress={() => setSelected(null)}>
                    <Text style={styles.secondaryBtnText}>Close</Text>
                  </Pressable>
                  {!enrollmentByResource[selected.resource_id] && (
                    <Pressable
                      style={styles.primaryBtn}
                      onPress={() => {
                        const rid = selected.resource_id;
                        setSelected(null);
                        handleEnroll(rid);
                      }}
                    >
                      <Text style={styles.primaryBtnText}>Enroll Now</Text>
                    </Pressable>
                  )}
                </View>
              </>
            )}
          </MSGIGlassCard>
        </View>
      </Modal>
        </>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  countPill: {
    backgroundColor: '#FEF3C7',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
  },
  countPillText: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.primary,
  },
  searchCard: {
    padding: 4,
    marginBottom: 14,
  },
  searchInput: {
    paddingHorizontal: 14,
    paddingVertical: 10,
    fontSize: 14,
    color: Colors.text,
  },
  center: {
    paddingVertical: 48,
    alignItems: 'center',
  },
  list: {
    gap: 12,
  },
  card: {
    padding: 18,
    gap: 8,
  },
  cardTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 8,
  },
  badgeRow: {
    flexDirection: 'row',
    gap: 6,
    flexWrap: 'wrap',
  },
  ratingText: {
    fontSize: 13,
    fontWeight: '700',
    color: Colors.accentDark,
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: '700',
    fontFamily: Typography.fontFamily.serif,
    color: Colors.primary,
  },
  metaText: {
    fontSize: 12,
    color: Colors.textMuted,
  },
  progressTrack: {
    height: 7,
    backgroundColor: Colors.border,
    borderRadius: 999,
    overflow: 'hidden',
    marginTop: 4,
  },
  progressFill: {
    height: '100%',
    backgroundColor: Colors.accent,
    borderRadius: 999,
  },
  actionRow: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 6,
    flexWrap: 'wrap',
  },
  primaryBtn: {
    backgroundColor: Colors.primary,
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 10,
  },
  primaryBtnText: {
    color: Colors.card,
    fontWeight: '700',
    fontSize: 13,
  },
  secondaryBtn: {
    backgroundColor: Glass.background,
    borderWidth: 1,
    borderColor: Colors.border,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 10,
  },
  secondaryBtnText: {
    color: Colors.primary,
    fontWeight: '700',
    fontSize: 13,
  },
  banner: {
    padding: 12,
    borderRadius: 10,
    marginBottom: 12,
  },
  bannerSuccess: {
    backgroundColor: '#DCFCE7',
  },
  bannerError: {
    backgroundColor: '#FEE2E2',
  },
  bannerSuccessText: {
    color: Colors.success,
    fontWeight: '600',
    fontSize: 13,
  },
  bannerErrorText: {
    color: Colors.error,
    fontWeight: '600',
    fontSize: 13,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  modalCard: {
    width: '100%',
    maxWidth: 520,
    padding: 22,
    gap: 10,
    backgroundColor: Colors.card,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: '700',
    fontFamily: Typography.fontFamily.serif,
    color: Colors.primary,
    flex: 1,
  },
  closeText: {
    fontSize: 18,
    color: Colors.textMuted,
    padding: 4,
  },
  modalSub: {
    fontSize: 13,
    fontWeight: '600',
    color: Colors.accentDark,
  },
  modalBody: {
    fontSize: 14,
    lineHeight: 20,
    color: Colors.textSecondary,
  },
  modalMeta: {
    fontSize: 12,
    color: Colors.textMuted,
  },
});
