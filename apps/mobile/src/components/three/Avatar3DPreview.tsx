import React from 'react';
import { View, Text, StyleSheet } from 'react-native';

export interface Avatar3DConfig {
  base_style?: string;
  skin_tone?: string;
  outfit_color?: string;
  accessory?: string;
}

export function Avatar3DPreview({ config }: { config: Avatar3DConfig }) {
  return (
    <View style={[styles.badge, { backgroundColor: config.outfit_color || '#1A365D' }]}>
      <Text style={styles.emoji}>
        {config.accessory === 'grad_cap'
          ? '🎓'
          : config.accessory === 'headset'
            ? '🎧'
            : config.accessory === 'glasses'
              ? '👓'
              : '🧑'}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    width: 68,
    height: 68,
    borderRadius: 34,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emoji: { fontSize: 28 },
});
