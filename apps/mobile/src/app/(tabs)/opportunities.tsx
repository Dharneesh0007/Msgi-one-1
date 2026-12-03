/**
 * MSGI One — CareerBridge Opportunities Screen
 * Connects to live backend API: GET /api/v1/jobs, POST /api/v1/jobs/{id}/applications
 * Features: Job listings, skill-overlap analysis, alumni referral indicators, and application submission.
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  TextInput,
  RefreshControl,
} from 'react-native';
import { api } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { JobOpportunity, JobApplication } from '../../types/business';
import { Colors, Typography, Spacing, BorderRadius, Layout } from '../../constants/theme';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';
import { GlassTabs } from '../../components/ui/GlassTabs';

export default function OpportunitiesScreen() {
  const { user, activeRole } = useAuth();
  const canPostJobs = activeRole === 'alumni' || activeRole === 'admin' || user?.roles?.includes('alumni') || user?.roles?.includes('admin');
  const [activeTab, setActiveTab] = useState<'jobs' | 'internships' | 'referrals'>('jobs');
  const [showMyApps, setShowMyApps] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [jobs, setJobs] = useState<JobOpportunity[]>([]);
  const [referrals, setReferrals] = useState<any[]>([]);
  const [requestedReferrals, setRequestedReferrals] = useState<Record<string, boolean>>({});
  const [myApplications, setMyApplications] = useState<JobApplication[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [selectedJob, setSelectedJob] = useState<JobOpportunity | null>(null);
  const [coverNote, setCoverNote] = useState('');
  const [isApplying, setIsApplying] = useState(false);
  const [applyMessage, setApplyMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [showPostModal, setShowPostModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newCompany, setNewCompany] = useState('');
  const [newLocation, setNewLocation] = useState('');
  const [newDescription, setNewDescription] = useState('');
  const [newSkills, setNewSkills] = useState('');
  const [isPostingJob, setIsPostingJob] = useState(false);
  const [postError, setPostError] = useState<string | null>(null);

  const fetchJobs = useCallback(async () => {
    try {
      setIsLoading(true);
      if (activeTab === 'referrals') {
        const refRes = await api.listReferrals();
        setReferrals(Array.isArray(refRes) ? refRes : []);
      } else {
        const params: Record<string, any> = {};
        if (activeTab === 'internships') params.opportunity_type = 'internship';
        if (activeTab === 'jobs') params.opportunity_type = 'full_time';

        const res = await api.listJobs(params);
        setJobs(Array.isArray(res) ? res : []);
      }

      const apps = await api.getMyApplications();
      setMyApplications(apps || []);
    } catch (err: any) {
      console.warn('[Opportunities] Failed to fetch jobs:', err.message);
    } finally {
      setIsLoading(false);
      setRefreshing(false);
    }
  }, [activeTab]);

  useEffect(() => {
    Promise.resolve().then(() => fetchJobs());
  }, [fetchJobs]);

  const onRefresh = () => {
    setRefreshing(true);
    fetchJobs();
  };

  const handleApply = async (jobId: string) => {
    setIsApplying(true);
    setApplyMessage(null);
    try {
      await api.applyToJob(jobId, { cover_note: coverNote.trim() || undefined });
      setApplyMessage({
        type: 'success',
        text: 'Application successfully submitted and recorded in your institutional profile.',
      });
      fetchJobs();
    } catch (err: any) {
      setApplyMessage({
        type: 'error',
        text: err.message || 'Failed to submit application.',
      });
    } finally {
      setIsApplying(false);
    }
  };

  const handleCreateJob = async () => {
    if (!newTitle.trim() || !newCompany.trim() || !newLocation.trim() || newDescription.trim().length < 20) {
      setPostError('Please enter title, company, location, and a description (min 20 characters).');
      return;
    }
    setIsPostingJob(true);
    setPostError(null);
    try {
      await api.createJob({
        title: newTitle.trim(),
        company: newCompany.trim(),
        location: newLocation.trim(),
        description: newDescription.trim(),
        opportunity_type: 'full_time',
        workplace_type: 'hybrid',
        required_skills: newSkills.split(',').map((s) => s.trim()).filter(Boolean),
      });
      setShowPostModal(false);
      setNewTitle('');
      setNewCompany('');
      setNewLocation('');
      setNewDescription('');
      setNewSkills('');
      fetchJobs();
    } catch (err: any) {
      setPostError(err.message || 'Failed to publish opportunity.');
    } finally {
      setIsPostingJob(false);
    }
  };

  const appliedJobIds = new Set(myApplications.map((a) => a.job_id));
  const filteredJobs = jobs.filter((j) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      j.title.toLowerCase().includes(q) ||
      j.company.toLowerCase().includes(q) ||
      j.location.toLowerCase().includes(q)
    );
  });

  return (
    <ModulePageLayout
      activeNavId="career"
      title="CareerBridge"
      subtitle="Jobs, internships & alumni referrals"
      icon="💼"
      rightSlot={
        <View style={{ flexDirection: 'row', gap: 6 }}>
          <TouchableOpacity
            style={[styles.filterPill, showMyApps && styles.filterPillActive]}
            onPress={() => setShowMyApps((prev) => !prev)}
          >
            <Text style={[styles.filterText, showMyApps && styles.filterTextActive]}>
              My Apps ({myApplications.length})
            </Text>
          </TouchableOpacity>
          {canPostJobs && (
            <TouchableOpacity
              style={[styles.filterPill, { backgroundColor: '#059669', borderColor: '#059669' }]}
              onPress={() => {
                setPostError(null);
                setShowPostModal(true);
              }}
            >
              <Text style={[styles.filterText, { color: '#FFFFFF', fontWeight: 'bold' }]}>
                + Post
              </Text>
            </TouchableOpacity>
          )}
        </View>
      }
      scrollable={false}
    >
    <View style={styles.container}>
      {/* Glassmorphic Segmented Category Tabs + Search */}
      <View style={styles.filterRow}>
        <View style={{ width: '100%', alignItems: 'center' }}>
          <GlassTabs
            options={[
              { id: 'jobs', label: 'Jobs' },
              { id: 'internships', label: 'Internships' },
              { id: 'referrals', label: 'Referrals' },
            ]}
            selected={activeTab}
            onSelect={(tab) => {
              setShowMyApps(false);
              setActiveTab(tab);
            }}
          />
        </View>
        <TextInput
          style={styles.searchInput}
          placeholder={`Search ${activeTab} by role, company or location...`}
          placeholderTextColor={Colors.textMuted}
          value={searchQuery}
          onChangeText={setSearchQuery}
        />
      </View>

      <ScrollView
        contentContainerStyle={styles.scrollContent}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[Colors.primary]} />}
      >
        {isLoading && !refreshing ? (
          <View style={styles.loadingBox}>
            <ActivityIndicator size="large" color={Colors.primary} />
            <Text style={styles.loadingText}>Loading career opportunities...</Text>
          </View>
        ) : showMyApps ? (
          /* My Applications View */
          myApplications.length === 0 ? (
            <View style={styles.emptyBox}>
              <Text style={styles.emptyIcon}>📄</Text>
              <Text style={styles.emptyTitle}>No Applications Submitted</Text>
              <Text style={styles.emptySubtitle}>Explore open listings and apply with one click.</Text>
            </View>
          ) : (
            myApplications.map((app) => (
              <View key={app.id} style={styles.card}>
                <View style={styles.cardHeader}>
                  <View>
                    <Text style={styles.jobTitle}>{app.job_title}</Text>
                    <Text style={styles.companyName}>{app.company}</Text>
                  </View>
                  <View style={styles.statusBadge}>
                    <Text style={styles.statusText}>{app.status.toUpperCase()}</Text>
                  </View>
                </View>
                <Text style={styles.appliedDate}>
                  Submitted: {new Date(app.submitted_at).toLocaleDateString()}
                </Text>
                {app.cover_note && (
                  <Text style={styles.coverNotePreview}>Note: &ldquo;{app.cover_note}&rdquo;</Text>
                )}
              </View>
            ))
          )
        ) : activeTab === 'referrals' ? (
          referrals
            .filter((r) => {
              const q = searchQuery.trim().toLowerCase();
              if (!q) return true;
              return (
                (r.target_role || '').toLowerCase().includes(q) ||
                (r.company || '').toLowerCase().includes(q) ||
                (r.referrer_name || '').toLowerCase().includes(q) ||
                (r.location || '').toLowerCase().includes(q)
              );
            })
            .map((ref) => {
              const requested = Boolean(requestedReferrals[ref.id]);
              return (
                <View key={ref.id} style={styles.card}>
                  <View style={styles.cardHeader}>
                    <View style={styles.titleArea}>
                      <Text style={styles.jobTitle}>{ref.target_role}</Text>
                      <Text style={styles.companyName}>
                        {ref.company} • Referred by {ref.referrer_name}
                      </Text>
                    </View>
                    <View style={styles.typeBadge}>
                      <Text style={styles.typeText}>{ref.slots_remaining} SLOTS</Text>
                    </View>
                  </View>
                  <Text style={styles.locationText}>
                    📍 {ref.location} • {ref.referrer_title} (Class of {ref.referrer_grad_year})
                    {ref.is_synthetic ? ' • Demo' : ''}
                  </Text>
                  <View style={styles.referralBox}>
                    <Text style={styles.referralText}>🤝 {ref.note}</Text>
                  </View>
                  {Array.isArray(ref.skills_sought) && ref.skills_sought.length > 0 ? (
                    <Text style={[styles.matchSkillsSummary, { marginTop: 8 }]}>
                      Skills Sought: {ref.skills_sought.join(', ')}
                    </Text>
                  ) : null}
                  <View style={styles.cardFooter}>
                    <TouchableOpacity
                      style={[
                        styles.applyButton,
                        requested && { backgroundColor: '#15803D' },
                      ]}
                      onPress={() =>
                        setRequestedReferrals((prev) => ({ ...prev, [ref.id]: true }))
                      }
                    >
                      <Text style={styles.applyButtonText}>
                        {requested ? '✓ Referral Requested' : 'Request Alumni Referral'}
                      </Text>
                    </TouchableOpacity>
                  </View>
                </View>
              );
            })
        ) : filteredJobs.length === 0 ? (
          <View style={styles.emptyBox}>
            <Text style={styles.emptyIcon}>💼</Text>
            <Text style={styles.emptyTitle}>
              {activeTab === 'internships' ? 'No Internships Listed' : 'No Jobs Listed'}
            </Text>
            <Text style={styles.emptySubtitle}>
              Try adjusting your search or switching tabs.
            </Text>
          </View>
        ) : (
          /* Job Opportunities Feed */
          filteredJobs.map((job) => {
            const hasApplied = appliedJobIds.has(job.id);
            return (
              <View key={job.id} style={styles.card}>
                <View style={styles.cardHeader}>
                  <View style={styles.titleArea}>
                    <Text style={styles.jobTitle}>{job.title}</Text>
                    <Text style={styles.companyName}>{job.company}</Text>
                  </View>
                  <View style={styles.typeBadge}>
                    <Text style={styles.typeText}>{job.opportunity_type.replace('_', ' ').toUpperCase()}</Text>
                  </View>
                </View>

                <Text style={styles.locationText}>📍 {job.location}</Text>

                {/* Skill Overlap Analysis */}
                {job.skill_overlap && (
                  <View style={styles.skillMatchContainer}>
                    <View style={styles.matchBadge}>
                      <Text style={styles.matchScoreText}>
                        {job.skill_overlap.match_percentage}% Skill Overlap
                      </Text>
                    </View>
                    <Text style={styles.matchSkillsSummary}>
                      Matched: {job.skill_overlap.matched_skills.join(', ') || 'None'}
                    </Text>
                  </View>
                )}

                {/* Alumni Referral Indicator */}
                {job.alumni_referral_available && (
                  <View style={styles.referralBox}>
                    <Text style={styles.referralText}>
                      🤝 {job.alumni_count_at_company} verified alumni work at {job.company}
                    </Text>
                  </View>
                )}

                <View style={styles.cardFooter}>
                  <TouchableOpacity
                    style={styles.detailsButton}
                    onPress={() => {
                      setSelectedJob(job);
                      setCoverNote('');
                      setApplyMessage(null);
                    }}
                  >
                    <Text style={styles.detailsButtonText}>View Details</Text>
                  </TouchableOpacity>

                  {hasApplied ? (
                    <View style={styles.appliedPill}>
                      <Text style={styles.appliedPillText}>✓ Applied</Text>
                    </View>
                  ) : (
                    <TouchableOpacity
                      style={styles.applyButton}
                      onPress={() => {
                        setSelectedJob(job);
                        setCoverNote('');
                        setApplyMessage(null);
                      }}
                    >
                      <Text style={styles.applyButtonText}>Apply Now</Text>
                    </TouchableOpacity>
                  )}
                </View>
              </View>
            );
          })
        )}
      </ScrollView>

      {/* Application & Details Modal Sheet */}
      {selectedJob && (
        <View style={styles.modalOverlay}>
          <ScrollView contentContainerStyle={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>{selectedJob.title}</Text>
              <TouchableOpacity onPress={() => setSelectedJob(null)}>
                <Text style={styles.modalCloseText}>✕</Text>
              </TouchableOpacity>
            </View>

            <Text style={styles.modalCompany}>{selectedJob.company} • {selectedJob.location}</Text>

            <View style={styles.modalSection}>
              <Text style={styles.modalSectionTitle}>Role Overview</Text>
              <Text style={styles.modalDescription}>{selectedJob.description}</Text>
            </View>

            <View style={styles.modalSection}>
              <Text style={styles.modalSectionTitle}>Required Skills</Text>
              <View style={styles.skillsRow}>
                {selectedJob.required_skills.map((skill) => (
                  <View key={skill} style={styles.skillBadge}>
                    <Text style={styles.skillText}>{skill}</Text>
                  </View>
                ))}
              </View>
            </View>

            {applyMessage && (
              <View style={[styles.messageBanner, applyMessage.type === 'error' ? styles.errorBanner : styles.successBanner]}>
                <Text style={[styles.messageText, applyMessage.type === 'error' ? styles.errorText : styles.successText]}>
                  {applyMessage.text}
                </Text>
              </View>
            )}

            {!appliedJobIds.has(selectedJob.id) && !applyMessage?.text.includes('successfully') ? (
              <View style={styles.applicationSection}>
                <Text style={styles.modalSectionTitle}>Submit Application</Text>
                <TextInput
                  style={styles.coverNoteInput}
                  placeholder="Optional cover note or reason for application..."
                  placeholderTextColor={Colors.textMuted}
                  value={coverNote}
                  onChangeText={setCoverNote}
                  multiline
                  numberOfLines={3}
                />
                <TouchableOpacity
                  style={[styles.confirmApplyButton, isApplying && styles.buttonDisabled]}
                  onPress={() => handleApply(selectedJob.id)}
                  disabled={isApplying}
                >
                  {isApplying ? (
                    <ActivityIndicator color="#FFFFFF" />
                  ) : (
                    <Text style={styles.confirmApplyButtonText}>Confirm & Submit Application</Text>
                  )}
                </TouchableOpacity>
              </View>
            ) : (
              <View style={styles.appliedConfirmationBox}>
                <Text style={styles.appliedConfirmationText}>✓ You have applied for this position</Text>
              </View>
            )}

            <TouchableOpacity style={styles.modalCloseBtn} onPress={() => setSelectedJob(null)}>
              <Text style={styles.modalCloseBtnText}>Close</Text>
            </TouchableOpacity>
          </ScrollView>
        </View>
      )}

      {/* Recruiter / Admin Post Opportunity Modal */}
      {showPostModal && (
        <View style={styles.modalOverlay}>
          <ScrollView contentContainerStyle={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Post New Opportunity</Text>
              <TouchableOpacity onPress={() => setShowPostModal(false)}>
                <Text style={styles.modalCloseText}>✕</Text>
              </TouchableOpacity>
            </View>

            {postError && (
              <View style={[styles.messageBanner, styles.errorBanner]}>
                <Text style={[styles.messageText, styles.errorText]}>{postError}</Text>
              </View>
            )}

            <Text style={styles.modalSectionTitle}>Job Title *</Text>
            <TextInput
              style={styles.coverNoteInput}
              placeholder="e.g. Senior AI Platform Engineer"
              value={newTitle}
              onChangeText={setNewTitle}
            />

            <Text style={styles.modalSectionTitle}>Company *</Text>
            <TextInput
              style={styles.coverNoteInput}
              placeholder="e.g. TechCorp India"
              value={newCompany}
              onChangeText={setNewCompany}
            />

            <Text style={styles.modalSectionTitle}>Location *</Text>
            <TextInput
              style={styles.coverNoteInput}
              placeholder="e.g. Bengaluru, India"
              value={newLocation}
              onChangeText={setNewLocation}
            />

            <Text style={styles.modalSectionTitle}>Required Skills (comma-separated)</Text>
            <TextInput
              style={styles.coverNoteInput}
              placeholder="e.g. Python, FastAPI, PostgreSQL"
              value={newSkills}
              onChangeText={setNewSkills}
            />

            <Text style={styles.modalSectionTitle}>Description (min 20 chars) *</Text>
            <TextInput
              style={styles.coverNoteInput}
              placeholder="Describe responsibilities and qualifications..."
              value={newDescription}
              onChangeText={setNewDescription}
              multiline
              numberOfLines={4}
            />

            <TouchableOpacity
              style={[styles.confirmApplyButton, isPostingJob && styles.buttonDisabled]}
              onPress={handleCreateJob}
              disabled={isPostingJob}
            >
              {isPostingJob ? (
                <ActivityIndicator color="#FFFFFF" />
              ) : (
                <Text style={styles.confirmApplyButtonText}>Publish Opportunity</Text>
              )}
            </TouchableOpacity>

            <TouchableOpacity style={styles.modalCloseBtn} onPress={() => setShowPostModal(false)}>
              <Text style={styles.modalCloseBtnText}>Cancel</Text>
            </TouchableOpacity>
          </ScrollView>
        </View>
      )}
    </View>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  filterRow: {
    backgroundColor: 'rgba(255, 255, 255, 0.85)',
    padding: Spacing.md,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
    gap: Spacing.sm,
  },
  searchInput: {
    ...Typography.presets.body,
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.full,
    paddingHorizontal: Spacing.md,
    paddingVertical: 10,
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
  },
  filterPill: {
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
    borderRadius: BorderRadius.full,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.background,
  },
  filterPillActive: {
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
  },
  filterText: {
    fontSize: 11,
    fontWeight: '500',
    color: Colors.textSecondary,
  },
  filterTextActive: {
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  scrollContent: {
    padding: Spacing.md,
    paddingBottom: Spacing.xxl,
    width: '100%',
    maxWidth: Layout.maxContentWidth,
    alignSelf: 'center',
  },
  loadingBox: {
    paddingVertical: Spacing.xl,
    alignItems: 'center',
  },
  loadingText: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: Spacing.sm,
  },
  emptyBox: {
    alignItems: 'center',
    paddingVertical: Spacing.xxl,
  },
  emptyIcon: {
    fontSize: 40,
    marginBottom: Spacing.sm,
  },
  emptyTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.md,
    lineHeight: 24,
    color: Colors.primary,
  },
  emptySubtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  card: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.border,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.05,
    shadowRadius: 3,
    elevation: 2,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  titleArea: {
    flex: 1,
    marginRight: Spacing.sm,
  },
  jobTitle: {
    fontSize: Typography.fontSize.md,
    fontWeight: 'bold',
    color: Colors.text,
  },
  companyName: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  typeBadge: {
    backgroundColor: '#EFF6FF',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 2,
    borderRadius: BorderRadius.sm,
  },
  typeText: {
    fontSize: 10,
    fontWeight: 'bold',
    color: Colors.primaryLight,
  },
  locationText: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textMuted,
    marginTop: 4,
  },
  skillMatchContainer: {
    marginTop: Spacing.sm,
    backgroundColor: '#F8FAFC',
    borderRadius: BorderRadius.sm,
    padding: Spacing.sm,
    borderWidth: 1,
    borderColor: Colors.borderLight,
  },
  matchBadge: {
    alignSelf: 'flex-start',
    backgroundColor: '#DCFCE7',
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: BorderRadius.sm,
    marginBottom: 4,
  },
  matchScoreText: {
    fontSize: 10,
    fontWeight: 'bold',
    color: '#15803D',
  },
  matchSkillsSummary: {
    fontSize: 11,
    color: Colors.textSecondary,
  },
  referralBox: {
    backgroundColor: '#FFFBEB',
    borderRadius: BorderRadius.sm,
    padding: Spacing.xs,
    marginTop: Spacing.xs,
    borderLeftWidth: 3,
    borderLeftColor: Colors.accent,
  },
  referralText: {
    fontSize: 11,
    color: '#92400E',
    fontWeight: '500',
  },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: Spacing.md,
    borderTopWidth: 1,
    borderTopColor: Colors.borderLight,
    paddingTop: Spacing.sm,
  },
  detailsButton: {
    paddingVertical: 6,
    paddingHorizontal: Spacing.sm,
  },
  detailsButtonText: {
    color: Colors.textSecondary,
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
  },
  applyButton: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.sm,
    paddingHorizontal: Spacing.md,
    paddingVertical: 6,
  },
  applyButtonText: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
  },
  appliedPill: {
    backgroundColor: '#DCFCE7',
    borderRadius: BorderRadius.sm,
    paddingHorizontal: Spacing.md,
    paddingVertical: 6,
  },
  appliedPillText: {
    color: '#15803D',
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
  },
  statusBadge: {
    backgroundColor: '#FEF3C7',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 2,
    borderRadius: BorderRadius.sm,
  },
  statusText: {
    fontSize: 10,
    fontWeight: 'bold',
    color: '#92400E',
  },
  appliedDate: {
    fontSize: 11,
    color: Colors.textMuted,
    marginTop: 4,
  },
  coverNotePreview: {
    fontSize: 11,
    color: Colors.textSecondary,
    fontStyle: 'italic',
    marginTop: 4,
  },
  modalOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: Colors.card,
    borderTopLeftRadius: BorderRadius.lg,
    borderTopRightRadius: BorderRadius.lg,
    padding: Spacing.lg,
    maxHeight: '85%',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  modalTitle: {
    fontSize: Typography.fontSize.lg,
    fontWeight: 'bold',
    color: Colors.text,
    flex: 1,
  },
  modalCloseText: {
    fontSize: Typography.fontSize.lg,
    color: Colors.textSecondary,
    padding: Spacing.xs,
  },
  modalCompany: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginTop: 2,
    marginBottom: Spacing.md,
  },
  modalSection: {
    marginBottom: Spacing.md,
  },
  modalSectionTitle: {
    fontSize: Typography.fontSize.sm,
    fontWeight: 'bold',
    color: Colors.text,
    marginBottom: 4,
  },
  modalDescription: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    lineHeight: 18,
  },
  skillsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
  },
  skillBadge: {
    backgroundColor: '#F1F5F9',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 3,
    borderRadius: BorderRadius.sm,
  },
  skillText: {
    fontSize: 11,
    color: Colors.textSecondary,
    fontWeight: '500',
  },
  applicationSection: {
    marginTop: Spacing.sm,
    borderTopWidth: 1,
    borderTopColor: Colors.borderLight,
    paddingTop: Spacing.sm,
  },
  coverNoteInput: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    fontSize: Typography.fontSize.xs,
    color: Colors.text,
    textAlignVertical: 'top',
    marginBottom: Spacing.sm,
  },
  confirmApplyButton: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingVertical: Spacing.sm,
    alignItems: 'center',
  },
  confirmApplyButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
    fontSize: Typography.fontSize.sm,
  },
  buttonDisabled: {
    opacity: 0.6,
  },
  appliedConfirmationBox: {
    backgroundColor: '#DCFCE7',
    padding: Spacing.sm,
    borderRadius: BorderRadius.md,
    alignItems: 'center',
    marginVertical: Spacing.sm,
  },
  appliedConfirmationText: {
    color: '#15803D',
    fontWeight: 'bold',
    fontSize: Typography.fontSize.xs,
  },
  messageBanner: {
    padding: Spacing.sm,
    borderRadius: BorderRadius.sm,
    marginBottom: Spacing.sm,
  },
  errorBanner: {
    backgroundColor: '#FEE2E2',
  },
  successBanner: {
    backgroundColor: '#DCFCE7',
  },
  messageText: {
    fontSize: 11,
    fontWeight: '500',
  },
  errorText: {
    color: Colors.error,
  },
  successText: {
    color: '#15803D',
  },
  modalCloseBtn: {
    marginTop: Spacing.sm,
    alignItems: 'center',
    paddingVertical: Spacing.sm,
  },
  modalCloseBtnText: {
    color: Colors.textSecondary,
    fontSize: Typography.fontSize.xs,
  },
});
