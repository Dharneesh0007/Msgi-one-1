import React, { useEffect, useRef, useState } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  Animated,
  Easing,
  AccessibilityInfo,
  Platform,
  LayoutChangeEvent,
} from 'react-native';
import { Colors, BorderRadius, Typography, Spacing } from '../../constants/theme';

export type LoginRoleOption = 'student' | 'alumni' | 'admin';

const ROLE_OPTIONS: { id: LoginRoleOption; label: string }[] = [
  { id: 'student', label: 'Student' },
  { id: 'alumni', label: 'Alumni' },
  { id: 'admin', label: 'Admin' },
];

interface RoleSelectorProps {
  selectedRole: LoginRoleOption;
  onSelectRole: (role: LoginRoleOption) => void;
}

export function RoleSelector({ selectedRole, onSelectRole }: RoleSelectorProps) {
  const [containerWidth, setContainerWidth] = useState(0);
  const [reduceMotion, setReduceMotion] = useState(false);
  const translateX = useRef(new Animated.Value(0)).current;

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

  const selectedIndex = Math.max(
    0,
    ROLE_OPTIONS.findIndex((r) => r.id === selectedRole)
  );
  const innerPadding = 4;
  const segmentWidth = containerWidth > innerPadding * 2 ? (containerWidth - innerPadding * 2) / ROLE_OPTIONS.length : 0;

  useEffect(() => {
    if (segmentWidth <= 0) return;
    const targetX = selectedIndex * segmentWidth;
    if (reduceMotion) {
      translateX.setValue(targetX);
      return;
    }
    Animated.timing(translateX, {
      toValue: targetX,
      duration: 240,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: true,
    }).start();
  }, [selectedIndex, segmentWidth, reduceMotion, translateX]);

  const handleLayout = (event: LayoutChangeEvent) => {
    const nextWidth = event.nativeEvent.layout.width;
    if (nextWidth !== containerWidth) {
      setContainerWidth(nextWidth);
    }
  };

  const webGlassContainer =
    Platform.OS === 'web'
      ? ({
          backdropFilter: 'blur(12px)',
          WebkitBackdropFilter: 'blur(12px)',
        } as any)
      : undefined;

  const webGoldPill =
    Platform.OS === 'web'
      ? ({
          backgroundImage: 'linear-gradient(135deg, #FFE9A0 0%, #F2CA58 55%, #D4A62A 100%)',
          boxShadow: '0 4px 14px rgba(242, 202, 88, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.65)',
        } as any)
      : undefined;

  return (
    <View
      style={[styles.container, webGlassContainer]}
      onLayout={handleLayout}
      accessibilityRole="tablist"
    >
      {segmentWidth > 0 && (
        <Animated.View
          pointerEvents="none"
          style={[
            styles.activeHighlight,
            webGoldPill,
            {
              width: segmentWidth,
              transform: [{ translateX }],
            },
          ]}
        />
      )}

      {ROLE_OPTIONS.map((item) => {
        const active = item.id === selectedRole;
        return (
          <TouchableOpacity
            key={item.id}
            onPress={() => onSelectRole(item.id)}
            style={styles.pill}
            activeOpacity={0.85}
            accessibilityRole="tab"
            accessibilityState={{ selected: active }}
            accessibilityLabel={`${item.label} Login`}
          >
            <Text style={[styles.pillText, active && styles.pillTextActive]}>
              {item.label}
            </Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    position: 'relative',
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'rgba(10, 25, 52, 0.62)',
    borderRadius: BorderRadius.full,
    padding: 4,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.22)',
    borderTopColor: 'rgba(255, 255, 255, 0.34)',
    width: '100%',
    minHeight: 52,
    overflow: 'hidden',
  },
  activeHighlight: {
    position: 'absolute',
    top: 4,
    bottom: 4,
    left: 4,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F2CA58',
    borderWidth: 1,
    borderColor: '#FFE9A0',
    shadowColor: '#F2CA58',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.35,
    shadowRadius: 8,
    elevation: 4,
  },
  pill: {
    flex: 1,
    minHeight: 44,
    borderRadius: BorderRadius.full,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: Spacing.sm,
    zIndex: 1,
  },
  pillText: {
    ...Typography.presets.label,
    fontSize: Typography.fontSize.sm,
    color: '#E2E8F0',
    textAlign: 'center',
  },
  pillTextActive: {
    ...Typography.presets.button,
    color: Colors.primaryDark,
  },
});
