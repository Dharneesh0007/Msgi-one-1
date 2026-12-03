/**
 * MSGI One — External Learning Providers Panel (114+ Verified Courses)
 * Supports resume-aware ranking, 6 discovery categories, provider/difficulty filters,
 * pagination, saved bookmarks, MSGI Learning Advisor, and official provider links.
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Linking,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { api } from '@/lib/api';
import { Colors, Typography, Spacing, BorderRadius } from '@/constants/theme';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';

const PROVIDERS = ['', 'Coursera', 'NPTEL', 'edX', 'Udemy'] as const;
const CATEGORIES = [
  { id: 'recommended_for_you', label: 'Recommended for You' },
  { id: 'skill_gaps', label: 'Skill Gaps' },
  { id: 'career_preparation', label: 'Career Prep' },
  { id: 'beginner_to_advanced', label: 'Foundations' },
  { id: 'project_based', label: 'Project-Based' },
  { id: 'professional_certifications', label: 'Certifications' },
] as const;

export function ExternalCoursesPanel() {
  const [query, setQuery] = useState('');
  const [providerFilter, setProviderFilter] = useState<string>('');
  const [category, setCategory] = useState<string>('recommended_for_you');
  const [savedOnly, setSavedOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [catalogSize, setCatalogSize] = useState(0);
  const [courses, setCourses] = useState<any[]>([]);
  const [providerLinks, setProviderLinks] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const [goalInput, setGoalInput] = useState('');
  const [advisorResult, setAdvisorResult] = useState<any | null>(null);
  const [advising, setAdvising] = useState(false);

  const loadExternal = useCallback(async () => {
    try {
      setLoading(true);
      const res = await api.searchExternalCourses({
        query: query.trim() || undefined,
        provider: providerFilter || undefined,
        category,
        saved_only: savedOnly,
        page,
        limit: 10,
      });
      setCourses(res?.courses || []);
      setTotalPages(res?.total_pages || 1);
      setTotalCount(res?.total || 0);
      setCatalogSize(res?.catalog_size || 0);
      setProviderLinks(res?.provider_search_links || []);
    } catch {
      setCourses([]);
    } finally {
      setLoading(false);
    }
  }, [query, providerFilter, category, savedOnly, page]);

  useEffect(() => {
    loadExternal();
  }, [loadExternal]);

  const handleBookmark = async (courseId: string) => {
    const res = await api.toggleCourseBookmark(courseId);
    setCourses((prev) =>
      prev.map((c) => (c.id === courseId ? { ...c, is_saved: res.is_saved } : c))
    );
  };

  const handleAskAdvisor = async () => {
    if (!goalInput.trim()) return;
    setAdvising(true);
    try {
      const res = await api.getLearningAdvisor(goalInput.trim());
      setAdvisorResult(res);
    } finally {
      setAdvising(false);
    }
  };

  return (
    <View style={{ gap: Spacing.sm }}>
      {/* MSGI Learning Advisor */}
      <MSGIGlassCard>
        <Text style={styles.sectionTitle}>MSGI Learning Advisor</Text>
        <Text style={styles.subtitle}>
          Personalized pathway ranked from your resume skills across {catalogSize || 100}+ verified courses.
        </Text>
        <View style={styles.row}>
          <TextInput
            style={[styles.input, { flex: 1, marginBottom: 0 }]}
            placeholder="e.g. Become an AI Engineer in 1 year"
            placeholderTextColor={Colors.textMuted}
            value={goalInput}
            onChangeText={setGoalInput}
          />
          <Pressable style={styles.goldBtn} onPress={handleAskAdvisor} disabled={advising}>
            <Text style={styles.goldBtnText}>{advising ? '...' : 'Plan Path'}</Text>
          </Pressable>
        </View>
        {advisorResult && (
          <View style={styles.advisorBox}>
            <Text style={styles.advisorText}>{advisorResult.rationale}</Text>
          </View>
        )}
      </MSGIGlassCard>

      {/* Search & Filters */}
      <MSGIGlassCard>
        <TextInput
          style={styles.input}
          placeholder="Search Udemy, Coursera, edX, NPTEL courses..."
          placeholderTextColor={Colors.textMuted}
          value={query}
          onChangeText={(t) => {
            setQuery(t);
            setPage(1);
          }}
        />
        <View style={styles.chipRow}>
          {CATEGORIES.map((cat) => (
            <Pressable
              key={cat.id}
              style={[styles.chip, category === cat.id && styles.chipActive]}
              onPress={() => {
                setCategory(cat.id);
                setPage(1);
              }}
            >
              <Text style={[styles.chipText, category === cat.id && styles.chipTextActive]}>
                {cat.label}
              </Text>
            </Pressable>
          ))}
        </View>
        <View style={styles.chipRow}>
          {PROVIDERS.map((p) => (
            <Pressable
              key={p || 'all'}
              style={[styles.chip, providerFilter === p && styles.chipActive]}
              onPress={() => {
                setProviderFilter(p);
                setPage(1);
              }}
            >
              <Text style={[styles.chipText, providerFilter === p && styles.chipTextActive]}>
                {p || 'All Providers'}
              </Text>
            </Pressable>
          ))}
          <Pressable
            style={[styles.chip, savedOnly && styles.chipActive]}
            onPress={() => {
              setSavedOnly(!savedOnly);
              setPage(1);
            }}
          >
            <Text style={[styles.chipText, savedOnly && styles.chipTextActive]}>Saved</Text>
          </Pressable>
        </View>
        <Text style={[styles.meta, { marginTop: 6 }]}>
          Showing {courses.length} of {totalCount} matching verified courses (Page {page} / {totalPages})
        </Text>
      </MSGIGlassCard>

      {/* Course Cards */}
      {loading ? (
        <ActivityIndicator color={Colors.primary} style={{ marginTop: Spacing.md }} />
      ) : courses.length === 0 ? (
        <EmptyState title="No matching external courses" description="Try another keyword or switch category." />
      ) : (
        courses.map((c) => (
          <MSGIGlassCard key={c.id}>
            <View style={styles.badgeRow}>
              <StatusBadge label={c.provider} tone="navy" />
              <StatusBadge label={c.difficulty} tone="gold" />
              <StatusBadge label={c.subject} tone="muted" />
            </View>
            <Text style={styles.courseTitle}>{c.title}</Text>
            {c.why_relevant && <Text style={styles.whyText}>Why relevant: {c.why_relevant}</Text>}
            <Text style={styles.desc}>{c.description}</Text>

            <View style={styles.actionRow}>
              <Pressable style={styles.outlineBtn} onPress={() => handleBookmark(c.id)}>
                <Text style={styles.outlineBtnText}>{c.is_saved ? '★ Saved' : '☆ Save Course'}</Text>
              </Pressable>
              <Pressable style={styles.navyBtn} onPress={() => Linking.openURL(c.url)}>
                <Text style={styles.navyBtnText}>Open on {c.provider} ↗</Text>
              </Pressable>
            </View>
          </MSGIGlassCard>
        ))
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <View style={styles.paginationRow}>
          <Pressable
            style={[styles.outlineBtn, page <= 1 && { opacity: 0.4 }]}
            disabled={page <= 1}
            onPress={() => setPage((p) => Math.max(1, p - 1))}
          >
            <Text style={styles.outlineBtnText}>← Previous</Text>
          </Pressable>
          <Text style={styles.meta}>
            Page {page} of {totalPages}
          </Text>
          <Pressable
            style={[styles.outlineBtn, page >= totalPages && { opacity: 0.4 }]}
            disabled={page >= totalPages}
            onPress={() => setPage((p) => Math.min(totalPages, p + 1))}
          >
            <Text style={styles.outlineBtnText}>Next →</Text>
          </Pressable>
        </View>
      )}

      {/* Direct Official Provider Search Links */}
      {providerLinks.length > 0 && (
        <MSGIGlassCard>
          <Text style={styles.meta}>Search directly on official platforms:</Text>
          <View style={styles.chipRow}>
            {providerLinks.map((pl) => (
              <Pressable key={pl.provider} style={styles.outlineBtn} onPress={() => Linking.openURL(pl.url)}>
                <Text style={styles.outlineBtnText}>{pl.provider} Search ↗</Text>
              </Pressable>
            ))}
          </View>
        </MSGIGlassCard>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  sectionTitle: { fontSize: Typography.fontSize.lg, fontWeight: '700', color: Colors.primary, marginBottom: 2 },
  subtitle: { fontSize: Typography.fontSize.sm, color: Colors.textSecondary, marginBottom: Spacing.xs },
  row: { flexDirection: 'row', alignItems: 'center', gap: Spacing.xs },
  input: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 8,
    marginBottom: Spacing.xs,
    fontSize: Typography.fontSize.sm,
  },
  goldBtn: { backgroundColor: Colors.accent, borderRadius: BorderRadius.md, paddingHorizontal: Spacing.md, paddingVertical: 9 },
  goldBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  advisorBox: { backgroundColor: '#EBF2FA', borderRadius: BorderRadius.sm, padding: Spacing.sm, marginTop: Spacing.xs },
  advisorText: { fontSize: Typography.fontSize.sm, color: Colors.text, marginTop: 2 },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs, marginTop: 4 },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: BorderRadius.full,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.background,
  },
  chipActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  chipText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, fontWeight: '600' },
  chipTextActive: { color: '#FFFFFF' },
  badgeRow: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs, marginBottom: 4 },
  courseTitle: { fontSize: Typography.fontSize.lg, fontWeight: '700', color: Colors.primary, marginBottom: 2 },
  whyText: { fontSize: Typography.fontSize.xs, fontWeight: '600', color: '#0F766E', marginBottom: 2 },
  meta: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary },
  desc: { fontSize: Typography.fontSize.sm, color: Colors.text, marginVertical: Spacing.xs },
  actionRow: { flexDirection: 'row', gap: Spacing.xs, marginTop: Spacing.xs },
  paginationRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingVertical: Spacing.xs },
  outlineBtn: { borderWidth: 1, borderColor: Colors.primary, borderRadius: BorderRadius.sm, paddingHorizontal: 10, paddingVertical: 6 },
  outlineBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  navyBtn: { backgroundColor: Colors.primary, borderRadius: BorderRadius.sm, paddingHorizontal: 12, paddingVertical: 6 },
  navyBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: '#FFFFFF' },
});
