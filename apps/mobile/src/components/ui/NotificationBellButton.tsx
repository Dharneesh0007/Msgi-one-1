/**
 * MSGI One — Separate Notification Bell Icon & Slide-Over / Modal Center
 * Displays unread notification badge and surfaces Notifications + Recently Joined Member Alerts
 * with Connect / Dismiss / Mark Read actions.
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { StatusBadge } from './DesignSystem';

export function NotificationBellButton() {
  const router = useRouter();
  const { isAuthenticated } = useAuth();
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [discoveryMembers, setDiscoveryMembers] = useState<any[]>([]);

  const loadAlerts = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      setLoading(true);
      const [notifRes, countRes, discRes] = await Promise.allSettled([
        api.getNotifications(),
        api.getUnreadNotificationCount(),
        api.getDiscoveryMembers(6),
      ]);

      const notifList =
        notifRes.status === 'fulfilled'
          ? Array.isArray((notifRes.value as any)?.data)
            ? (notifRes.value as any).data
            : Array.isArray(notifRes.value)
            ? notifRes.value
            : []
          : [];
      setNotifications(notifList);

      const unread =
        countRes.status === 'fulfilled'
          ? (countRes.value as any)?.unread_count ??
            (countRes.value as any)?.data?.unread_count ??
            notifList.filter((n: any) => !n.is_read).length
          : notifList.filter((n: any) => !n.is_read).length;

      const members =
        discRes.status === 'fulfilled'
          ? discRes.value?.recently_joined || discRes.value?.people_you_may_know || []
          : [];
      setDiscoveryMembers(Array.isArray(members) ? members : []);
      setUnreadCount(unread);
    } catch {
      // ignore offline
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  const handleOpen = () => {
    setOpen(true);
    loadAlerts();
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllNotificationsAsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {
      // ignore
    }
  };

  const handleNotificationPress = async (notif: any) => {
    try {
      if (!notif.is_read) {
        await api.markNotificationAsRead(notif.id);
        setNotifications((prev) => prev.map((n) => (n.id === notif.id ? { ...n, is_read: true } : n)));
        setUnreadCount((c) => Math.max(0, c - 1));
      }
    } catch {
      // ignore
    }
    setOpen(false);
    const route = notif.payload?.route;
    if (route) {
      router.push(route as any);
    }
  };

  const handleConnect = async (targetUserId: string) => {
    try {
      await api.connectMember(targetUserId);
      setDiscoveryMembers((prev) =>
        prev.map((m) => (m.user_id === targetUserId ? { ...m, is_connected: true } : m))
      );
    } catch {
      // ignore
    }
  };

  const handleDismiss = async (targetUserId: string) => {
    try {
      await api.dismissRecommendation(targetUserId);
      setDiscoveryMembers((prev) => prev.filter((m) => m.user_id !== targetUserId));
    } catch {
      // ignore
    }
  };

  const totalBadge = unreadCount > 0 ? unreadCount : discoveryMembers.length > 0 ? discoveryMembers.length : 0;

  return (
    <>
      <TouchableOpacity
        onPress={handleOpen}
        style={styles.bellBtn}
        accessibilityRole="button"
        accessibilityLabel="Notifications"
      >
        <Text style={styles.bellIcon}>🔔</Text>
        {totalBadge > 0 && (
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{totalBadge > 9 ? '9+' : totalBadge}</Text>
          </View>
        )}
      </TouchableOpacity>

      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <View style={styles.backdrop}>
          <View style={styles.panel}>
            <View style={styles.panelHeader}>
              <Text style={styles.panelTitle}>🔔 Notifications & New Members</Text>
              <View style={styles.headerActions}>
                {notifications.some((n) => !n.is_read) && (
                  <TouchableOpacity onPress={handleMarkAllRead}>
                    <Text style={styles.markReadText}>Mark all read</Text>
                  </TouchableOpacity>
                )}
                <TouchableOpacity onPress={() => setOpen(false)} style={styles.closeBtn}>
                  <Text style={styles.closeText}>✕</Text>
                </TouchableOpacity>
              </View>
            </View>

            <ScrollView style={styles.scrollBody} showsVerticalScrollIndicator={false}>
              {loading && notifications.length === 0 && discoveryMembers.length === 0 ? (
                <ActivityIndicator color={Colors.primary} style={{ marginVertical: Spacing.lg }} />
              ) : (
                <>
                  {/* Alerts / Notifications */}
                  <Text style={styles.sectionHeading}>Alerts</Text>
                  {notifications.length === 0 ? (
                    <Text style={styles.emptyText}>No new alerts right now.</Text>
                  ) : (
                    notifications.slice(0, 8).map((n) => (
                      <TouchableOpacity
                        key={n.id}
                        style={[styles.notifCard, !n.is_read && styles.notifUnread]}
                        onPress={() => handleNotificationPress(n)}
                      >
                        <Text style={styles.notifTitle}>{n.title}</Text>
                        <Text style={styles.notifMsg}>{n.message}</Text>
                      </TouchableOpacity>
                    ))
                  )}

                  {/* Recently Joined & People You May Know */}
                  {discoveryMembers.length > 0 && (
                    <>
                      <Text style={[styles.sectionHeading, { marginTop: Spacing.md }]}>
                        Recently Joined & People You May Know
                      </Text>
                      {discoveryMembers.slice(0, 5).map((m) => (
                        <View key={m.user_id} style={styles.memberRow}>
                          <View style={{ flex: 1, paddingRight: Spacing.sm }}>
                            <View style={styles.nameRow}>
                              <Text style={styles.memberName}>{m.full_name}</Text>
                              <StatusBadge
                                label={m.is_synthetic ? 'Demo' : 'Verified Member'}
                                tone={m.is_synthetic ? 'gold' : 'success'}
                              />
                            </View>
                            <Text style={styles.memberMeta}>
                              {m.department || m.industry || m.primary_role}
                              {m.graduation_year ? ` • Class of ${m.graduation_year}` : ''}
                            </Text>
                          </View>
                          <View style={styles.memberActions}>
                            <TouchableOpacity
                              style={styles.connectBtn}
                              onPress={() => handleConnect(m.user_id)}
                              disabled={Boolean(m.is_connected)}
                            >
                              <Text style={styles.connectText}>
                                {m.is_connected ? 'Connected' : 'Connect'}
                              </Text>
                            </TouchableOpacity>
                            <TouchableOpacity
                              style={styles.dismissBtn}
                              onPress={() => handleDismiss(m.user_id)}
                            >
                              <Text style={styles.dismissText}>Dismiss</Text>
                            </TouchableOpacity>
                          </View>
                        </View>
                      ))}
                    </>
                  )}
                </>
              )}
            </ScrollView>
          </View>
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  bellBtn: {
    width: 38,
    height: 38,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F1F5F9',
    alignItems: 'center',
    justifyContent: 'center',
    position: 'relative',
  },
  bellIcon: {
    fontSize: 18,
  },
  badge: {
    position: 'absolute',
    top: -2,
    right: -2,
    minWidth: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: '#DC2626',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 4,
    borderWidth: 1.5,
    borderColor: '#FFFFFF',
  },
  badgeText: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: '700',
  },
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: Spacing.md,
  },
  panel: {
    width: '100%',
    maxWidth: 540,
    maxHeight: '82%',
    backgroundColor: '#FFFFFF',
    borderRadius: BorderRadius.lg,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: Spacing.md,
  },
  panelHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
    paddingBottom: Spacing.sm,
    marginBottom: Spacing.sm,
  },
  panelTitle: {
    fontSize: Typography.fontSize.lg,
    fontWeight: '700',
    color: Colors.primary,
  },
  headerActions: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  markReadText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '700',
    color: Colors.primary,
  },
  closeBtn: {
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  closeText: {
    fontSize: 18,
    color: Colors.textSecondary,
    fontWeight: '700',
  },
  scrollBody: {
    maxHeight: 460,
  },
  sectionHeading: {
    fontSize: Typography.fontSize.sm,
    fontWeight: '700',
    color: Colors.primary,
    marginBottom: Spacing.xs,
  },
  emptyText: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textMuted,
    marginBottom: Spacing.sm,
  },
  notifCard: {
    backgroundColor: Colors.background,
    borderRadius: BorderRadius.md,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: Spacing.sm,
    marginBottom: Spacing.xs,
  },
  notifUnread: {
    backgroundColor: '#EFF6FF',
    borderColor: Colors.primary,
  },
  notifTitle: {
    fontSize: Typography.fontSize.sm,
    fontWeight: '700',
    color: Colors.primary,
  },
  notifMsg: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  memberRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: Spacing.sm,
    borderTopWidth: 1,
    borderTopColor: Colors.border,
  },
  nameRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.xs,
    flexWrap: 'wrap',
  },
  memberName: {
    fontSize: Typography.fontSize.sm,
    fontWeight: '700',
    color: Colors.text,
  },
  memberMeta: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  memberActions: {
    flexDirection: 'row',
    gap: Spacing.xs,
  },
  connectBtn: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  connectText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '700',
    color: '#FFFFFF',
  },
  dismissBtn: {
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  dismissText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
    color: Colors.textSecondary,
  },
});
