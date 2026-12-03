import React, { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { useRouter } from 'expo-router';
import { api } from '@/lib/api';
import { Colors, Glass, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { StatusBadge } from '@/components/ui/DesignSystem';

export default function DepartmentConnectScreen() {
  const router = useRouter();
  const [alumni, setAlumni] = useState<any[]>([]);
  const [selectedDept, setSelectedDept] = useState<string>('All');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<any>('/api/v1/alumni?limit=50')
      .then((res: any) => setAlumni(Array.isArray((res as any)?.data) ? (res as any).data : Array.isArray(res) ? res : []))
      .catch(() => setAlumni([]))
      .finally(() => setLoading(false));
  }, []);

  const departments = useMemo(() => {
    const set = new Set<string>();
    alumni.forEach((a) => {
      if (a.major) set.add(a.major);
    });
    return ['All', ...Array.from(set).sort()];
  }, [alumni]);

  const filtered = useMemo(() => {
    if (selectedDept === 'All') return alumni;
    return alumni.filter((a) => a.major === selectedDept);
  }, [alumni, selectedDept]);

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Department Connect"
      subtitle="Connect with MSEC alumni across academic departments"
      icon="🎓"
    >
      <View style={styles.chipRow}>
        {departments.map((dept) => {
          const active = dept === selectedDept;
          return (
            <Pressable
              key={dept}
              style={[styles.chip, active && styles.chipActive]}
              onPress={() => setSelectedDept(dept)}
            >
              <Text style={[styles.chipText, active && styles.chipTextActive]}>{dept}</Text>
            </Pressable>
          );
        })}
      </View>

      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginTop: 32 }} />
      ) : (
        <View style={styles.list}>
          {filtered.map((a) => (
            <MSGIGlassCard key={a.id} variant="strong" style={styles.card}>
              <View style={styles.topRow}>
                <Text style={styles.name}>{a.full_name}</Text>
                <StatusBadge label={a.major || 'Engineering'} tone="gold" />
              </View>
              <Text style={styles.role}>
                {a.current_role || 'Alumni'} {a.current_company ? `at ${a.current_company}` : ''}
              </Text>
              <Text style={styles.meta}>
                Class of {a.graduation_year || '—'} • {a.city || 'Global'}
              </Text>
              <Pressable
                style={styles.btn}
                onPress={() => router.push(`/(tabs)/network`)}
              >
                <Text style={styles.btnText}>View in Alumni Network →</Text>
              </Pressable>
            </MSGIGlassCard>
          ))}
        </View>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginBottom: 14 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 999,
    backgroundColor: Glass.background,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  chipActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  chipText: { fontSize: 12, fontWeight: '700', color: Colors.primary },
  chipTextActive: { color: Colors.card },
  list: { gap: 12 },
  card: { padding: 16, gap: 6 },
  topRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  name: { fontSize: 16, fontWeight: '700', fontFamily: Typography.fontFamily.serif, color: Colors.primary },
  role: { fontSize: 13, color: Colors.textSecondary },
  meta: { fontSize: 12, color: Colors.textMuted },
  btn: { alignSelf: 'flex-start', marginTop: 4 },
  btnText: { fontSize: 12, fontWeight: '700', color: Colors.accentDark },
});
