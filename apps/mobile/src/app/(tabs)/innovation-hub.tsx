import React, { useEffect } from 'react';
import { Pressable, StyleSheet, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { Colors, Typography } from '@/constants/theme';

export default function InnovationHubRedirectScreen() {
  const router = useRouter();

  useEffect(() => {
    const timer = setTimeout(() => {
      router.replace('/(tabs)/institutional-connect');
    }, 100);
    return () => clearTimeout(timer);
  }, [router]);

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Module Relocated"
      subtitle="Research collaboration is now part of Institutional Connect"
      icon="🏛️"
    >
      <MSGIGlassCard variant="strong" style={styles.card}>
        <Text style={styles.heading}>Innovation Hub has moved</Text>
        <Text style={styles.body}>
          Collaborative research projects are now accessible inside Institutional Connect under Research Collaboration.
        </Text>
        <Pressable
          style={styles.button}
          onPress={() => router.replace('/(tabs)/institutional-connect')}
        >
          <Text style={styles.buttonText}>Go to Institutional Connect →</Text>
        </Pressable>
      </MSGIGlassCard>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 20,
    gap: 12,
  },
  heading: {
    fontSize: 18,
    fontWeight: '700',
    fontFamily: Typography.fontFamily.serif,
    color: Colors.primary,
  },
  body: {
    fontSize: 14,
    lineHeight: 20,
    color: Colors.textSecondary,
  },
  button: {
    alignSelf: 'flex-start',
    backgroundColor: Colors.primary,
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 10,
  },
  buttonText: {
    color: Colors.card,
    fontWeight: '700',
    fontSize: 14,
  },
});
