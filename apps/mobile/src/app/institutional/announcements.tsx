import React, { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { api } from '@/lib/api';
import { Colors, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { StatusBadge } from '@/components/ui/DesignSystem';

const STATIC_NOTICES = [
  {
    id: 'notice-1',
    title: 'MSEC Global Alumni Summit 2026 — Call for Speakers',
    message: 'Alumni leaders interested in hosting technical keynotes or career panels may submit abstracts via Events.',
    category: 'Institutional Circular',
  },
  {
    id: 'notice-2',
    title: 'Semester CareerBridge Placement & Internship Window Open',
    message: 'Final-year and pre-final-year students can now explore 10+ verified synthetic demo internships and alumni referrals.',
    category: 'Placement Cell',
  },
];

export default function AnnouncementsScreen() {
  const [notifications, setNotifications] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getNotifications()
      .then((res) => setNotifications(Array.isArray((res as any)?.data) ? (res as any).data : Array.isArray(res) ? res : []))
      .catch(() => setNotifications([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Announcements"
      subtitle="Official MSEC circulars, notifications & institutional updates"
      icon="📢"
    >
      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginTop: 32 }} />
      ) : (
        <View style={styles.list}>
          {notifications.map((n) => (
            <MSGIGlassCard key={n.id} variant="strong" style={styles.card}>
              <View style={styles.row}>
                <StatusBadge label={n.event_type || 'Notification'} tone="navy" />
                {!n.is_read && <StatusBadge label="Unread" tone="gold" />}
              </View>
              <Text style={styles.title}>{n.title}</Text>
              <Text style={styles.body}>{n.message}</Text>
            </MSGIGlassCard>
          ))}
          {STATIC_NOTICES.map((item) => (
            <MSGIGlassCard key={item.id} variant="strong" style={styles.card}>
              <View style={styles.row}>
                <StatusBadge label={item.category} tone="gold" />
              </View>
              <Text style={styles.title}>{item.title}</Text>
              <Text style={styles.body}>{item.message}</Text>
            </MSGIGlassCard>
          ))}
        </View>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  list: { gap: 12 },
  card: { padding: 18, gap: 8 },
  row: { flexDirection: 'row', gap: 8 },
  title: {
    fontSize: 16,
    fontWeight: '700',
    fontFamily: Typography.fontFamily.serif,
    color: Colors.primary,
  },
  body: { fontSize: 14, lineHeight: 20, color: Colors.textSecondary },
});
