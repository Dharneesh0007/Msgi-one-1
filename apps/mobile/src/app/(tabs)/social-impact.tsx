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
import { ImpactProgrammeItem } from '@/types/business';
import { Colors, Glass, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { GlassTabs } from '@/components/ui/GlassTabs';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';

type ImpactTab = 'volunteer' | 'scholarships';

function isScholarshipProgramme(p: ImpactProgrammeItem): boolean {
  return (
    p.programme_type === 'community_outreach' ||
    p.title.toLowerCase().includes('scholarship') ||
    p.title.toLowerCase().includes('fellowship') ||
    p.title.toLowerCase().includes('grant') ||
    p.description.toLowerCase().includes('[scholarship]')
  );
}

export default function SocialImpactScreen() {
  const [programmes, setProgrammes] = useState<ImpactProgrammeItem[]>([]);
  const [tab, setTab] = useState<ImpactTab>('volunteer');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selected, setSelected] = useState<ImpactProgrammeItem | null>(null);
  const [note, setNote] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadData = useCallback(async () => {
    try {
      const res = await api.listImpactProgrammes();
      setProgrammes(Array.isArray((res as any)?.data) ? (res as any).data : Array.isArray(res) ? res : []);
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to load Social Impact programmes.' });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const counts = useMemo(() => {
    let volunteer = 0;
    let scholarships = 0;
    programmes.forEach((p) => {
      if (isScholarshipProgramme(p)) scholarships += 1;
      else volunteer += 1;
    });
    return { volunteer, scholarships };
  }, [programmes]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return programmes.filter((p) => {
      const isSch = isScholarshipProgramme(p);
      if (tab === 'volunteer' && isSch) return false;
      if (tab === 'scholarships' && !isSch) return false;
      if (!q) return true;
      return (
        p.title.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q) ||
        ((p as any).coordinator_name || '').toLowerCase().includes(q)
      );
    });
  }, [programmes, tab, search]);

  const handleSubmitInterest = async () => {
    if (!selected) return;
    const trimmed = note.trim();
    if (trimmed.length < 5) {
      setFeedback({ type: 'error', text: 'Please enter at least 5 characters explaining your interest.' });
      return;
    }
    setSubmitting(true);
    setFeedback(null);
    try {
      await api.registerVolunteerInterest(selected.id, trimmed);
      setProgrammes((prev) =>
        prev.map((p) =>
          p.id === selected.id
            ? { ...p, is_registered: true, current_volunteers: p.current_volunteers + 1 }
            : p
        )
      );
      setFeedback({ type: 'success', text: `Interest registered for ${selected.title}!` });
      setNote('');
      setSelected(null);
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to register interest.' });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="impact"
      title="Social Impact"
      subtitle="Alumni volunteering drives, STEM outreach & student scholarships"
      icon="🌱"
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadData();
      }}
      rightSlot={
        <View style={styles.countPill}>
          <Text style={styles.countPillText}>{programmes.length} Programmes</Text>
        </View>
      }
    >
      <GlassTabs
        selected={tab}
        onSelect={setTab}
        options={[
          { id: 'volunteer', label: 'Volunteer', badge: counts.volunteer },
          { id: 'scholarships', label: 'Scholarships', badge: counts.scholarships },
        ]}
      />

      <MSGIGlassCard style={styles.searchCard}>
        <TextInput
          style={styles.searchInput}
          placeholder={`Search ${tab}...`}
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
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No matching programmes"
          description="Try clearing your search filter or switching tabs."
        />
      ) : (
        <View style={styles.list}>
          {filtered.map((prog) => {
            const isSch = isScholarshipProgramme(prog);
            const ratio = Math.min(100, Math.round((prog.current_volunteers / Math.max(1, prog.target_volunteers)) * 100));
            return (
              <MSGIGlassCard key={prog.id} variant="strong" style={styles.card}>
                <View style={styles.cardTop}>
                  <View style={styles.badgeRow}>
                    <StatusBadge label={isSch ? 'Scholarship / Grant' : 'Volunteer Drive'} tone={isSch ? 'gold' : 'navy'} />
                    {Boolean((prog as any).is_registered) && <StatusBadge label="Registered" tone="success" />}
                  </View>
                  <Text style={styles.ratioText}>
                    {prog.current_volunteers} / {prog.target_volunteers} {isSch ? 'applicants' : 'volunteers'}
                  </Text>
                </View>

                <Text style={styles.cardTitle}>{prog.title}</Text>
                <Text style={styles.cardBody}>{prog.description}</Text>
                <Text style={styles.metaText}>Coordinator: {((prog as any).coordinator_name || 'MSGI Coordinator')}</Text>

                <View style={styles.progressTrack}>
                  <View style={[styles.progressFill, { width: `${ratio}%` }]} />
                </View>

                <View style={styles.actionRow}>
                  <Pressable
                    style={styles.secondaryBtn}
                    onPress={() => {
                      setSelected(prog);
                      setNote('');
                    }}
                  >
                    <Text style={styles.secondaryBtnText}>View Details</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.primaryBtn, Boolean((prog as any).is_registered) && styles.primaryBtnDone]}
                    disabled={Boolean((prog as any).is_registered)}
                    onPress={() => {
                      setSelected(prog);
                      setNote('');
                    }}
                  >
                    <Text style={styles.primaryBtnText}>
                      {Boolean((prog as any).is_registered) ? 'Registered ✓' : isSch ? 'Apply / Express Interest' : 'Get Involved'}
                    </Text>
                  </Pressable>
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
                <Text style={styles.modalSub}>Coordinator: {((selected as any).coordinator_name || 'MSGI Coordinator')}</Text>
                <Text style={styles.modalBody}>{selected.description}</Text>
                <Text style={styles.modalMeta}>
                  Participation: {selected.current_volunteers} / {selected.target_volunteers}
                </Text>

                <Text style={styles.inputLabel}>
                  {isScholarshipProgramme(selected) ? 'Application / Interest Note' : 'Volunteering Availability & Note'}
                </Text>
                <TextInput
                  style={styles.textArea}
                  multiline
                  numberOfLines={3}
                  placeholder="Share how you would like to participate or your eligibility details..."
                  placeholderTextColor={Colors.textMuted}
                  value={note}
                  onChangeText={setNote}
                />

                <View style={styles.actionRow}>
                  <Pressable style={styles.secondaryBtn} onPress={() => setSelected(null)}>
                    <Text style={styles.secondaryBtnText}>Close</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.primaryBtn, (submitting || Boolean((selected as any).is_registered)) && styles.primaryBtnDone]}
                    disabled={submitting || Boolean((selected as any).is_registered)}
                    onPress={handleSubmitInterest}
                  >
                    {submitting ? (
                      <ActivityIndicator size="small" color={Colors.card} />
                    ) : (
                      <Text style={styles.primaryBtnText}>
                        {Boolean((selected as any).is_registered) ? 'Already Registered' : 'Submit Registration'}
                      </Text>
                    )}
                  </Pressable>
                </View>
              </>
            )}
          </MSGIGlassCard>
        </View>
      </Modal>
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
  },
  ratioText: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.primary,
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: '700',
    fontFamily: Typography.fontFamily.serif,
    color: Colors.primary,
  },
  cardBody: {
    fontSize: 14,
    lineHeight: 20,
    color: Colors.textSecondary,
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
    marginTop: 2,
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
  primaryBtnDone: {
    backgroundColor: Colors.success,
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
  inputLabel: {
    fontSize: 13,
    fontWeight: '700',
    color: Colors.primary,
    marginTop: 6,
  },
  textArea: {
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: 10,
    padding: 12,
    minHeight: 80,
    fontSize: 14,
    color: Colors.text,
    textAlignVertical: 'top',
  },
});
