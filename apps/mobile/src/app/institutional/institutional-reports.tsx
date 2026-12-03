import React, { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { api } from '@/lib/api';
import { Colors, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { StatusBadge } from '@/components/ui/DesignSystem';

export default function InstitutionalReportsScreen() {
  const [loading, setLoading] = useState(true);
  const [metrics, setMetrics] = useState({
    alumniMapped: 0,
    countries: 0,
    events: 0,
    jobs: 0,
    startups: 0,
    courses: 0,
    communities: 0,
  });

  useEffect(() => {
    Promise.all([
      api.get<any>('/api/v1/alumni/locations/summary').catch(() => null),
      api.listEvents({ include_past: true }).catch(() => null),
      api.listJobs({ limit: 50 }).catch(() => null),
      api.listStartups({ limit: 50 }).catch(() => null),
      api.listLearningResources().catch(() => null),
      api.listCommunities().catch(() => null),
    ])
      .then(([loc, ev, jobs, st, lr, cm]) => {
        const toArr = (v: any) => (Array.isArray(v?.data) ? v.data : Array.isArray(v) ? v : []);
        setMetrics({
          alumniMapped: (loc as any)?.data?.mapped_alumni ?? (loc as any)?.mapped_alumni ?? 0,
          countries: (loc as any)?.data?.countries?.length ?? (loc as any)?.countries?.length ?? 0,
          events: toArr(ev).length,
          jobs: toArr(jobs).length,
          startups: toArr(st).length,
          courses: toArr(lr).length,
          communities: toArr(cm).length,
        });
      })
      .finally(() => setLoading(false));
  }, []);

  const cards = [
    { label: 'Mapped Global Alumni', value: metrics.alumniMapped, badge: 'Global Connect' },
    { label: 'Countries Represented', value: metrics.countries, badge: 'PostgreSQL' },
    { label: 'Active Opportunities', value: metrics.jobs, badge: 'CareerBridge' },
    { label: 'Published Events', value: metrics.events, badge: 'Events' },
    { label: 'Startup Hub Listings', value: metrics.startups, badge: 'Startup Hub' },
    { label: 'Academy Courses', value: metrics.courses, badge: 'Learning' },
    { label: 'Active Communities', value: metrics.communities, badge: 'Communities' },
  ];

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Institutional Reports"
      subtitle="Live PostgreSQL-backed ecosystem metrics & annual KPIs"
      icon="📊"
    >
      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginTop: 32 }} />
      ) : (
        <View style={styles.grid}>
          {cards.map((c) => (
            <MSGIGlassCard key={c.label} variant="strong" style={styles.card}>
              <StatusBadge label={c.badge} tone="gold" />
              <Text style={styles.value}>{c.value}</Text>
              <Text style={styles.label}>{c.label}</Text>
            </MSGIGlassCard>
          ))}
        </View>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  card: { flexBasis: '47%', minWidth: 160, flexGrow: 1, padding: 18, gap: 6 },
  value: { fontSize: 28, fontWeight: '800', fontFamily: Typography.fontFamily.serif, color: Colors.primary },
  label: { fontSize: 13, fontWeight: '600', color: Colors.textSecondary },
});
