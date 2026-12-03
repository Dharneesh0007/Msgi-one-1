import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

export function NetworkScene3D({
  title = 'MSGI Global Alumni Constellation',
  subtitle = 'Interactive institutional network across 12 modules',
}: {
  title?: string;
  subtitle?: string;
  height?: number;
}) {
  return (
    <View style={styles.fallbackCard}>
      <Text style={styles.fallbackTitle}>{title}</Text>
      <Text style={styles.fallbackSub}>{subtitle}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  fallbackCard: {
    backgroundColor: Colors.primaryDark,
    borderRadius: BorderRadius.lg,
    padding: Spacing.md,
    marginBottom: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.primaryLight,
  },
  fallbackTitle: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.md,
    fontWeight: '700',
  },
  fallbackSub: {
    color: Colors.accentLight,
    fontSize: Typography.fontSize.xs,
    marginTop: 4,
  },
});
