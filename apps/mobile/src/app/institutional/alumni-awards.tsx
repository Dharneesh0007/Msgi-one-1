import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Colors, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { StatusBadge } from '@/components/ui/DesignSystem';

const SYNTHETIC_AWARDEES = [
  {
    id: 'award-1',
    name: 'Kenji Sato (Synthetic Demo)',
    batch: 'Class of 2018 • Computer Science',
    award: 'Distinguished AI Systems Innovator Award 2026',
    citation: 'Recognized for pioneering distributed LLM inference pipelines and mentoring MSEC students in Tokyo.',
  },
  {
    id: 'award-2',
    name: 'Ananya Sharma (Synthetic Demo)',
    batch: 'Class of 2019 • Computer Science',
    award: 'Young Alumni Leadership Excellence Award 2026',
    citation: 'Honored for leading cloud-scale developer platforms and sponsoring 25+ student mentorship cohorts.',
  },
  {
    id: 'award-3',
    name: 'Dr. Sneha Kulkarni (Synthetic Demo)',
    batch: 'Class of 2016 • Biotechnology & AI',
    award: 'Global Research & Social Impact Honor 2026',
    citation: 'Awarded for open-source computational genomics tools and rural STEM outreach.',
  },
];

export default function AlumniAwardsScreen() {
  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Alumni Awards"
      subtitle="Celebrating distinguished MSEC alumni achievers (synthetic_demo)"
      icon="🏆"
    >
      <View style={styles.list}>
        {SYNTHETIC_AWARDEES.map((item) => (
          <MSGIGlassCard key={item.id} variant="strong" style={styles.card}>
            <View style={styles.row}>
              <StatusBadge label="2026 Laureate" tone="gold" />
              <Text style={styles.batch}>{item.batch}</Text>
            </View>
            <Text style={styles.award}>{item.award}</Text>
            <Text style={styles.name}>{item.name}</Text>
            <Text style={styles.citation}>{item.citation}</Text>
          </MSGIGlassCard>
        ))}
      </View>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  list: { gap: 12 },
  card: { padding: 18, gap: 6 },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 },
  batch: { fontSize: 12, color: Colors.textMuted, fontWeight: '600' },
  award: { fontSize: 16, fontWeight: '700', fontFamily: Typography.fontFamily.serif, color: Colors.primary, marginTop: 4 },
  name: { fontSize: 14, fontWeight: '700', color: Colors.accentDark },
  citation: { fontSize: 13, lineHeight: 19, color: Colors.textSecondary },
});
