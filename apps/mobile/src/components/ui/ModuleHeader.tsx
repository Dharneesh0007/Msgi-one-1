import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet, Platform } from 'react-native';
import { useRouter } from 'expo-router';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { NotificationBellButton } from './NotificationBellButton';

interface ModuleHeaderProps {
  title: string;
  subtitle?: string;
  icon?: string;
  rightSlot?: React.ReactNode;
  showMenuButton?: boolean;
  onOpenMenu?: () => void;
  onBack?: () => void;
}

export function ModuleHeader({
  title,
  subtitle,
  icon,
  rightSlot,
  showMenuButton = false,
  onOpenMenu,
  onBack,
}: ModuleHeaderProps) {
  const router = useRouter();

  const handleBack = () => {
    if (onBack) {
      onBack();
      return;
    }
    if (router.canGoBack()) {
      router.back();
    } else {
      router.replace('/(tabs)');
    }
  };

  return (
    <View style={styles.header}>
      <View style={styles.leftRow}>
        <TouchableOpacity
          onPress={handleBack}
          style={styles.backButton}
          activeOpacity={0.75}
          accessibilityRole="button"
          accessibilityLabel={`Go back from ${title}`}
        >
          <Text style={styles.backArrow}>←</Text>
        </TouchableOpacity>

        <View style={styles.titleWrap}>
          <View style={styles.titleRow}>
            {icon ? <Text style={styles.icon}>{icon}</Text> : null}
            <Text style={styles.title} numberOfLines={1}>
              {title}
            </Text>
          </View>
          {subtitle ? (
            <Text style={styles.subtitle} numberOfLines={1}>
              {subtitle}
            </Text>
          ) : null}
        </View>
      </View>

      <View style={styles.rightRow}>
        {rightSlot}
        <NotificationBellButton />
        {showMenuButton && onOpenMenu ? (
          <TouchableOpacity
            onPress={onOpenMenu}
            style={styles.menuButton}
            accessibilityRole="button"
            accessibilityLabel="Open navigation menu"
          >
            <Text style={styles.menuText}>☰</Text>
          </TouchableOpacity>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: Platform.OS === 'web' ? 'rgba(255, 255, 255, 0.88)' : '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(203, 213, 225, 0.75)',
    paddingHorizontal: Spacing.md,
    paddingVertical: 11,
    gap: Spacing.sm,
    ...(Platform.OS === 'web'
      ? ({
          backdropFilter: 'blur(18px) saturate(160%)',
          WebkitBackdropFilter: 'blur(18px) saturate(160%)',
          boxShadow: '0 6px 22px -6px rgba(15, 39, 75, 0.08), inset 0 -1px 0 rgba(255, 255, 255, 0.9)',
        } as any)
      : {}),
  },
  leftRow: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
    gap: Spacing.sm,
    minWidth: 0,
  },
  backButton: {
    minWidth: 44,
    minHeight: 44,
    borderRadius: BorderRadius.md,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    justifyContent: 'center',
    alignItems: 'center',
  },
  backArrow: {
    fontSize: 20,
    fontWeight: '700',
    color: Colors.primary,
    lineHeight: 24,
  },
  titleWrap: {
    flex: 1,
    minWidth: 0,
  },
  titleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  icon: {
    fontSize: 18,
  },
  title: {
    ...Typography.presets.displayHeading,
    fontSize: 20,
    lineHeight: 26,
    color: Colors.primaryDark,
    paddingRight: 4,
    flexShrink: 1,
  },
  subtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: 12,
    lineHeight: 16,
    color: Colors.textSecondary,
  },
  rightRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.xs,
    flexShrink: 0,
  },
  menuButton: {
    minWidth: 44,
    minHeight: 44,
    borderRadius: BorderRadius.md,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    justifyContent: 'center',
    alignItems: 'center',
  },
  menuText: {
    fontSize: 18,
    fontWeight: '700',
    color: Colors.primary,
  },
});
