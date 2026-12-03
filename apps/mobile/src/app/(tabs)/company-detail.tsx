import React, { useCallback, useEffect, useState } from 'react';
import { View, Text, ActivityIndicator, StyleSheet } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { api } from '../../lib/api';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { MSGIGlassCard } from '../../components/ui/MSGIGlassCard';
import { StatusBadge, EmptyState } from '../../components/ui/DesignSystem';
import { Colors, Typography, Spacing } from '../../constants/theme';

export default function CompanyDetailScreen() {
  const { name } = useLocalSearchParams<{ name?: string }>();
  const router = useRouter();
  const [company, setCompany] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  const loadCompany = useCallback(async () => {
    if (!name) {
      setLoading(false);
      return;
    }
    try {
      setLoading(true);
      const list = await api.listAlumniCompanies(String(name));
      const exact =
        (list || []).find((c) => c.name.toLowerCase() === String(name).toLowerCase()) ||
        (list || [])[0] ||
        null;
      setCompany(exact);
    } catch {
      setCompany(null);
    } finally {
      setLoading(false);
    }
  }, [name]);

  useEffect(() => {
    loadCompany();
  }, [loadCompany]);

  return (
    <ModulePageLayout
      activeNavId="network"
      title={company?.name || String(name || 'Company')}
      subtitle={company?.industry || 'Institutional Partner & Alumni Employer'}
      icon="🏢"
    >
      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginVertical: 40 }} />
      ) : !company ? (
        <EmptyState
          title="Company details unavailable"
          description="No verified alumni or active CareerBridge records matched this organization."
        />
      ) : (
        <>
          <MSGIGlassCard variant="strong">
            <View style={styles.headerRow}>
              <View style={styles.logoBox}>
                <Text style={styles.logoText}>{company.name?.[0]?.toUpperCase() || 'C'}</Text>
              </View>
              <View style={{ flex: 1 }}>
                <Text style={styles.companyName}>{company.name}</Text>
                <Text style={styles.industry}>{company.industry}</Text>
                {company.locations?.length > 0 ? (
                  <Text style={styles.meta}>📍 {company.locations.join(' • ')}</Text>
                ) : null}
              </View>
              <StatusBadge label={`${company.alumni_count} Alumni`} tone="gold" />
            </View>
          </MSGIGlassCard>

          <Text style={styles.sectionTitle}>
            Verified Alumni at {company.name} ({company.alumni?.length || 0})
          </Text>
          {!company.alumni?.length ? (
            <EmptyState
              title="No public alumni listed"
              description="Verified alumni working here have not made their company affiliation public."
            />
          ) : (
            company.alumni.map((a: any) => (
              <MSGIGlassCard
                key={a.id}
                onPress={() => router.push(`/(tabs)/alumni-detail?id=${a.id}` as any)}
              >
                <View style={styles.rowBetween}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.itemTitle}>{a.full_name}</Text>
                    <Text style={styles.itemSub}>
                      {a.current_title || 'Alumni'} • Class of {a.graduation_year} ({a.major})
                    </Text>
                  </View>
                  <Text style={styles.linkText}>Profile →</Text>
                </View>
              </MSGIGlassCard>
            ))
          )}

          <Text style={[styles.sectionTitle, { marginTop: Spacing.md }]}>
            CareerBridge Opportunities ({company.jobs?.length || 0})
          </Text>
          {!company.jobs?.length ? (
            <EmptyState
              title="No active job postings"
              description="No open CareerBridge roles are currently listed for this organization."
            />
          ) : (
            company.jobs.map((j: any) => (
              <MSGIGlassCard
                key={j.id}
                onPress={() => router.push('/(tabs)/opportunities')}
              >
                <View style={styles.rowBetween}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.itemTitle}>{j.title}</Text>
                    <Text style={styles.itemSub}>
                      📍 {j.location} • {String(j.opportunity_type || 'role').replace('_', ' ')}
                    </Text>
                  </View>
                  <Text style={styles.linkText}>Apply →</Text>
                </View>
              </MSGIGlassCard>
            ))
          )}
        </>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  headerRow: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md },
  logoBox: {
    width: 56,
    height: 56,
    borderRadius: 16,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  logoText: { color: Colors.accentLight, fontSize: 22, fontWeight: '700' },
  companyName: { ...Typography.presets.displayHeading, fontSize: 20, color: Colors.primaryDark },
  industry: { ...Typography.presets.secondaryHighlight, fontSize: 13.5, color: Colors.textSecondary, marginTop: 2 },
  meta: { ...Typography.presets.body, fontSize: 12, color: Colors.primary, marginTop: 4 },
  sectionTitle: { ...Typography.presets.displayHeading, fontSize: 16, color: Colors.primary, marginBottom: 8 },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 10 },
  itemTitle: { ...Typography.presets.label, fontSize: 15, color: Colors.text },
  itemSub: { ...Typography.presets.body, fontSize: 12.5, color: Colors.textSecondary, marginTop: 2 },
  linkText: { ...Typography.presets.label, fontSize: 12.5, color: Colors.primary },
});
