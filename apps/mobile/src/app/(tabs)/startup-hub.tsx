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
import { StartupItem } from '@/types/business';
import { Colors, Glass, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { GlassTabs } from '@/components/ui/GlassTabs';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';

type StartupTab = 'startups' | 'cofounders' | 'investors';

function classifyStartup(item: StartupItem): StartupTab {
  if (item.stage === 'idea' || item.name.toLowerCase().includes('co-founder') || item.website_url?.includes('/cofounders/')) {
    return 'cofounders';
  }
  if (item.stage === 'mature' || item.industry.toLowerCase().includes('investor') || item.website_url?.includes('/investors/')) {
    return 'investors';
  }
  return 'startups';
}

export default function StartupHubScreen() {
  const [items, setItems] = useState<StartupItem[]>([]);
  const [tab, setTab] = useState<StartupTab>('startups');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selected, setSelected] = useState<StartupItem | null>(null);
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [requestedIds, setRequestedIds] = useState<Record<string, boolean>>({});
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadData = useCallback(async () => {
    try {
      const res = await api.listStartups({ limit: 50 });
      setItems(Array.isArray((res as any)?.data) ? (res as any).data : Array.isArray(res) ? res : []);
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to load Startup Hub records.' });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const counts = useMemo(() => {
    const c = { startups: 0, cofounders: 0, investors: 0 };
    items.forEach((it) => {
      c[classifyStartup(it)] += 1;
    });
    return c;
  }, [items]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((it) => {
      if (classifyStartup(it) !== tab) return false;
      if (!q) return true;
      return (
        it.name.toLowerCase().includes(q) ||
        it.industry.toLowerCase().includes(q) ||
        it.tagline.toLowerCase().includes(q) ||
        it.founder_name.toLowerCase().includes(q)
      );
    });
  }, [items, tab, search]);

  const handleConnect = async () => {
    if (!selected) return;
    const trimmed = message.trim();
    if (trimmed.length < 5) {
      setFeedback({ type: 'error', text: 'Please enter at least 5 characters for your introduction message.' });
      return;
    }
    setSubmitting(true);
    setFeedback(null);
    try {
      const kind = classifyStartup(selected);
      const intent = kind === 'investors' ? 'mentorship' : 'collaboration';
      await api.requestStartupIntro(selected.id, intent, trimmed);
      setRequestedIds((prev) => ({ ...prev, [selected.id]: true }));
      setFeedback({ type: 'success', text: `Connection request sent to ${selected.name}.` });
      setMessage('');
      setSelected(null);
    } catch (err: any) {
      const errMsg = err?.message || 'Unable to submit connection request.';
      if (errMsg.toLowerCase().includes('already')) {
        setRequestedIds((prev) => ({ ...prev, [selected.id]: true }));
      }
      setFeedback({ type: 'error', text: errMsg });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="startups"
      title="Startup Hub"
      subtitle="Ventures, co-founder opportunities & synthetic alumni investors"
      icon="🚀"
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadData();
      }}
      rightSlot={
        <View style={styles.countPill}>
          <Text style={styles.countPillText}>{items.length} Listings</Text>
        </View>
      }
    >
      <GlassTabs
        selected={tab}
        onSelect={setTab}
        options={[
          { id: 'startups', label: 'Startups', badge: counts.startups },
          { id: 'cofounders', label: 'Co-founders', badge: counts.cofounders },
          { id: 'investors', label: 'Investors', badge: counts.investors },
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
          title="No matching listings"
          description="Try clearing your search filter or switching tabs."
        />
      ) : (
        <View style={styles.list}>
          {filtered.map((item) => {
            const kind = classifyStartup(item);
            const isSent = requestedIds[item.id];
            const actionLabel =
              isSent
                ? 'Request Sent'
                : kind === 'cofounders'
                ? 'Find Co-founder'
                : kind === 'investors'
                ? 'Pitch Investor'
                : 'Connect with Startup';

            return (
              <MSGIGlassCard key={item.id} variant="strong" style={styles.card}>
                <View style={styles.cardTop}>
                  <View style={styles.badgeRow}>
                    <StatusBadge
                      label={kind === 'cofounders' ? 'Co-founder' : kind === 'investors' ? 'Investor' : item.stage.toUpperCase()}
                      tone={kind === 'investors' ? 'gold' : 'navy'}
                    />
                    {item.is_verified && <StatusBadge label="Verified" tone="success" />}
                  </View>
                  <Text style={styles.industryText}>{item.industry}</Text>
                </View>

                <Text style={styles.cardTitle}>{item.name}</Text>
                <Text style={styles.cardTagline}>{item.tagline}</Text>
                <Text style={styles.metaText}>Lead: {item.founder_name} • Provenance: synthetic_demo</Text>

                <View style={styles.actionRow}>
                  <Pressable
                    style={styles.secondaryBtn}
                    onPress={() => {
                      setSelected(item);
                      setMessage('');
                    }}
                  >
                    <Text style={styles.secondaryBtnText}>View Details</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.primaryBtn, isSent && styles.primaryBtnDone]}
                    disabled={isSent}
                    onPress={() => {
                      setSelected(item);
                      setMessage('');
                    }}
                  >
                    <Text style={styles.primaryBtnText}>{actionLabel}</Text>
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
                  <Text style={styles.modalTitle}>{selected.name}</Text>
                  <Pressable onPress={() => setSelected(null)}>
                    <Text style={styles.closeText}>✕</Text>
                  </Pressable>
                </View>
                <Text style={styles.modalSub}>{selected.industry} • Lead: {selected.founder_name}</Text>
                <Text style={styles.modalBody}>{selected.tagline}</Text>
                <Text style={styles.modalMeta}>
                  Website: {selected.website_url || 'https://example.msgi.edu'} • Provenance: synthetic_demo
                </Text>

                <Text style={styles.inputLabel}>Send Introduction / Pitch Note</Text>
                <TextInput
                  style={styles.textArea}
                  multiline
                  numberOfLines={3}
                  placeholder="Share your background, interest, or pitch summary..."
                  placeholderTextColor={Colors.textMuted}
                  value={message}
                  onChangeText={setMessage}
                />

                <View style={styles.actionRow}>
                  <Pressable style={styles.secondaryBtn} onPress={() => setSelected(null)}>
                    <Text style={styles.secondaryBtnText}>Close</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.primaryBtn, (submitting || requestedIds[selected.id]) && styles.primaryBtnDone]}
                    disabled={submitting || requestedIds[selected.id]}
                    onPress={handleConnect}
                  >
                    {submitting ? (
                      <ActivityIndicator size="small" color={Colors.card} />
                    ) : (
                      <Text style={styles.primaryBtnText}>
                        {requestedIds[selected.id] ? 'Already Requested' : 'Submit Request'}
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
  industryText: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.textMuted,
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: '700',
    fontFamily: Typography.fontFamily.serif,
    color: Colors.primary,
  },
  cardTagline: {
    fontSize: 14,
    lineHeight: 20,
    color: Colors.textSecondary,
  },
  metaText: {
    fontSize: 12,
    color: Colors.textMuted,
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
