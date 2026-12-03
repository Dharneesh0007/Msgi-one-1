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

export interface GlassTabOption<T extends string> {
  id: T;
  label: string;
  badge?: number;
}

interface GlassTabsProps<T extends string> {
  options: GlassTabOption<T>[];
  selected: T;
  onSelect: (id: T) => void;
}

export function GlassTabs<T extends string>({
  options,
  selected,
  onSelect,
}: GlassTabsProps<T>) {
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
    options.findIndex((o) => o.id === selected)
  );
  const innerPadding = 4;
  const segmentWidth =
    containerWidth > innerPadding * 2 ? (containerWidth - innerPadding * 2) / options.length : 0;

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

  const webGlass =
    Platform.OS === 'web'
      ? ({
          backdropFilter: 'blur(14px) saturate(160%)',
          WebkitBackdropFilter: 'blur(14px) saturate(160%)',
          boxShadow: '0 4px 16px rgba(16, 39, 75, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.8)',
        } as any)
      : undefined;

  return (
    <View style={[styles.container, webGlass]} onLayout={handleLayout} accessibilityRole="tablist">
      {segmentWidth > 0 && (
        <Animated.View
          pointerEvents="none"
          style={[
            styles.activePill,
            {
              width: segmentWidth,
              transform: [{ translateX }],
            },
          ]}
        />
      )}

      {options.map((opt) => {
        const active = opt.id === selected;
        return (
          <TouchableOpacity
            key={opt.id}
            onPress={() => onSelect(opt.id)}
            style={styles.tabBtn}
            activeOpacity={0.85}
            accessibilityRole="tab"
            accessibilityState={{ selected: active }}
          >
            <Text style={[styles.tabLabel, active && styles.tabLabelActive]}>
              {opt.label}
              {opt.badge !== undefined ? ` (${opt.badge})` : ''}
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
    backgroundColor: 'rgba(226, 232, 240, 0.62)',
    borderRadius: BorderRadius.full,
    padding: 4,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.85)',
    minHeight: 48,
    width: '100%',
    maxWidth: 420,
    overflow: 'hidden',
  },
  activePill: {
    position: 'absolute',
    top: 4,
    bottom: 4,
    left: 4,
    borderRadius: BorderRadius.full,
    backgroundColor: Colors.primary,
    borderWidth: 1,
    borderColor: 'rgba(212, 175, 55, 0.45)',
    shadowColor: Colors.primaryDark,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.18,
    shadowRadius: 6,
    elevation: 3,
  },
  tabBtn: {
    flex: 1,
    minHeight: 40,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: Spacing.sm,
    zIndex: 1,
  },
  tabLabel: {
    ...Typography.presets.label,
    fontSize: 13.5,
    color: Colors.textSecondary,
  },
  tabLabelActive: {
    ...Typography.presets.button,
    color: '#FFFFFF',
  },
});
