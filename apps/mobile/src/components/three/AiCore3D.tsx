import React from 'react';
import { View, Text, StyleSheet } from 'react-native';

export function AiCore3D({ size = 56 }: { size?: number }) {
  return (
    <View style={[styles.orb, { width: size, height: size, borderRadius: size / 2 }]}>
      <Text style={styles.emoji}>🤖</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  orb: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    justifyContent: 'center',
    alignItems: 'center',
  },
  emoji: { fontSize: 28 },
});
