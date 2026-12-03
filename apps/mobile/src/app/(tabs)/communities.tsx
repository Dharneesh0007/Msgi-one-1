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
import { CommunityItem } from '@/types/business';
import { Colors, Glass, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { GlassTabs } from '@/components/ui/GlassTabs';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';
import { CommunityDiscussionsView } from '@/components/communities/CommunityDiscussionsView';

type CommunityTab = 'discussions' | 'discover' | 'joined';

export default function CommunitiesScreen() {
  const [communities, setCommunities] = useState<CommunityItem[]>([]);
  const [tab, setTab] = useState<CommunityTab>('discussions');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [selected, setSelected] = useState<CommunityItem | null>(null);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadData = useCallback(async () => {
    try {
      const res = await api.listCommunities();
      setCommunities(Array.isArray((res as any)?.data) ? (res as any).data : Array.isArray(res) ? res : []);
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to load communities.' });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const joinedCount = useMemo(
    () => communities.filter((c) => c.is_member).length,
    [communities]
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return communities.filter((c) => {
      if (tab === 'joined' && !c.is_member) return false;
      if (!q) return true;
      return (
        c.name.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        c.description.toLowerCase().includes(q) ||
        c.topics.some((t) => t.toLowerCase().includes(q))
      );
    });
  }, [communities, tab, search]);

  const handleToggleMembership = async (comm: CommunityItem) => {
    setBusyId(comm.id);
    setFeedback(null);
    try {
      if (comm.is_member) {
        await api.leaveCommunity(comm.id);
        setCommunities((prev) =>
          prev.map((c) =>
            c.id === comm.id
              ? { ...c, is_member: false, member_count: Math.max(0, c.member_count - 1) }
              : c
          )
        );
        if (selected?.id === comm.id) {
          setSelected((prev) =>
            prev ? { ...prev, is_member: false, member_count: Math.max(0, prev.member_count - 1) } : null
          );
        }
        setFeedback({ type: 'success', text: `Left ${comm.name}.` });
      } else {
        await api.joinCommunity(comm.id);
        setCommunities((prev) =>
          prev.map((c) =>
            c.id === comm.id
              ? { ...c, is_member: true, member_count: c.member_count + 1 }
              : c
          )
        );
        if (selected?.id === comm.id) {
          setSelected((prev) =>
            prev ? { ...prev, is_member: true, member_count: prev.member_count + 1 } : null
          );
        }
        setFeedback({ type: 'success', text: `Joined ${comm.name}!` });
      }
    } catch (err: any) {
      setFeedback({ type: 'error', text: err?.message || 'Unable to update community membership.' });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="communities"
      title="Communities"
      subtitle="MSGI interest guilds, regional chapters & alumni circles"
      icon="🤝"
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadData();
      }}
      rightSlot={
        <View style={styles.countPill}>
          <Text style={styles.countPillText}>{communities.length} Communities</Text>
        </View>
      }
    >
      <GlassTabs
        selected={tab}
        onSelect={setTab}
        options={[
          { id: 'discussions', label: 'Discussions' },
          { id: 'discover', label: 'All Communities', badge: communities.length },
          { id: 'joined', label: 'My Communities', badge: joinedCount },
        ]}
      />

      {tab === 'discussions' ? (
        <CommunityDiscussionsView />
      ) : (
        <>

      <MSGIGlassCard style={styles.searchCard}>
        <TextInput
          style={styles.searchInput}
          placeholder="Search communities by name, category, or topic..."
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
          title={tab === 'joined' ? 'No joined communities yet' : 'No matching communities'}
          description={
            tab === 'joined'
              ? 'Join any community from All Communities to connect with peers.'
              : 'Try a different search keyword.'
          }
        />
      ) : (
        <View style={styles.list}>
          {filtered.map((comm) => {
            const isBusy = busyId === comm.id;
            return (
              <MSGIGlassCard key={comm.id} variant="strong" style={styles.card}>
                <View style={styles.cardTop}>
                  <View style={styles.badgeRow}>
                    <StatusBadge label={comm.category} tone="navy" />
                    {comm.is_member && <StatusBadge label="Joined" tone="success" />}
                  </View>
                  <Text style={styles.memberText}>{comm.member_count} members</Text>
                </View>

                <Text style={styles.cardTitle}>{comm.name}</Text>
                <Text style={styles.cardBody}>{comm.description}</Text>

                <View style={styles.topicRow}>
                  {comm.topics.map((t) => (
                    <View key={t} style={styles.topicPill}>
                      <Text style={styles.topicText}>{t}</Text>
                    </View>
                  ))}
                </View>

                <View style={styles.actionRow}>
                  <Pressable style={styles.secondaryBtn} onPress={() => setSelected(comm)}>
                    <Text style={styles.secondaryBtnText}>View Community</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.primaryBtn, comm.is_member && styles.leaveBtn]}
                    disabled={isBusy}
                    onPress={() => handleToggleMembership(comm)}
                  >
                    {isBusy ? (
                      <ActivityIndicator size="small" color={Colors.card} />
                    ) : (
                      <Text style={styles.primaryBtnText}>
                        {comm.is_member ? 'Leave' : '+ Join'}
                      </Text>
                    )}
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
                <Text style={styles.modalSub}>
                  {selected.category} • {selected.member_count} members
                </Text>
                <Text style={styles.modalBody}>{selected.description}</Text>
                <View style={styles.topicRow}>
                  {selected.topics.map((t) => (
                    <View key={t} style={styles.topicPill}>
                      <Text style={styles.topicText}>{t}</Text>
                    </View>
                  ))}
                </View>
                <View style={styles.actionRow}>
                  <Pressable style={styles.secondaryBtn} onPress={() => setSelected(null)}>
                    <Text style={styles.secondaryBtnText}>Close</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.primaryBtn, selected.is_member && styles.leaveBtn]}
                    disabled={busyId === selected.id}
                    onPress={() => handleToggleMembership(selected)}
                  >
                    <Text style={styles.primaryBtnText}>
                      {selected.is_member ? 'Leave Community' : 'Join Community'}
                    </Text>
                  </Pressable>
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
  },
  memberText: {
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
  topicRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginTop: 2,
  },
  topicPill: {
    backgroundColor: Glass.background,
    borderWidth: 1,
    borderColor: Colors.border,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  topicText: {
    fontSize: 11,
    fontWeight: '600',
    color: Colors.primary,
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
  leaveBtn: {
    backgroundColor: Colors.error,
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
});
