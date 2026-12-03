/**
 * MSGI One — Home Dashboard Screen
 * Displays Home summary, real database metrics, MSEC campus hero, AI preview,
 * Progress panel, Activity Feed, Recommended shortcuts, and MentorMatch preview.
 * All 12 modules open as independent pages via Expo Router.
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  ActivityIndicator,
  Modal,
  useWindowDimensions,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../lib/api';
import { useRealtimeNotifications } from '../../hooks/useRealtimeNotifications';
import {
  MentorProfile,
  EventItem,
  RegionalLocation,
  NotificationRecord,
} from '../../types/business';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { SidebarNav } from '../../components/dashboard/SidebarNav';
import { DashboardHeader } from '../../components/dashboard/DashboardHeader';
import { ThreeAmbientBackdrop } from '../../components/three/ThreeAmbientBackdrop';
import {
  StatCard,
  FeatureBannerCard,
  AiAssistantCard,
  ProgressPanel,
  ActivityFeed,
  RecommendationGrid,
} from '../../components/dashboard/DashboardWidgets';
import { navigateToSidebarModule } from '../../lib/navigation';

export default function DashboardScreen() {
  const router = useRouter();
  const { user, activeRole: primaryRole, isAuthenticated, refreshProfile } = useAuth();
  useRealtimeNotifications(user?.id);
  const { width } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const isDesktop = width >= 960;
  const isWideTwoCol = width >= 1120;

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [headerSearch, setHeaderSearch] = useState('');
  const [refreshing, setRefreshing] = useState(false);
  const [loadingData, setLoadingData] = useState(true);

  const [alumniTotal, setAlumniTotal] = useState<number>(0);
  const [studentsTotal, setStudentsTotal] = useState<number>(0);
  const [studentsPreview, setStudentsPreview] = useState<any[]>([]);
  const [jobsCount, setJobsCount] = useState<number>(0);
  const [mentors, setMentors] = useState<MentorProfile[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [locations, setLocations] = useState<RegionalLocation[]>([]);
  const [mentorRequests, setMentorRequests] = useState<any[]>([]);
  const [enrollmentsCount, setEnrollmentsCount] = useState<number>(0);
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [unreadNotifCount, setUnreadNotifCount] = useState<number>(0);
  const [adminSummary, setAdminSummary] = useState<any | null>(null);
  const [adminVerifications, setAdminVerifications] = useState<any[]>([]);

  const loadDashboardData = useCallback(async () => {
    if (!isAuthenticated) {
      setLoadingData(false);
      setRefreshing(false);
      return;
    }
    const canSeeStudents = primaryRole === 'alumni' || primaryRole === 'admin';
    const isAdmin = primaryRole === 'admin';
    try {
      setLoadingData(true);
      const settledResults = await Promise.allSettled([
        api.searchAlumni({ limit: 1, verified_only: true }),
        canSeeStudents ? api.listMsecStudents({ limit: 20 }) : Promise.resolve(null),
        api.listJobs(),
        api.listMentors({ student_goal: 'AI Engineer' }),
        api.getMyMentorRequests(),
        api.listEvents(),
        api.getGlobalLocations(),
        api.getMyLearning(),
        api.getNotifications(),
        api.getUnreadNotificationCount(),
        isAdmin ? api.getAdminSummary() : Promise.resolve(null),
        isAdmin ? api.getPendingVerifications() : Promise.resolve([]),
      ]);

      const [
        alumniRes,
        studentsRes,
        jobsRes,
        mentorRes,
        myMentorReqRes,
        eventRes,
        locRes,
        myLearnRes,
        notifRes,
        unreadRes,
        adminSummaryRes,
        adminVerifRes,
      ] = settledResults;

      if (alumniRes.status === 'fulfilled') setAlumniTotal(alumniRes.value?.total ?? 0);
      if (studentsRes.status === 'fulfilled' && studentsRes.value) {
        setStudentsTotal(studentsRes.value?.total ?? (studentsRes.value?.items?.length || 0));
        setStudentsPreview(studentsRes.value?.items || []);
      } else {
        setStudentsTotal(0);
        setStudentsPreview([]);
      }
      if (jobsRes.status === 'fulfilled') setJobsCount(Array.isArray(jobsRes.value) ? jobsRes.value.length : 0);
      if (mentorRes.status === 'fulfilled') setMentors(mentorRes.value || []);
      if (myMentorReqRes.status === 'fulfilled') setMentorRequests(myMentorReqRes.value || []);
      if (eventRes.status === 'fulfilled') setEvents(eventRes.value || []);
      if (locRes.status === 'fulfilled') setLocations(locRes.value || []);
      if (myLearnRes.status === 'fulfilled') setEnrollmentsCount(Array.isArray(myLearnRes.value) ? myLearnRes.value.length : 0);
      if (notifRes.status === 'fulfilled') setNotifications(notifRes.value || []);
      if (unreadRes.status === 'fulfilled') setUnreadNotifCount(unreadRes.value?.unread_count || 0);
      if (adminSummaryRes.status === 'fulfilled' && adminSummaryRes.value) setAdminSummary(adminSummaryRes.value);
      if (adminVerifRes.status === 'fulfilled' && Array.isArray(adminVerifRes.value)) {
        setAdminVerifications(adminVerifRes.value);
      }
    } catch (err: any) {
      console.warn('[Dashboard] Data load error:', err.message);
    } finally {
      setLoadingData(false);
      setRefreshing(false);
    }
  }, [isAuthenticated, primaryRole]);

  useEffect(() => {
    Promise.resolve().then(() => loadDashboardData());
  }, [loadDashboardData]);

  const onRefresh = async () => {
    setRefreshing(true);
    await refreshProfile();
    await loadDashboardData();
  };

  const displayName = user?.first_name
    ? `${user.first_name} ${user.last_name || ''}`.trim()
    : 'Institutional Member';
  const firstName = user?.first_name || 'Member';
  const roleLabel = primaryRole ? primaryRole.charAt(0).toUpperCase() + primaryRole.slice(1) : 'Member';

  const distinctCountries = new Set(locations.map((l) => l.country).filter(Boolean)).size;
  const isAlumniView = primaryRole === 'alumni';
  const isAdminView = primaryRole === 'admin';

  const progressSteps = isAdminView
    ? [
        {
          id: 'verify',
          label: 'Review Verifications',
          done: adminVerifications.filter((v) => v.status === 'pending').length === 0,
          onPress: () => router.push('/(tabs)/admin-governance' as any),
        },
        {
          id: 'roles',
          label: 'Audit User Roles',
          done: true,
          onPress: () => router.push('/(tabs)/admin-governance' as any),
        },
        {
          id: 'analytics',
          label: 'Inspect Analytics',
          done: Boolean(adminSummary),
          onPress: () => router.push('/(tabs)/admin-governance' as any),
        },
        {
          id: 'governance',
          label: 'Check Audit Logs',
          done: true,
          onPress: () => router.push('/(tabs)/admin-governance' as any),
        },
      ]
    : isAlumniView
    ? [
        {
          id: 'profile',
          label: 'Complete Profile',
          done: Boolean(user?.is_profile_complete),
          onPress: () => router.push('/(tabs)/profile'),
        },
        {
          id: 'skills',
          label: 'Add Expertise & Skills',
          done: Boolean(user?.alumni_profile || user?.student_profile),
          onPress: () => router.push('/(tabs)/profile'),
        },
        {
          id: 'mentees',
          label: 'Review Student Mentees',
          done: mentorRequests.length > 0,
          onPress: () => router.push('/(tabs)/mentormatch' as any),
        },
        {
          id: 'referrals',
          label: 'Offer a Job Referral',
          done: jobsCount > 0,
          onPress: () => router.push('/(tabs)/opportunities'),
        },
      ]
    : [
        {
          id: 'profile',
          label: 'Complete Profile',
          done: Boolean(user?.is_profile_complete),
          onPress: () => router.push('/(tabs)/profile'),
        },
        {
          id: 'skills',
          label: 'Add Skills',
          done: Boolean(user?.student_profile || user?.alumni_profile || enrollmentsCount > 0),
          onPress: () => router.push('/(tabs)/profile'),
        },
        {
          id: 'goal',
          label: 'Set Career Goal',
          done: mentorRequests.length > 0,
          onPress: () => router.push('/(tabs)/ai'),
        },
        {
          id: 'mentor',
          label: 'Find a Mentor',
          done: mentorRequests.some((r) => r.status === 'accepted'),
          onPress: () => router.push('/(tabs)/mentormatch' as any),
        },
      ];
  const completedCount = progressSteps.filter((s) => s.done).length;
  const progressPercent = Math.round((completedCount / progressSteps.length) * 100);

  const feedItems =
    notifications.length > 0
      ? notifications.slice(0, 3).map((n) => ({
          id: n.id,
          icon: n.is_read ? '📌' : '🔔',
          title: n.title,
          time: new Date(n.created_at).toLocaleDateString(),
          onPress: () => router.push('/(tabs)/institutional-connect' as any),
        }))
      : [
          {
            id: 'feed-1',
            icon: '💼',
            title: `${jobsCount} active opportunities in CareerBridge`,
            time: 'CareerBridge',
            onPress: () => router.push('/(tabs)/opportunities'),
          },
          {
            id: 'feed-2',
            icon: '📅',
            title: events[0]?.title
              ? `${events[0].title} — Registrations Open`
              : `${events.length} upcoming institutional events`,
            time: 'Events',
            onPress: () => router.push('/(tabs)/events' as any),
          },
          {
            id: 'feed-3',
            icon: '🎓',
            title: `${mentors.length} verified mentors accepting requests`,
            time: 'MentorMatch',
            onPress: () => router.push('/(tabs)/mentormatch' as any),
          },
        ];

  const recommendationItems = isAdminView
    ? [
        {
          id: 'rec-verify',
          icon: '🛡️',
          title: 'Admin Governance',
          subtitle: 'Verifications, roles & audit logs',
          tintBg: '#DBEAFE',
          onPress: () => router.push('/(tabs)/admin-governance' as any),
        },
        {
          id: 'rec-network',
          icon: '👥',
          title: 'Directory & Queue',
          subtitle: 'Manage students, alumni & approvals',
          tintBg: '#EFF6FF',
          onPress: () => router.push('/(tabs)/network'),
        },
        {
          id: 'rec-inst',
          icon: '🏛️',
          title: 'Announcements',
          subtitle: 'Institutional notices & departments',
          tintBg: '#FEF3C7',
          onPress: () => router.push('/(tabs)/institutional-connect' as any),
        },
        {
          id: 'rec-comm',
          icon: '🤝',
          title: 'Community Moderation',
          subtitle: 'Review community reports & groups',
          tintBg: '#DCFCE7',
          onPress: () => router.push('/(tabs)/communities' as any),
        },
        {
          id: 'rec-events',
          icon: '📅',
          title: 'Events Admin',
          subtitle: 'Institutional talks & reunions',
          tintBg: '#F3E8FF',
          onPress: () => router.push('/(tabs)/events' as any),
        },
      ]
    : isAlumniView
    ? [
        {
          id: 'rec-mentor',
          icon: '🎓',
          title: 'Guide MSEC Students',
          subtitle: 'Review student mentorship requests',
          tintBg: '#FEF3C7',
          onPress: () => router.push('/(tabs)/mentormatch' as any),
        },
        {
          id: 'rec-jobs',
          icon: '💼',
          title: 'Offer Job Referrals',
          subtitle: 'Post roles & refer MSEC talent',
          tintBg: '#DCFCE7',
          onPress: () => router.push('/(tabs)/opportunities'),
        },
        {
          id: 'rec-students',
          icon: '👥',
          title: 'Student Directory',
          subtitle: 'Browse MSEC students & skills',
          tintBg: '#EFF6FF',
          onPress: () => router.push('/(tabs)/network'),
        },
        {
          id: 'rec-events',
          icon: '📅',
          title: 'Campus & Alumni Talks',
          subtitle: events[0]?.title || 'Host talks, workshops & meetups',
          tintBg: '#F3E8FF',
          onPress: () => router.push('/(tabs)/events' as any),
        },
        {
          id: 'rec-impact',
          icon: '🌱',
          title: 'Social Impact & Giving',
          subtitle: 'Scholarships, drives & mentorship',
          tintBg: '#DCFCE7',
          onPress: () => router.push('/(tabs)/social-impact' as any),
        },
      ]
    : [
        {
          id: 'rec-mentor',
          icon: '🎓',
          title: 'Find a Mentor',
          subtitle: 'Guidance from verified alumni',
          tintBg: '#FEF3C7',
          onPress: () => router.push('/(tabs)/mentormatch' as any),
        },
        {
          id: 'rec-jobs',
          icon: '💼',
          title: 'Explore Jobs',
          subtitle: 'Roles matched to your skills',
          tintBg: '#DCFCE7',
          onPress: () => router.push('/(tabs)/opportunities'),
        },
        {
          id: 'rec-events',
          icon: '📅',
          title: 'Upcoming Events',
          subtitle: events[0]?.title || 'Meetups, talks & workshops',
          tintBg: '#F3E8FF',
          onPress: () => router.push('/(tabs)/events' as any),
        },
        {
          id: 'rec-learning',
          icon: '📚',
          title: 'Learning Paths',
          subtitle: 'AI, Data Science & career tracks',
          tintBg: '#FEF9C3',
          onPress: () => router.push('/(tabs)/learning-academy' as any),
        },
        {
          id: 'rec-comm',
          icon: '🤝',
          title: 'Join Communities',
          subtitle: 'Tech, Startups & chapters',
          tintBg: '#DCFCE7',
          onPress: () => router.push('/(tabs)/communities' as any),
        },
      ];

  const handleSelectNav = (id: string) => {
    navigateToSidebarModule(router, id);
  };

  return (
    <View style={[styles.shellContainer, !isDesktop && { paddingTop: insets.top }]}>
      {isDesktop && <SidebarNav activeId="home" onSelect={handleSelectNav} />}

      <Modal
        visible={drawerOpen && !isDesktop}
        transparent
        animationType="fade"
        onRequestClose={() => setDrawerOpen(false)}
      >
        <View style={styles.drawerBackdrop}>
          <SidebarNav
            activeId="home"
            onSelect={handleSelectNav}
            onClose={() => setDrawerOpen(false)}
          />
          <TouchableOpacity
            style={styles.drawerScrim}
            activeOpacity={1}
            onPress={() => setDrawerOpen(false)}
          />
        </View>
      </Modal>

      <View style={styles.mainViewport}>
        <ThreeAmbientBackdrop />
        <DashboardHeader
          searchQuery={headerSearch}
          onChangeSearch={setHeaderSearch}
          onSubmitSearch={() => router.push('/(tabs)/network')}
          userName={displayName}
          userSubtitle={roleLabel}
          avatarInitial={user?.first_name ? user.first_name[0].toUpperCase() : 'M'}
          unreadCount={unreadNotifCount}
          showMenuButton={!isDesktop}
          onOpenMenu={() => setDrawerOpen(true)}
          onPressNotifications={() => router.push('/(tabs)/institutional-connect' as any)}
          onPressProfile={() => router.push('/(tabs)/profile')}
        />

        <ScrollView
          style={styles.container}
          contentContainerStyle={styles.scrollContent}
          refreshControl={
            <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[Colors.primary]} />
          }
        >
          <View style={[styles.dashboardGrid, isWideTwoCol && styles.dashboardGridWide]}>
            <View style={styles.primaryColumn}>
              {/* Welcome Area */}
              <View style={styles.welcomeHeader}>
                <Text style={styles.welcomeHeading}>
                  Welcome to MSGI One, {firstName}! 👋
                </Text>
                <Text style={styles.welcomeSubheading}>
                  Your AI-powered gateway to the MSGI community
                </Text>
              </View>

              {/* Summary Stat Cards */}
              {isAdminView ? (
                <View style={styles.statsRow}>
                  <StatCard icon="🎓" value={String(adminSummary?.total_students ?? studentsTotal)} label="Total Students" tintBg="#EFF6FF" />
                  <StatCard icon="👥" value={String(adminSummary?.total_alumni ?? alumniTotal)} label="Total Alumni" tintBg="#EEF2FF" />
                  <StatCard icon="⏳" value={String(adminSummary?.pending_verifications_count ?? adminVerifications.filter((v) => v.status === 'pending').length)} label="Pending Verifications" tintBg="#FEF3C7" />
                  <StatCard icon="🏛️" value={String(adminSummary?.total_users ?? 0)} label="Active Platform Users" tintBg="#DBEAFE" />
                  <StatCard icon="📅" value={String(adminSummary?.events_count ?? events.length)} label="Events" tintBg="#F3E8FF" />
                  <StatCard icon="🛡️" value={String(adminSummary?.moderation_queue_count ?? 0)} label="Moderation Queue" tintBg="#FEE2E2" />
                </View>
              ) : isAlumniView ? (
                <View style={styles.statsRow}>
                  <StatCard icon="🎓" value={String(studentsTotal || studentsPreview.length)} label="MSEC Students" tintBg="#EFF6FF" />
                  <StatCard icon="🤝" value={String(mentorRequests.length)} label="Mentee Requests" tintBg="#DBEAFE" />
                  <StatCard icon="💼" value={String(jobsCount)} label="Active Referrals" tintBg="#FEF3C7" />
                  <StatCard icon="📅" value={String(events.length)} label="Upcoming Events" tintBg="#F3E8FF" />
                </View>
              ) : (
                <View style={styles.statsRow}>
                  <StatCard icon="👥" value={String(alumniTotal)} label="Verified Alumni" tintBg="#EFF6FF" />
                  <StatCard icon="🌐" value={String(distinctCountries)} label="Countries Mapped" tintBg="#EEF2FF" />
                  <StatCard icon="🎓" value={String(mentors.length)} label="Active Mentors" tintBg="#DBEAFE" />
                  <StatCard icon="💼" value={String(jobsCount)} label="Active Jobs" tintBg="#FEF3C7" />
                  <StatCard icon="📅" value={String(events.length)} label="Upcoming Events" tintBg="#F3E8FF" />
                </View>
              )}

              {/* Hero Banner (MSEC Campus) + MSGI AI Assistant Row */}
              <View style={[styles.heroRow, isWideTwoCol && styles.heroRowWide]}>
                <FeatureBannerCard onPressDiscover={() => router.push('/(tabs)/network')} />
                <AiAssistantCard onPressChat={() => router.push('/(tabs)/ai')} />
              </View>

              {/* Recommended for You */}
              <RecommendationGrid items={recommendationItems} />

              {/* Role-Specific Preview: Admin Governance vs MSEC Students (Alumni) vs MentorMatch (Student) */}
              {isAdminView ? (
                <View style={styles.previewSection}>
                  <View style={styles.previewHeader}>
                    <Text style={styles.previewTitle}>Verification Queue</Text>
                    <TouchableOpacity onPress={() => router.push('/(tabs)/admin-governance' as any)}>
                      <Text style={styles.previewLink}>Open Admin Governance →</Text>
                    </TouchableOpacity>
                  </View>

                  {loadingData ? (
                    <ActivityIndicator color={Colors.primary} />
                  ) : adminVerifications.length === 0 ? (
                    <Text style={styles.emptyText}>No pending verification requests.</Text>
                  ) : (
                    adminVerifications.slice(0, 3).map((req: any, idx: number) => (
                      <TouchableOpacity
                        key={req.id || idx}
                        style={styles.mentorPreviewCard}
                        onPress={() => router.push('/(tabs)/admin-governance' as any)}
                        activeOpacity={0.85}
                      >
                        <View style={styles.avatarSmall}>
                          <Text style={styles.avatarSmallText}>{req.user_name?.[0] || 'V'}</Text>
                        </View>
                        <View style={{ flex: 1 }}>
                          <Text style={styles.mentorName}>{req.user_name || req.user_email}</Text>
                          <Text style={styles.mentorHeadline} numberOfLines={1}>
                            Requested role: {req.requested_role} • {req.user_email}
                          </Text>
                        </View>
                        <View style={styles.scoreBadge}>
                          <Text style={styles.scoreText}>{req.status}</Text>
                        </View>
                      </TouchableOpacity>
                    ))
                  )}
                </View>
              ) : isAlumniView ? (
                <View style={styles.previewSection}>
                  <View style={styles.previewHeader}>
                    <Text style={styles.previewTitle}>MSEC Students Seeking Guidance</Text>
                    <TouchableOpacity onPress={() => router.push('/(tabs)/network')}>
                      <Text style={styles.previewLink}>Open Student Directory →</Text>
                    </TouchableOpacity>
                  </View>

                  {loadingData ? (
                    <ActivityIndicator color={Colors.primary} />
                  ) : studentsPreview.length === 0 ? (
                    <Text style={styles.emptyText}>No student profiles available yet.</Text>
                  ) : (
                    studentsPreview.slice(0, 3).map((stu: any, idx: number) => (
                      <TouchableOpacity
                        key={stu.id || idx}
                        style={styles.mentorPreviewCard}
                        onPress={() => router.push('/(tabs)/network')}
                        activeOpacity={0.85}
                      >
                        <View style={styles.avatarSmall}>
                          <Text style={styles.avatarSmallText}>{(stu.full_name || stu.name)?.[0] || 'S'}</Text>
                        </View>
                        <View style={{ flex: 1 }}>
                          <Text style={styles.mentorName}>{stu.full_name || stu.name || 'MSEC Student'}</Text>
                          <Text style={styles.mentorHeadline} numberOfLines={1}>
                            {stu.career_goal || 'Engineering & Career Growth'}
                          </Text>
                          <Text style={styles.mentorMeta}>
                            🎓 {stu.department || 'MSEC'} • {Array.isArray(stu.skills) ? stu.skills.slice(0, 2).join(', ') : 'Student'}
                          </Text>
                        </View>
                        <View style={styles.scoreBadge}>
                          <Text style={styles.scoreText}>{stu.batch ? `Batch ${stu.batch}` : stu.year || 'MSEC'}</Text>
                        </View>
                      </TouchableOpacity>
                    ))
                  )}
                </View>
              ) : (
                <View style={styles.previewSection}>
                  <View style={styles.previewHeader}>
                    <Text style={styles.previewTitle}>MentorMatch Preview</Text>
                    <TouchableOpacity onPress={() => router.push('/(tabs)/mentormatch' as any)}>
                      <Text style={styles.previewLink}>Open MentorMatch →</Text>
                    </TouchableOpacity>
                  </View>

                  {loadingData ? (
                    <ActivityIndicator color={Colors.primary} />
                ) : mentors.length === 0 ? (
                  <Text style={styles.emptyText}>No mentors currently accepting requests.</Text>
                ) : (
                  mentors.slice(0, 2).map((mentor) => (
                    <TouchableOpacity
                      key={mentor.id}
                      style={styles.mentorPreviewCard}
                      onPress={() => router.push('/(tabs)/mentormatch' as any)}
                      activeOpacity={0.85}
                    >
                      <View style={styles.avatarSmall}>
                        <Text style={styles.avatarSmallText}>{mentor.full_name?.[0] || 'M'}</Text>
                      </View>
                      <View style={{ flex: 1 }}>
                        <Text style={styles.mentorName}>{mentor.full_name}</Text>
                        <Text style={styles.mentorHeadline} numberOfLines={1}>
                          {mentor.headline}
                        </Text>
                        <Text style={styles.mentorMeta}>
                          📍 {mentor.country} • {mentor.available_slots} slots open
                        </Text>
                      </View>
                      {mentor.match_score ? (
                        <View style={styles.scoreBadge}>
                          <Text style={styles.scoreText}>{mentor.match_score}%</Text>
                        </View>
                      ) : null}
                    </TouchableOpacity>
                  ))
                )}
              </View>
              )}
            </View>

            {/* Right Progress & Activity Panel */}
            <View style={[styles.rightPanelColumn, isWideTwoCol && styles.rightPanelColumnWide]}>
              <ProgressPanel percent={progressPercent} steps={progressSteps} />
              <ActivityFeed
                items={feedItems}
                onPressViewAll={() => router.push('/(tabs)/institutional-connect' as any)}
              />
            </View>
          </View>
        </ScrollView>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  shellContainer: {
    flex: 1,
    flexDirection: 'row',
    backgroundColor: '#F4F7FB',
  },
  drawerBackdrop: {
    flex: 1,
    flexDirection: 'row',
    backgroundColor: 'rgba(15, 23, 42, 0.5)',
  },
  drawerScrim: {
    flex: 1,
  },
  mainViewport: {
    flex: 1,
    backgroundColor: '#F4F7FB',
  },
  container: {
    flex: 1,
    backgroundColor: '#F4F7FB',
  },
  scrollContent: {
    padding: Spacing.md,
    paddingBottom: Spacing.xxl,
    width: '100%',
    maxWidth: 1240,
    alignSelf: 'center',
  },
  dashboardGrid: {
    gap: Spacing.md,
  },
  dashboardGridWide: {
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  primaryColumn: {
    flex: 1,
    minWidth: 0,
  },
  rightPanelColumn: {
    width: '100%',
    gap: Spacing.md,
  },
  rightPanelColumnWide: {
    width: 300,
    flexShrink: 0,
  },
  welcomeHeader: {
    marginBottom: Spacing.md,
  },
  welcomeHeading: {
    ...Typography.presets.displayHeading,
    fontSize: 26,
    lineHeight: 34,
    color: Colors.primaryDark,
  },
  welcomeSubheading: {
    ...Typography.presets.body,
    fontSize: 14,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  statsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    marginBottom: Spacing.md,
  },
  heroRow: {
    gap: Spacing.md,
    marginBottom: Spacing.sm,
  },
  heroRowWide: {
    flexDirection: 'row',
  },
  previewSection: {
    marginTop: Spacing.sm,
  },
  previewHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.sm,
  },
  previewTitle: {
    ...Typography.presets.displayHeading,
    fontSize: 17,
    color: Colors.primary,
  },
  previewLink: {
    ...Typography.presets.label,
    fontSize: 12.5,
    color: Colors.primary,
  },
  emptyText: {
    ...Typography.presets.secondaryHighlight,
    fontSize: 13,
    color: Colors.textSecondary,
  },
  mentorPreviewCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderRadius: BorderRadius.md,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: Spacing.md,
    marginBottom: Spacing.sm,
    gap: Spacing.md,
  },
  avatarSmall: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarSmallText: {
    color: Colors.accent,
    fontWeight: '700',
    fontSize: 17,
  },
  mentorName: {
    ...Typography.presets.label,
    fontSize: 14.5,
    color: Colors.text,
  },
  mentorHeadline: {
    ...Typography.presets.body,
    fontSize: 12.5,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  mentorMeta: {
    ...Typography.presets.body,
    fontSize: 11.5,
    color: Colors.primary,
    marginTop: 3,
  },
  scoreBadge: {
    backgroundColor: '#DCFCE7',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  scoreText: {
    fontSize: 11.5,
    fontWeight: '700',
    color: '#166534',
  },
});
