import React from 'react';
import {
  TouchableOpacity,
  Text,
  StyleSheet,
  ActivityIndicator,
  View,
  ViewStyle,
} from 'react-native';
import { Colors, BorderRadius, Typography, Spacing } from '../../constants/theme';

interface PremiumAuthButtonProps {
  label: string;
  onPress: () => void;
  variant?: 'gold' | 'outline' | 'navy';
  icon?: string;
  loading?: boolean;
  disabled?: boolean;
  style?: ViewStyle;
  accessibilityLabel?: string;
}

export function PremiumAuthButton({
  label,
  onPress,
  variant = 'gold',
  icon,
  loading = false,
  disabled = false,
  style,
  accessibilityLabel,
}: PremiumAuthButtonProps) {
  const isGold = variant === 'gold';
  const isOutline = variant === 'outline';

  return (
    <TouchableOpacity
      style={[
        styles.base,
        isGold && styles.gold,
        isOutline && styles.outline,
        variant === 'navy' && styles.navy,
        (disabled || loading) && styles.disabled,
        style,
      ]}
      onPress={onPress}
      disabled={disabled || loading}
      activeOpacity={0.85}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel || label}
    >
      {loading ? (
        <ActivityIndicator color={isGold ? Colors.primaryDark : '#FFFFFF'} />
      ) : (
        <View style={styles.contentRow}>
          {icon ? (
            <Text style={[styles.icon, isGold ? styles.goldText : styles.lightText]}>{icon}</Text>
          ) : null}
          <Text style={[styles.label, isGold ? styles.goldText : styles.lightText]}>
            {label}
          </Text>
        </View>
      )}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  base: {
    minHeight: 50,
    borderRadius: BorderRadius.full,
    paddingHorizontal: Spacing.lg,
    paddingVertical: 13,
    justifyContent: 'center',
    alignItems: 'center',
    width: '100%',
  },
  gold: {
    backgroundColor: Colors.accentLight,
    borderWidth: 1,
    borderColor: '#FDE68A',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.28,
    shadowRadius: 8,
    elevation: 5,
  },
  outline: {
    backgroundColor: 'rgba(15, 35, 66, 0.72)',
    borderWidth: 1.25,
    borderColor: 'rgba(255, 255, 255, 0.42)',
  },
  navy: {
    backgroundColor: Colors.primary,
    borderWidth: 1,
    borderColor: 'rgba(212, 175, 55, 0.4)',
    shadowColor: Colors.primaryDark,
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.28,
    shadowRadius: 6,
    elevation: 3,
  },
  disabled: {
    opacity: 0.65,
  },
  contentRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: Spacing.sm,
  },
  icon: {
    fontSize: 17,
  },
  label: {
    ...Typography.presets.button,
    fontSize: Typography.fontSize.md,
    lineHeight: 22,
    letterSpacing: 0.3,
  },
  goldText: {
    color: Colors.primaryDark,
  },
  lightText: {
    color: '#FFFFFF',
  },
});
