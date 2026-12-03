import React from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
} from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { NotificationBellButton } from '../ui/NotificationBellButton';

interface DashboardHeaderProps {
  searchQuery: string;
  onChangeSearch: (value: string) => void;
  onSubmitSearch: () => void;
  userName: string;
  userSubtitle: string;
  avatarInitial: string;
  unreadCount: number;
  showMenuButton: boolean;
  onOpenMenu: () => void;
  onPressNotifications: () => void;
  onPressProfile: () => void;
}

export function DashboardHeader({
  searchQuery,
  onChangeSearch,
  onSubmitSearch,
  userName,
  userSubtitle,
  avatarInitial,
  unreadCount,
  showMenuButton,
  onOpenMenu,
  onPressNotifications,
  onPressProfile,
}: DashboardHeaderProps) {
  return (
    <View style={styles.headerBar}>
      <View style={styles.leftCluster}>
        {showMenuButton && (
          <TouchableOpacity
            onPress={onOpenMenu}
            style={styles.menuButton}
            accessibilityRole="button"
            accessibilityLabel="Open navigation menu"
          >
            <Text style={styles.menuButtonText}>☰</Text>
          </TouchableOpacity>
        )}

        <View style={styles.searchWrap}>
          <Text style={styles.searchIcon}>🔍</Text>
          <TextInput
            style={styles.searchInput}
            placeholder="Search alumni, jobs, events, groups..."
            placeholderTextColor={Colors.textMuted}
            value={searchQuery}
            onChangeText={onChangeSearch}
            onSubmitEditing={onSubmitSearch}
            returnKeyType="search"
          />
        </View>
      </View>

      <View style={styles.rightCluster}>
        <NotificationBellButton />

        <TouchableOpacity
          onPress={onPressProfile}
          style={styles.profilePill}
          accessibilityRole="button"
          accessibilityLabel="Open profile"
        >
          <View style={styles.avatarCircle}>
            <Text style={styles.avatarText}>{avatarInitial}</Text>
          </View>
          <View style={styles.profileMeta}>
            <Text style={styles.profileName} numberOfLines={1}>
              {userName}
            </Text>
            <Text style={styles.profileRole} numberOfLines={1}>
              {userSubtitle}
            </Text>
          </View>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  headerBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
    paddingHorizontal: Spacing.md,
    paddingVertical: 10,
    gap: Spacing.sm,
    flexWrap: 'wrap',
  },
  leftCluster: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
    minWidth: 200,
    gap: Spacing.sm,
  },
  menuButton: {
    width: 40,
    height: 40,
    borderRadius: BorderRadius.md,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    justifyContent: 'center',
    alignItems: 'center',
  },
  menuButtonText: {
    fontSize: 18,
    color: Colors.primary,
    fontWeight: '700',
  },
  searchWrap: {
    flex: 1,
    maxWidth: 460,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 14,
    minHeight: 40,
    gap: 8,
  },
  searchIcon: {
    fontSize: 14,
    color: Colors.textMuted,
  },
  searchInput: {
    ...Typography.presets.body,
    flex: 1,
    fontSize: 13.5,
    color: Colors.text,
    paddingVertical: 6,
  },
  rightCluster: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  iconBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    justifyContent: 'center',
    alignItems: 'center',
    position: 'relative',
  },
  iconBtnText: {
    fontSize: 16,
  },
  badge: {
    position: 'absolute',
    top: -3,
    right: -3,
    backgroundColor: Colors.error,
    borderRadius: 10,
    minWidth: 18,
    height: 18,
    paddingHorizontal: 4,
    justifyContent: 'center',
    alignItems: 'center',
  },
  badgeText: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: '700',
  },
  profilePill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingVertical: 4,
    paddingHorizontal: 8,
    borderRadius: BorderRadius.full,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    maxWidth: 210,
  },
  avatarCircle: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: {
    color: '#FFE9A0',
    fontSize: 14,
    fontWeight: '700',
  },
  profileMeta: {
    flexShrink: 1,
  },
  profileName: {
    ...Typography.presets.label,
    fontSize: 12.5,
    color: Colors.text,
  },
  profileRole: {
    ...Typography.presets.body,
    fontSize: 11,
    color: Colors.textSecondary,
  },
});
