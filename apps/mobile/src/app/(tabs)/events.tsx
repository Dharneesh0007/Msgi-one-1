import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { View, Text, TouchableOpacity, ActivityIndicator, StyleSheet } from 'react-native';
import { api } from '../../lib/api';
import { EventItem } from '../../types/business';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { MSGIGlassCard } from '../../components/ui/MSGIGlassCard';
import { GlassTabs } from '../../components/ui/GlassTabs';
import { StatusBadge, EmptyState } from '../../components/ui/DesignSystem';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

function formatEventError(err: any, fallback: string): string {
  const msg = (err?.message || '').trim();
  const lower = msg.toLowerCase();
  if (lower === 'failed to fetch' || lower.includes('network request failed') || lower.includes('network communication error')) {
    return 'Unable to reach the Events API server. Please ensure the backend is running on http://localhost:8000.';
  }
  return msg || fallback;
}

export default function EventsScreen() {
  const [tab, setTab] = useState<'upcoming' | 'my' | 'past'>('upcoming');
  const [events, setEvents] = useState<EventItem[]>([]);
  const [myRegs, setMyRegs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ text: string; isError?: boolean } | null>(null);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [evRes, regRes] = await Promise.allSettled([
        api.listEvents({ include_past: true }),
        api.getMyEventRegistrations(),
      ]);
      if (evRes.status === 'fulfilled' && Array.isArray(evRes.value)) {
        setEvents(evRes.value);
      } else if (evRes.status === 'rejected') {
        setFeedback({ text: formatEventError(evRes.reason, 'Failed to load events.'), isError: true });
      }
      setMyRegs(regRes.status === 'fulfilled' && Array.isArray(regRes.value) ? regRes.value : []);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const registeredIds = useMemo(() => new Set(myRegs.map((r) => r.event_id)), [myRegs]);
  const now = Date.now();

  const visibleEvents = useMemo(() => {
    if (tab === 'my') return events.filter((e) => registeredIds.has(e.id) || e.is_registered);
    if (tab === 'past') return events.filter((e) => new Date(e.end_time || e.start_time).getTime() < now);
    return events.filter((e) => new Date(e.end_time || e.start_time).getTime() >= now);
  }, [events, tab, registeredIds, now]);

  const handleRegister = async (eventId: string) => {
    setBusyId(eventId);
    setFeedback(null);
    try {
      await api.registerForEvent(eventId);
      setFeedback({ text: 'Registration confirmed and saved to PostgreSQL!', isError: false });
      await loadData();
    } catch (err: any) {
      setFeedback({ text: formatEventError(err, 'Registration failed.'), isError: true });
    } finally {
      setBusyId(null);
    }
  };

  const handleCancel = async (eventId: string) => {
    setBusyId(eventId);
    setFeedback(null);
    try {
      await api.cancelEventRegistration(eventId);
      setFeedback({ text: 'Registration cancelled.', isError: false });
      await loadData();
    } catch (err: any) {
      setFeedback({ text: formatEventError(err, 'Cancellation failed.'), isError: true });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="events"
      title="Events & Reunions"
      subtitle="Workshops, global chapter meetups & institutional reunions"
      icon="📅"
      rightSlot={<StatusBadge label={`${events.length} Events`} tone="gold" />}
      refreshing={refreshing}
      onRefresh={() => {
        setRefreshing(true);
        loadData();
      }}
    >
      <View style={styles.tabsWrap}>
        <GlassTabs
          options={[
            { id: 'upcoming', label: 'Upcoming Events' },
            { id: 'my', label: `My Events (${myRegs.length})` },
            { id: 'past', label: 'Past Events' },
          ]}
          selected={tab}
          onSelect={setTab}
        />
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
      ) : visibleEvents.length === 0 ? (
        <EmptyState
          title="No events found"
          description="No institutional events match this filter yet."
        />
      ) : (
        visibleEvents.map((ev) => {
          const isRegistered = registeredIds.has(ev.id) || Boolean(ev.is_registered);
          const isPast = new Date(ev.end_time || ev.start_time).getTime() < now;
          return (
            <MSGIGlassCard key={ev.id}>
              <View style={styles.headerRow}>
                <Text style={styles.title}>{ev.title}</Text>
                <StatusBadge label={ev.event_type || 'Event'} tone="navy" />
              </View>
              <Text style={styles.desc}>{ev.description}</Text>
              <Text style={styles.meta}>
                🗓️ {new Date(ev.start_time).toLocaleString()} • 📍 {ev.location} • 👤 {ev.organizer_name}
              </Text>
              <View style={styles.footerRow}>
                <Text style={styles.meta}>
                  👥 {ev.current_registrations || 0} registered
                  {ev.max_capacity ? ` / ${ev.max_capacity} capacity` : ''}
                </Text>
                {!isPast && (
                  isRegistered ? (
                    <TouchableOpacity
                      style={[styles.btn, { backgroundColor: Colors.textSecondary }]}
                      onPress={() => handleCancel(ev.id)}
                      disabled={busyId === ev.id}
                    >
                      <Text style={styles.btnText}>
                        {busyId === ev.id ? 'Updating...' : 'Cancel RSVP'}
                      </Text>
                    </TouchableOpacity>
                  ) : (
                    <TouchableOpacity
                      style={styles.btn}
                      onPress={() => handleRegister(ev.id)}
                      disabled={busyId === ev.id}
                    >
                      <Text style={styles.btnText}>
                        {busyId === ev.id ? 'Registering...' : 'Register'}
                      </Text>
                    </TouchableOpacity>
                  )
                )}
              </View>
            </MSGIGlassCard>
          );
        })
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
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: Spacing.sm },
  title: { ...Typography.presets.displayHeading, fontSize: Typography.fontSize.lg, color: Colors.primary, flex: 1 },
  desc: { ...Typography.presets.body, fontSize: Typography.fontSize.sm, color: Colors.textSecondary, marginTop: 6 },
  meta: { ...Typography.presets.body, fontSize: Typography.fontSize.xs, color: Colors.primary, marginTop: 6 },
  footerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginTop: Spacing.md },
  btn: { backgroundColor: Colors.primary, borderRadius: BorderRadius.full, paddingHorizontal: 16, paddingVertical: 9 },
  btnText: { color: '#FFFFFF', fontSize: 12.5, fontWeight: '700' },
});
