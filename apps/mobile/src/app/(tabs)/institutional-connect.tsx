import React, { useState } from 'react';
import { Image, StyleSheet, Text, TouchableOpacity, useWindowDimensions, View } from 'react-native';
import { useRouter } from 'expo-router';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { StatusBadge } from '@/components/ui/DesignSystem';
import { Colors, Typography, Spacing, BorderRadius } from '@/constants/theme';

const CAMPUS_IMAGE = require('../../../assets/msec-campus.jpg');

const INSTITUTIONAL_KPIS = [
  { id: 'kpi-1', label: 'Official Circulars', value: '24', sub: '3 New This Week', icon: '📢' },
  { id: 'kpi-2', label: 'Departments Active', value: '8', sub: 'CSE, IT, ECE, Mech+', icon: '🎓' },
  { id: 'kpi-3', label: 'Research Projects', value: '14', sub: '₹1.8Cr Demo Grants', icon: '🔬' },
  { id: 'kpi-4', label: '2026 Alumni Awards', value: '12', sub: 'Nominations Open', icon: '🏆' },
];

const INSTITUTIONAL_CARDS = [
  {
    id: 'announcements',
    title: 'Announcements',
    badge: '24 Notices',
    subtitle: 'Official MSEC circulars, placement drives & academic notices',
    icon: '📢',
    route: '/institutional/announcements',
  },
  {
    id: 'department-connect',
    title: 'Department Connect',
    badge: '8 Depts',
    subtitle: 'Browse alumni & faculty networks by engineering department',
    icon: '🎓',
    route: '/institutional/department-connect',
  },
  {
    id: 'research-collaboration',
    title: 'Research Collaboration',
    badge: '14 Labs',
    subtitle: 'Join faculty-alumni AI, robotics & sustainability projects',
    icon: '🔬',
    route: '/institutional/research-collaboration',
  },
  {
    id: 'alumni-awards',
    title: 'Alumni Awards',
    badge: '12 Honors',
    subtitle: 'Celebrating distinguished MSEC achievers & annual laureates',
    icon: '🏆',
    route: '/institutional/alumni-awards',
  },
  {
    id: 'institutional-reports',
    title: 'Institutional Reports',
    badge: 'FY 2026',
    subtitle: 'Ecosystem metrics, global alumni reach & placement summaries',
    icon: '📊',
    route: '/institutional/institutional-reports',
  },
  {
    id: 'admin-support',
    title: 'Admin & Support',
    badge: 'SLA 99.9%',
    subtitle: 'Verification governance, audit logs & institutional helpdesk',
    icon: '🛡️',
    route: '/institutional/admin-support',
  },
];

const DEMO_CIRCULARS = [
  {
    id: 'circ-1',
    tag: 'Placement Cell • Demo',
    date: 'Dec 03, 2026',
    title: '2026 Campus & Alumni Referral Drive — Rakuten, Zoho & PayPal',
    summary: 'Final-year B.E./B.Tech students can now submit resumes via Executive Resume Studio for fast-track alumni referrals.',
  },
  {
    id: 'circ-2',
    tag: 'Academic Council • Demo',
    date: 'Dec 01, 2026',
    title: 'Industry Capstone Mentorship Pairing Open for Spring Semester',
    summary: 'Teams of 3–4 students may select an alumni mentor from MentorMatch for joint AI, Cloud, and FinTech capstones.',
  },
  {
    id: 'circ-3',
    tag: 'Alumni Office • Demo',
    date: 'Nov 28, 2026',
    title: 'MSEC Global Alumni Summit & Tech Gala — Speaker Schedule Live',
    summary: 'Keynotes from Tokyo, San Francisco, London, and Chennai chapters are published in the Events module.',
  },
];

const DEMO_RESEARCH_HIGHLIGHTS = [
  {
    id: 'res-1',
    dept: 'CSE & AI Lab • Demo',
    title: 'Low-Latency Tamil/English Edge Speech Models',
    lead: 'Dr. Ramesh Babu & Divya Krishnan (Freshworks)',
    status: 'Recruiting 3 Students',
  },
  {
    id: 'res-2',
    dept: 'ECE & Robotics • Demo',
    title: 'Autonomous Campus Micro-Grid Telemetry',
    lead: 'Prof. Kavitha N. & Meera Sundaram (Sony AI)',
    status: 'Funded • Seed Grant',
  },
];

export default function InstitutionalConnectScreen() {
  const router = useRouter();
  const { width } = useWindowDimensions();
  const isThreeCol = width >= 1060;
  const isTwoCol = width >= 680;
  const [acknowledged, setAcknowledged] = useState<Record<string, boolean>>({});

  const cardWidth = isThreeCol ? '31.8%' : isTwoCol ? '48.5%' : '100%';
  const kpiWidth = width >= 920 ? '23.5%' : isTwoCol ? '48.5%' : '100%';

  return (
    <ModulePageLayout
      activeNavId="institutional"
      title="Institutional Connect"
      subtitle="Official MSEC campus portals, departments, research & governance"
      icon="🏛️"
      rightSlot={<StatusBadge label="Demo Ecosystem Active" tone="gold" />}
    >
      {/* 1. Neatly Aligned KPI Strip */}
      <View style={styles.kpiRow}>
        {INSTITUTIONAL_KPIS.map((kpi) => (
          <View key={kpi.id} style={{ width: kpiWidth as any }}>
            <MSGIGlassCard variant="strong" style={styles.kpiCard}>
              <View style={styles.kpiTop}>
                <Text style={styles.kpiIcon}>{kpi.icon}</Text>
                <Text style={styles.kpiValue}>{kpi.value}</Text>
              </View>
              <Text style={styles.kpiLabel} numberOfLines={1}>{kpi.label}</Text>
              <Text style={styles.kpiSub} numberOfLines={1}>{kpi.sub}</Text>
            </MSGIGlassCard>
          </View>
        ))}
      </View>

      {/* 2. Symmetric 3x2 Portal Grid */}
      <Text style={styles.sectionHeading}>Institutional Portals</Text>
      <View style={styles.grid}>
        {INSTITUTIONAL_CARDS.map((card) => (
          <View key={card.id} style={{ width: cardWidth as any }}>
            <MSGIGlassCard
              variant="strong"
              style={styles.gridCard}
              onPress={() => router.push(card.route as any)}
            >
              <View style={styles.cardTopRow}>
                <View style={styles.iconCircle}>
                  <Text style={styles.iconText}>{card.icon}</Text>
                </View>
                <StatusBadge label={card.badge} tone="navy" />
              </View>
              <Text style={styles.cardTitle}>{card.title}</Text>
              <Text style={styles.cardSub}>{card.subtitle}</Text>
              <Text style={styles.openLink}>Open Portal →</Text>
            </MSGIGlassCard>
          </View>
        ))}
      </View>

      {/* 3. Aligned Two-Column Feed: Official Circulars + Research Highlights */}
      <View style={isTwoCol ? styles.twoColSection : styles.oneColSection}>
        <View style={isTwoCol ? { flex: 1.2 } : undefined}>
          <View style={styles.sectionHeaderRow}>
            <Text style={styles.sectionHeading}>Latest Campus Circulars</Text>
            <TouchableOpacity onPress={() => router.push('/institutional/announcements' as any)}>
              <Text style={styles.viewAllLink}>View All →</Text>
            </TouchableOpacity>
          </View>
          <View style={{ gap: 10 }}>
            {DEMO_CIRCULARS.map((c) => {
              const ack = Boolean(acknowledged[c.id]);
              return (
                <MSGIGlassCard key={c.id} variant="strong" style={styles.feedCard}>
                  <View style={styles.feedMetaRow}>
                    <StatusBadge label={c.tag} tone="gold" />
                    <Text style={styles.dateText}>{c.date}</Text>
                  </View>
                  <Text style={styles.feedTitle}>{c.title}</Text>
                  <Text style={styles.feedBody}>{c.summary}</Text>
                  <TouchableOpacity
                    style={[styles.ackBtn, ack && styles.ackBtnDone]}
                    onPress={() => setAcknowledged((prev) => ({ ...prev, [c.id]: !prev[c.id] }))}
                  >
                    <Text style={[styles.ackBtnText, ack && { color: '#15803D' }]}>
                      {ack ? '✓ Acknowledged' : 'Mark as Read'}
                    </Text>
                  </TouchableOpacity>
                </MSGIGlassCard>
              );
            })}
          </View>
        </View>

        <View style={isTwoCol ? { flex: 1 } : undefined}>
          <View style={styles.sectionHeaderRow}>
            <Text style={styles.sectionHeading}>Faculty–Alumni Research</Text>
            <TouchableOpacity onPress={() => router.push('/institutional/research-collaboration' as any)}>
              <Text style={styles.viewAllLink}>Explore Labs →</Text>
            </TouchableOpacity>
          </View>
          <View style={{ gap: 10 }}>
            {DEMO_RESEARCH_HIGHLIGHTS.map((r) => (
              <MSGIGlassCard key={r.id} variant="strong" style={styles.feedCard}>
                <View style={styles.feedMetaRow}>
                  <StatusBadge label={r.dept} tone="navy" />
                  <StatusBadge label={r.status} tone="success" />
                </View>
                <Text style={styles.feedTitle}>{r.title}</Text>
                <Text style={styles.feedBody}>Leads: {r.lead}</Text>
              </MSGIGlassCard>
            ))}

            {/* MSEC Campus Hero Card */}
            <MSGIGlassCard variant="strong" style={styles.campusBanner}>
              <Image source={CAMPUS_IMAGE} style={styles.campusImage} resizeMode="cover" />
              <View style={styles.campusOverlay}>
                <Text style={styles.campusTitle}>Meenakshi Sundararajan Engineering College</Text>
                <Text style={styles.campusSub}>
                  Kodambakkam, Chennai • Connecting Students, Alumni, Faculty & Leadership
                </Text>
              </View>
            </MSGIGlassCard>
          </View>
        </View>
      </View>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  kpiRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 12,
    marginBottom: Spacing.md,
  },
  kpiCard: {
    padding: 14,
    marginBottom: 0,
    gap: 3,
  },
  kpiTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  kpiIcon: { fontSize: 20 },
  kpiValue: {
    ...Typography.presets.displayHeading,
    fontSize: 22,
    color: Colors.primaryDark,
  },
  kpiLabel: {
    ...Typography.presets.label,
    fontSize: 13,
    color: Colors.primary,
    marginTop: 4,
  },
  kpiSub: {
    fontSize: 11.5,
    color: Colors.textSecondary,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  sectionHeading: {
    ...Typography.presets.displayHeading,
    fontSize: 17,
    color: Colors.primaryDark,
    marginBottom: 10,
  },
  viewAllLink: {
    fontSize: 12.5,
    fontWeight: '700',
    color: Colors.primary,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: 12,
    marginBottom: 20,
  },
  gridCard: {
    padding: 16,
    marginBottom: 0,
    gap: 8,
    minHeight: 166,
    justifyContent: 'space-between',
  },
  cardTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  iconCircle: {
    width: 42,
    height: 42,
    borderRadius: 12,
    backgroundColor: '#FEF3C7',
    alignItems: 'center',
    justifyContent: 'center',
  },
  iconText: { fontSize: 20 },
  cardTitle: {
    ...Typography.presets.displayHeading,
    fontSize: 16,
    color: Colors.primaryDark,
  },
  cardSub: {
    fontSize: 12.5,
    lineHeight: 18,
    color: Colors.textSecondary,
  },
  openLink: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.accentDark,
    marginTop: 2,
  },
  twoColSection: {
    flexDirection: 'row',
    gap: 16,
    alignItems: 'flex-start',
  },
  oneColSection: {
    gap: 16,
  },
  feedCard: {
    padding: 14,
    marginBottom: 0,
    gap: 6,
  },
  feedMetaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
    flexWrap: 'wrap',
  },
  dateText: {
    fontSize: 11,
    fontWeight: '600',
    color: Colors.textMuted,
  },
  feedTitle: {
    ...Typography.presets.label,
    fontSize: 14,
    color: Colors.primaryDark,
  },
  feedBody: {
    fontSize: 12.5,
    lineHeight: 18,
    color: Colors.textSecondary,
  },
  ackBtn: {
    alignSelf: 'flex-start',
    marginTop: 4,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: BorderRadius.full,
    borderWidth: 1,
    borderColor: Colors.primary,
    backgroundColor: '#FFFFFF',
  },
  ackBtnDone: {
    borderColor: '#15803D',
    backgroundColor: '#F0FDF4',
  },
  ackBtnText: {
    fontSize: 11.5,
    fontWeight: '700',
    color: Colors.primary,
  },
  campusBanner: {
    overflow: 'hidden',
    padding: 0,
    marginBottom: 0,
  },
  campusImage: {
    width: '100%',
    height: 140,
  },
  campusOverlay: {
    padding: 14,
    backgroundColor: Colors.primaryDark,
  },
  campusTitle: {
    ...Typography.presets.displayHeading,
    fontSize: 15,
    color: '#FFFFFF',
  },
  campusSub: {
    fontSize: 11.5,
    color: Colors.accentLight,
    marginTop: 3,
  },
});
