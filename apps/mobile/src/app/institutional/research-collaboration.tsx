import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { api } from '@/lib/api';
import { ProjectItem } from '@/types/business';
import { Colors, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';

export default function ResearchCollaborationScreen() {
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadProjects = useCallback(async () => {
    try {
      const res = await api.listProjects();
      setProjects(Array.isArray((res as any)?.data) ? (res as any).data : Array.isArray(res) ? res : []);
    } catch {
      setProjects([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  const handleJoin = async (projectId: string) => {
    setBusyId(projectId);
    setFeedback(null);
    try {
      await api.joinProject(projectId);
      setProjects((prev) =>
        prev.map((p) =>
          p.id === projectId ? { ...p, is_member: true, member_count: p.member_count + 1 } : p
        )
      );
      setFeedback('Joined research collaboration project!');
    } catch (err: any) {
      setFeedback(err?.message || 'Unable to join project.');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Research Collaboration"
      subtitle="Faculty, student & alumni interdisciplinary research projects"
      icon="🔬"
    >
      {feedback && (
        <View style={styles.banner}>
          <Text style={styles.bannerText}>{feedback}</Text>
        </View>
      )}

      {loading ? (
        <ActivityIndicator size="large" color={Colors.primary} style={{ marginTop: 32 }} />
      ) : projects.length === 0 ? (
        <EmptyState title="No research projects" description="Research projects will appear here." />
      ) : (
        <View style={styles.list}>
          {projects.map((p) => (
            <MSGIGlassCard key={p.id} variant="strong" style={styles.card}>
              <View style={styles.topRow}>
                <StatusBadge label={p.status} tone="navy" />
                <Text style={styles.members}>{p.member_count} researchers</Text>
              </View>
              <Text style={styles.title}>{p.title}</Text>
              <Text style={styles.body}>{p.description}</Text>
              <Text style={styles.meta}>
                Lead: {p.owner_name} • Skills: {p.required_skills.join(', ')}
              </Text>
              <Pressable
                style={[styles.btn, p.is_member && styles.btnDone]}
                disabled={p.is_member || busyId === p.id}
                onPress={() => handleJoin(p.id)}
              >
                <Text style={styles.btnText}>
                  {p.is_member ? 'Collaborating ✓' : 'Join Research Team'}
                </Text>
              </Pressable>
            </MSGIGlassCard>
          ))}
        </View>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: '#DCFCE7',
    padding: 12,
    borderRadius: 10,
    marginBottom: 12,
  },
  bannerText: { color: Colors.success, fontWeight: '600', fontSize: 13 },
  list: { gap: 12 },
  card: { padding: 18, gap: 8 },
  topRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  members: { fontSize: 12, fontWeight: '700', color: Colors.primary },
  title: { fontSize: 17, fontWeight: '700', fontFamily: Typography.fontFamily.serif, color: Colors.primary },
  body: { fontSize: 14, lineHeight: 20, color: Colors.textSecondary },
  meta: { fontSize: 12, color: Colors.textMuted },
  btn: {
    alignSelf: 'flex-start',
    backgroundColor: Colors.primary,
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 10,
    marginTop: 4,
  },
  btnDone: { backgroundColor: Colors.success },
  btnText: { color: Colors.card, fontWeight: '700', fontSize: 13 },
});
