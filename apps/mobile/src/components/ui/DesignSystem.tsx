import React from 'react';
import { View, Text, StyleSheet, ViewStyle } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius, Elevation } from '../../constants/theme';
import { MSGIGlassCard } from './MSGIGlassCard';

export function PageHeader({
  title,
  subtitle,
  rightSlot,
}: {
  title: string;
  subtitle?: string;
  rightSlot?: React.ReactNode;
}) {
  return (
    <View style={styles.headerRow}>
      <View style={styles.headerTextWrap}>
        <Text style={styles.headerTitle}>{title}</Text>
        {subtitle ? <Text style={styles.headerSubtitle}>{subtitle}</Text> : null}
      </View>
      {rightSlot ? <View style={styles.rightSlot}>{rightSlot}</View> : null}
    </View>
  );
}

export function SectionCard({
  children,
  style,
}: {
  children: React.ReactNode;
  style?: ViewStyle;
}) {
  return <MSGIGlassCard style={style}>{children}</MSGIGlassCard>;
}

export function StatusBadge({
  label,
  tone = 'navy',
}: {
  label: string;
  tone?: 'navy' | 'gold' | 'success' | 'warning' | 'muted';
}) {
  const bgMap: Record<string, string> = {
    navy: '#E2E8F0',
    gold: '#FEF3C7',
    success: '#DCFCE7',
    warning: '#FEF3C7',
    muted: '#F1F5F9',
  };
  const fgMap: Record<string, string> = {
    navy: Colors.primary,
    gold: '#92400E',
    success: '#166534',
    warning: '#92400E',
    muted: Colors.textSecondary,
  };
  return (
    <View style={[styles.badge, { backgroundColor: bgMap[tone] }]}>
      <Text style={[styles.badgeText, { color: fgMap[tone] }]}>{label}</Text>
    </View>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <View style={styles.emptyWrap}>
      <Text style={styles.emptyTitle}>{title}</Text>
      <Text style={styles.emptyDesc}>{description}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.md,
    gap: Spacing.sm,
  },
  headerTextWrap: {
    flex: 1,
  },
  headerTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.xl,
    lineHeight: 28,
    color: Colors.primary,
    paddingRight: 4,
  },
  headerSubtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
    color: Colors.textSecondary,
    marginTop: 2,
    paddingRight: 4,
  },
  rightSlot: {
    flexShrink: 0,
  },
  card: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: Spacing.md,
    marginBottom: Spacing.md,
    ...Elevation.md,
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: BorderRadius.full,
    alignSelf: 'flex-start',
  },
  badgeText: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
  },
  emptyWrap: {
    backgroundColor: Colors.borderLight,
    borderRadius: BorderRadius.md,
    padding: Spacing.lg,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: Colors.border,
  },
  emptyTitle: {
    fontSize: Typography.fontSize.md,
    fontWeight: '600',
    color: Colors.text,
    marginBottom: 4,
  },
  emptyDesc: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    textAlign: 'center',
  },
});
