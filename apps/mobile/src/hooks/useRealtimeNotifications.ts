/**
 * MSGI One — Realtime Notifications Hook
 * Uses authenticated Supabase Realtime (postgres_changes) when configured,
 * with explicit controlled polling fallback in local dev mode (never pretends
 * polling is a WebSocket).
 */

import { useEffect, useState } from 'react';
import { supabase, isSupabaseConfigured } from '../lib/supabase';
import { api } from '../lib/api';

export type NotificationTransportMode = 'supabase_realtime' | 'polling_fallback';

export function useRealtimeNotifications(userId?: string | null) {
  const [unreadCount, setUnreadCount] = useState<number>(0);
  const transportMode: NotificationTransportMode = isSupabaseConfigured
    ? 'supabase_realtime'
    : 'polling_fallback';

  useEffect(() => {
    if (!userId) {
      return;
    }

    let isActive = true;

    const refreshUnread = async () => {
      try {
        const res = await api.getUnreadNotificationCount();
        if (isActive && typeof res?.unread_count === 'number') {
          setUnreadCount(res.unread_count);
        }
      } catch {
        // Ignore transient network errors during background refresh
      }
    };

    refreshUnread();

    if (isSupabaseConfigured) {
      const channel = supabase
        .channel(`notifications:${userId}`)
        .on(
          'postgres_changes',
          {
            event: 'INSERT',
            schema: 'public',
            table: 'notifications',
            filter: `user_id=eq.${userId}`,
          },
          () => {
            refreshUnread();
          }
        )
        .subscribe();

      return () => {
        isActive = false;
        supabase.removeChannel(channel);
      };
    }

    const timer = setInterval(refreshUnread, 30000);
    return () => {
      isActive = false;
      clearInterval(timer);
    };
  }, [userId]);

  return { unreadCount, transportMode };
}
