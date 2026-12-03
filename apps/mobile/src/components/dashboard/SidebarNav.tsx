import React from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Platform,
} from 'react-native';
import { Typography, Spacing, BorderRadius } from '../../constants/theme';
import { getVisibleNavItems, SHARED_NAV_DESTINATIONS } from '../../constants/permissions';
import { MSGIOneWordmark } from '../auth/MSGIOneWordmark';
import { useAuth } from '../../context/AuthContext';

export interface SidebarNavItem {
  id: string;
  label: string;
  icon: string;
}

export const DASHBOARD_NAV_ITEMS: SidebarNavItem[] = SHARED_NAV_DESTINATIONS;

interface SidebarNavProps {
  activeId: string;
  onSelect: (id: string) => void;
  onClose?: () => void;
}

export function SidebarNav({ activeId, onSelect, onClose }: SidebarNavProps) {
  const { activeRole } = useAuth();
  const visibleItems = getVisibleNavItems(activeRole);

  const webSidebarStyle =
    Platform.OS === 'web'
      ? ({
          backgroundImage: 'linear-gradient(180deg, #0E295A 0%, #071734 100%)',
          boxShadow: '6px 0 28px -8px rgba(7, 23, 52, 0.45), inset -1px 0 0 rgba(255, 255, 255, 0.08)',
        } as any)
      : undefined;

  return (
    <View style={[styles.sidebar, webSidebarStyle]}>
      <View style={styles.brandHeader}>
        <MSGIOneWordmark compact showInstitutionLine={false} showTagline={false} />
        {onClose && (
          <TouchableOpacity
            onPress={onClose}
            style={styles.closeBtn}
            accessibilityRole="button"
            accessibilityLabel="Close navigation menu"
          >
            <Text style={styles.closeBtnText}>✕</Text>
          </TouchableOpacity>
        )}
      </View>

      <ScrollView
        style={styles.navScroll}
        contentContainerStyle={styles.navList}
        showsVerticalScrollIndicator={false}
      >
        {visibleItems.map((item) => {
          const isActive = item.id === activeId;
          return (
            <TouchableOpacity
              key={item.id}
              onPress={() => {
                onSelect(item.id);
                onClose?.();
              }}
              style={[styles.navItem, isActive && styles.navItemActive]}
              activeOpacity={0.8}
              accessibilityRole="button"
              accessibilityState={{ selected: isActive }}
            >
              <Text style={styles.navIcon}>{item.icon}</Text>
              <Text
                style={[styles.navLabel, isActive && styles.navLabelActive]}
                numberOfLines={1}
              >
                {item.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  sidebar: {
    width: 246,
    backgroundColor: '#0D2552',
    borderRightWidth: 1,
    borderRightColor: 'rgba(255, 255, 255, 0.08)',
    paddingTop: Spacing.md,
    paddingBottom: Spacing.md,
    height: '100%',
  },
  brandHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: Spacing.md,
    paddingBottom: Spacing.md,
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(255, 255, 255, 0.1)',
    position: 'relative',
  },
  closeBtn: {
    position: 'absolute',
    right: 12,
    top: 4,
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: 'rgba(255, 255, 255, 0.14)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  closeBtnText: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: '700',
  },
  navScroll: {
    flex: 1,
  },
  navList: {
    paddingHorizontal: Spacing.sm,
    paddingTop: Spacing.sm,
    gap: 3,
  },
  navItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: BorderRadius.md,
    minHeight: 42,
    gap: 10,
  },
  navItemActive: {
    backgroundColor: 'rgba(255, 255, 255, 0.16)',
    borderWidth: 1,
    borderColor: 'rgba(242, 202, 88, 0.48)',
    ...(Platform.OS === 'web'
      ? ({
          backgroundImage:
            'linear-gradient(135deg, rgba(255,255,255,0.2) 0%, rgba(212,175,55,0.14) 100%)',
          boxShadow:
            '0 8px 18px -6px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.25)',
        } as any)
      : {}),
  },
  navIcon: {
    fontSize: 16,
    width: 22,
    textAlign: 'center',
  },
  navLabel: {
    ...Typography.presets.body,
    fontSize: 13.5,
    color: '#CBD5E1',
    flex: 1,
  },
  navLabelActive: {
    ...Typography.presets.label,
    color: '#FFFFFF',
  },
});
