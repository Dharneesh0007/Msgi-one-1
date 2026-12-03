import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { api } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import { Colors, Typography } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { StatusBadge } from '@/components/ui/DesignSystem';

export default function AdminSupportScreen() {
  const { user } = useAuth();
  const isAdmin = Boolean(user?.roles?.includes('admin'));
  const [verifications, setVerifications] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (!isAdmin) return;
    setLoading(true);
    Promise.all([
      api.getPendingVerifications().catch(() => ({ data: [] })),
      api.getAdminAuditLogs().catch(() => ({ data: [] })),
    ])
      .then(([vRes, aRes]) => {
        const vList = (vRes as any)?.data ?? vRes; setVerifications(Array.isArray(vList) ? vList : []);
        const aList = (aRes as any)?.data ?? aRes; setAuditLogs(Array.isArray(aList) ? aList : []);
      })
      .finally(() => setLoading(false));
  }, [isAdmin]);

  const handleDecision = async (id: string, decision: 'approved' | 'rejected') => {
    try {
      await api.decideVerification(id, decision, `Reviewed via Admin & Support (${decision})`);
      setVerifications((prev) => prev.filter((v) => v.id !== id));
      setFeedback(`Verification ${decision}.`);
    } catch (err: any) {
      setFeedback(err?.message || 'Unable to process verification.');
    }
  };

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Admin & Support"
      subtitle="Institutional governance, verification queue & helpdesk"
      icon="🛡️"
    >
      <MSGIGlassCard variant="strong" style={styles.card}>
        <StatusBadge label="Institutional Helpdesk" tone="navy" />
        <Text style={styles.title}>MSEC Alumni & Student Support Desk</Text>
        <Text style={styles.body}>
          For transcript requests, alumni ID verification, or chapter inquiries, contact the Institutional Office (support@example.msgi.edu • Mon–Fri, 9:00 AM – 5:00 PM IST).
        </Text>
      </MSGIGlassCard>

      {isAdmin ? (
        <View style={styles.adminSection}>
          {feedback && (
            <View style={styles.banner}>
              <Text style={styles.bannerText}>{feedback}</Text>
            </View>
          )}
          {loading ? (
            <ActivityIndicator size="large" color={Colors.primary} style={{ marginTop: 20 }} />
          ) : (
            <>
              <MSGIGlassCard variant="strong" style={styles.card}>
                <Text style={styles.title}>Pending Verification Requests ({verifications.length})</Text>
                {verifications.length === 0 ? (
                  <Text style={styles.body}>All verification requests have been reviewed.</Text>
                ) : (
                  verifications.map((v) => (
                    <View key={v.id} style={styles.verifItem}>
                      <Text style={styles.verifText}>
                        Role: {v.requested_role} • User: {v.user_id}
                      </Text>
                      <View style={styles.btnRow}>
                        <Pressable
                          style={styles.approveBtn}
                          onPress={() => handleDecision(v.id, 'approved')}
                        >
                          <Text style={styles.btnText}>Approve</Text>
                        </Pressable>
                        <Pressable
                          style={styles.rejectBtn}
                          onPress={() => handleDecision(v.id, 'rejected')}
                        >
                          <Text style={styles.btnText}>Reject</Text>
                        </Pressable>
                      </View>
                    </View>
                  ))
                )}
              </MSGIGlassCard>

              <MSGIGlassCard variant="strong" style={styles.card}>
                <Text style={styles.title}>Recent Audit Logs ({auditLogs.length})</Text>
                {auditLogs.slice(0, 5).map((log) => (
                  <Text key={log.id} style={styles.body}>
                    • {log.action} ({log.target_type})
                  </Text>
                ))}
              </MSGIGlassCard>
            </>
          )}
        </View>
      ) : (
        <MSGIGlassCard variant="strong" style={styles.card}>
          <StatusBadge label="Role-Based Access" tone="gold" />
          <Text style={styles.title}>Governance Controls Restricted</Text>
          <Text style={styles.body}>
            Verification queue approvals and institutional audit logs are restricted to verified Administrator accounts.
          </Text>
        </MSGIGlassCard>
      )}
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  card: { padding: 18, gap: 8, marginBottom: 12 },
  adminSection: { gap: 12 },
  title: { fontSize: 16, fontWeight: '700', fontFamily: Typography.fontFamily.serif, color: Colors.primary },
  body: { fontSize: 13, lineHeight: 19, color: Colors.textSecondary },
  banner: { backgroundColor: '#DCFCE7', padding: 12, borderRadius: 10 },
  bannerText: { color: Colors.success, fontWeight: '600', fontSize: 13 },
  verifItem: { paddingVertical: 8, borderTopWidth: 1, borderTopColor: Colors.border, gap: 8 },
  verifText: { fontSize: 13, color: Colors.text, fontWeight: '600' },
  btnRow: { flexDirection: 'row', gap: 8 },
  approveBtn: { backgroundColor: Colors.success, paddingHorizontal: 12, paddingVertical: 7, borderRadius: 8 },
  rejectBtn: { backgroundColor: Colors.error, paddingHorizontal: 12, paddingVertical: 7, borderRadius: 8 },
  btnText: { color: Colors.card, fontSize: 12, fontWeight: '700' },
});
