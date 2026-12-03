import React, { useEffect, useRef, useState } from 'react';
import {
  View,
  TouchableOpacity,
  StyleSheet,
  ViewStyle,
  Animated,
  Platform,
  AccessibilityInfo,
} from 'react-native';
import { Glass } from '../../constants/theme';

interface MSGIGlassCardProps {
  children: React.ReactNode;
  style?: ViewStyle;
  onPress?: () => void;
  variant?: 'default' | 'strong' | 'tinted';
  accessibilityLabel?: string;
}

export function MSGIGlassCard({
  children,
  style,
  onPress,
  variant = 'default',
  accessibilityLabel,
}: MSGIGlassCardProps) {
  const scaleAnim = useRef(new Animated.Value(1)).current;
  const [reduceMotion, setReduceMotion] = useState(false);

  useEffect(() => {
    let mounted = true;
    AccessibilityInfo.isReduceMotionEnabled()
      .then((enabled) => {
        if (mounted) setReduceMotion(Boolean(enabled));
      })
      .catch(() => {});
    return () => {
      mounted = false;
    };
  }, []);

  const handlePressIn = () => {
    if (!onPress || reduceMotion) return;
    Animated.timing(scaleAnim, {
      toValue: 0.992,
      duration: 120,
      useNativeDriver: true,
    }).start();
  };

  const handlePressOut = () => {
    if (!onPress || reduceMotion) return;
    Animated.timing(scaleAnim, {
      toValue: 1,
      duration: 160,
      useNativeDriver: true,
    }).start();
  };

  const webGlassStyle =
    Platform.OS === 'web'
      ? ({
          backgroundImage:
            variant === 'tinted'
              ? 'linear-gradient(180deg, rgba(244,248,255,0.92) 0%, rgba(235,242,254,0.84) 100%)'
              : 'linear-gradient(180deg, rgba(255,255,255,0.94) 0%, rgba(248,250,255,0.84) 100%)',
          backdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          WebkitBackdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          boxShadow:
            '0 14px 32px -12px rgba(15, 39, 75, 0.14), 0 4px 12px -2px rgba(15, 39, 75, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.96), inset 0 -1px 0 rgba(26, 54, 93, 0.05)',
        } as any)
      : undefined;

  const surfaceStyle =
    variant === 'strong'
      ? styles.surfaceStrong
      : variant === 'tinted'
        ? styles.surfaceTinted
        : styles.surfaceDefault;

  if (onPress) {
    return (
      <Animated.View style={[{ transform: [{ scale: scaleAnim }] }]}>
        <TouchableOpacity
          onPress={onPress}
          onPressIn={handlePressIn}
          onPressOut={handlePressOut}
          activeOpacity={0.92}
          accessibilityRole="button"
          accessibilityLabel={accessibilityLabel}
          data-msgi-card="interactive"
          style={[styles.base, surfaceStyle, webGlassStyle, style]}
        >
          {children}
        </TouchableOpacity>
      </Animated.View>
    );
  }

  return (
    <View data-msgi-card="true" style={[styles.base, surfaceStyle, webGlassStyle, style]}>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  base: {
    borderRadius: Glass.radius,
    borderWidth: 1,
    borderColor: Glass.border,
    padding: 16,
    marginBottom: 14,
    shadowColor: '#10274B',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 3,
  },
  surfaceDefault: {
    backgroundColor: Glass.background,
  },
  surfaceStrong: {
    backgroundColor: Glass.backgroundStrong,
  },
  surfaceTinted: {
    backgroundColor: 'rgba(241, 245, 255, 0.78)',
  },
});
