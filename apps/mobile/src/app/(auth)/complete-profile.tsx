/**
 * MSGI One — Role-Adaptive Multi-Step Onboarding & Resume Setup
 * Preserves the institutional CampusBackground design while adapting questions
 * to Student, Alumni, Faculty, Recruiter, and Admin roles with save-and-resume
 * and optional Gemini resume generation.
 */

import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Switch,
  useWindowDimensions,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../lib/api';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { CampusBackground } from '../../components/auth/CampusBackground';
import {
  AvatarConfigState,
  DEFAULT_AVATAR_CONFIG,
  MSGIAvatarBuilder,
} from '../../components/avatar/MSGIAvatarBuilder';

const DRAFT_KEY = 'msgi_onboarding_draft_v1';

function splitCsv(raw: string): string[] {
  return raw
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function CompleteProfileScreen() {
  const { user, activeRole, completeProfile, isLoading } = useAuth();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  const isCompactWidth = width < 380;
  const isCompactHeight = height < 760;

  const effectiveRole =
    activeRole && activeRole !== 'guest'
      ? activeRole
      : ((user?.requested_role as string) || 'student');
  const isAdmin = effectiveRole === 'admin';
  const isStudent = effectiveRole === 'student';
  const isAlumni = effectiveRole === 'alumni';
  const totalSteps = isAdmin ? 1 : 3;

  const [step, setStep] = useState(1);
  const [firstName, setFirstName] = useState(user?.first_name || '');
  const [lastName, setLastName] = useState(user?.last_name || '');
  const [institution, setInstitution] = useState('Meenakshi Sundararajan Engineering College');
  const [department, setDepartment] = useState('');
  const [degreeProgram, setDegreeProgram] = useState(isStudent ? 'B.E. Computer Science' : 'B.Tech');
  const [graduationYear, setGraduationYear] = useState(isStudent ? '2026' : '2021');
  const [gpa, setGpa] = useState('');
  const [skillsCsv, setSkillsCsv] = useState('');
  const [languagesCsv, setLanguagesCsv] = useState('');
  const [toolsCsv] = useState('');
  const [interestsCsv, setInterestsCsv] = useState('');
  const [preferredRolesCsv, setPreferredRolesCsv] = useState('');
  const [projectTitle, setProjectTitle] = useState('');
  const [projectDesc, setProjectDesc] = useState('');
  const [currentCompany, setCurrentCompany] = useState('');
  const [currentTitle, setCurrentTitle] = useState('');
  const [industry, setIndustry] = useState('');
  const [certificationsCsv, setCertificationsCsv] = useState('');
  const [achievementsCsv] = useState('');
  const [linkedinUrl, setLinkedinUrl] = useState('');
  const [githubUrl, setGithubUrl] = useState('');
  const [portfolioUrl] = useState('');
  const [mentorshipAvailable, setMentorshipAvailable] = useState(isAlumni);
  const [profileVisibility, setProfileVisibility] = useState<'public' | 'institution_only' | 'private'>('institution_only');
  const [discoverable, setDiscoverable] = useState(true);
  const [avatarConfig, setAvatarConfig] = useState<AvatarConfigState>(DEFAULT_AVATAR_CONFIG);

  const [resumePreview, setResumePreview] = useState<any | null>(null);
  const [generatingResume, setGeneratingResume] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Restore saved draft on web
  useEffect(() => {
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      try {
        const raw = window.localStorage.getItem(DRAFT_KEY);
        if (raw) {
          const d = JSON.parse(raw);
          if (d.firstName && !firstName) setFirstName(d.firstName);
          if (d.lastName && !lastName) setLastName(d.lastName);
          if (d.department) setDepartment(d.department);
          if (d.skillsCsv) setSkillsCsv(d.skillsCsv);
          if (d.interestsCsv) setInterestsCsv(d.interestsCsv);
        }
      } catch {
        // ignore storage errors
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const saveDraft = () => {
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      try {
        window.localStorage.setItem(
          DRAFT_KEY,
          JSON.stringify({ firstName, lastName, department, skillsCsv, interestsCsv })
        );
      } catch {
        // ignore storage errors
      }
    }
  };

  const handleNext = () => {
    if (step === 1 && (!firstName.trim() || !lastName.trim())) {
      setLocalError('First name and last name are required to continue.');
      return;
    }
    setLocalError(null);
    saveDraft();
    setStep((prev) => Math.min(totalSteps, prev + 1));
  };

  const handleGenerateResumePreview = async () => {
    setLocalError(null);
    setGeneratingResume(true);
    try {
      const parsedYear = parseInt(graduationYear, 10);
      const profilePayload = {
        full_name: `${firstName.trim()} ${lastName.trim()}`.trim(),
        email: user?.email,
        institution: institution.trim() || undefined,
        department: department.trim() || undefined,
        degree: degreeProgram.trim() || undefined,
        graduation_year: Number.isFinite(parsedYear) ? parsedYear : undefined,
        gpa: gpa.trim() || undefined,
        technical_skills: splitCsv(skillsCsv),
        programming_languages: splitCsv(languagesCsv),
        tools: splitCsv(toolsCsv),
        preferred_roles: splitCsv(preferredRolesCsv),
        certifications: splitCsv(certificationsCsv),
        achievements: splitCsv(achievementsCsv),
        projects: projectTitle.trim()
          ? [{ title: projectTitle.trim(), description: projectDesc.trim(), technologies: splitCsv(toolsCsv) }]
          : [],
        work_experience:
          currentCompany.trim() && currentTitle.trim()
            ? [{ organization: currentCompany.trim(), role: currentTitle.trim(), duration: 'Current', highlights: [] }]
            : [],
        linkedin_url: linkedinUrl.trim() || undefined,
        github_url: githubUrl.trim() || undefined,
        portfolio_url: portfolioUrl.trim() || undefined,
      };
      const preview = await api.generateResume(profilePayload, 'classic_ats');
      setResumePreview(preview);
    } catch (err: any) {
      setLocalError(err.message || 'Unable to generate resume preview.');
    } finally {
      setGeneratingResume(false);
    }
  };

  const handleFinalize = async (saveGeneratedResume: boolean) => {
    if (!firstName.trim() || !lastName.trim()) {
      setLocalError('First name and last name are required to activate your institutional profile.');
      return;
    }
    setLocalError(null);
    setIsSubmitting(true);
    try {
      const parsedYear = parseInt(graduationYear, 10);
      await completeProfile(firstName.trim(), lastName.trim(), department.trim() || undefined, {
        institution: institution.trim() || undefined,
        degree_program: degreeProgram.trim() || undefined,
        graduation_year: Number.isFinite(parsedYear) ? parsedYear : undefined,
        gpa: gpa.trim() || undefined,
        current_company: currentCompany.trim() || undefined,
        current_title: currentTitle.trim() || undefined,
        industry: industry.trim() || undefined,
        skills: [...splitCsv(skillsCsv), ...splitCsv(languagesCsv)],
        career_interests: splitCsv(interestsCsv),
        preferred_roles: splitCsv(preferredRolesCsv),
        linkedin_url: linkedinUrl.trim() || undefined,
        github_url: githubUrl.trim() || undefined,
        portfolio_url: portfolioUrl.trim() || undefined,
        mentorship_available: isAlumni ? mentorshipAvailable : undefined,
        profile_visibility: profileVisibility,
        discoverable,
      });

      if (!isAdmin) {
        await api.saveMyAvatar(avatarConfig).catch(() => {});
      }

      if (saveGeneratedResume && resumePreview) {
        await api.saveResume({
          title: `${firstName.trim()} Primary Resume`,
          template_id: resumePreview.template_id || 'classic_ats',
          is_primary: true,
          confirm_replace: true,
          input_profile: resumePreview.input_profile,
          content: resumePreview.content,
        });
      }

      if (Platform.OS === 'web' && typeof window !== 'undefined') {
        window.localStorage.removeItem(DRAFT_KEY);
      }
    } catch (err: any) {
      setLocalError(err.message || 'Failed to complete profile. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <CampusBackground>
      <StatusBar style="light" />
      <KeyboardAvoidingView
        style={styles.keyboardContainer}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <ScrollView
          contentContainerStyle={[
            styles.scrollContent,
            {
              paddingTop: Math.max(insets.top + Spacing.md, isCompactHeight ? Spacing.md : Spacing.xl),
              paddingBottom: Math.max(insets.bottom + Spacing.md, Spacing.xxl),
              paddingHorizontal: isCompactWidth ? Spacing.md : Spacing.lg,
            },
          ]}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <View style={styles.responsiveColumn}>
            <View style={styles.pageHeadingWrap}>
              <Text style={styles.pageHeading}>Institutional Onboarding</Text>
            </View>

            <View style={[styles.card, isCompactWidth && styles.cardCompact]}>
              <View style={styles.progressHeader}>
                <View style={styles.stepBadge}>
                  <Text style={styles.stepText}>
                    Step {step} of {totalSteps} • {effectiveRole.toUpperCase()}
                  </Text>
                </View>
                <View style={styles.progressBarBg}>
                  <View style={[styles.progressBarFill, { width: `${(step / totalSteps) * 100}%` }]} />
                </View>
              </View>

              {localError && (
                <View style={styles.errorBanner}>
                  <Text style={styles.errorText}>{localError}</Text>
                </View>
              )}

              {step === 1 && (
                <View>
                  <Text style={styles.title}>Identity & Visibility</Text>
                  <Text style={styles.subtitle}>
                    Provide your verified details and choose how peers can discover you.
                  </Text>

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>First Name *</Text>
                    <TextInput
                      style={styles.input}
                      placeholder="e.g. Ananya"
                      placeholderTextColor={Colors.textMuted}
                      value={firstName}
                      onChangeText={setFirstName}
                      autoCapitalize="words"
                    />
                  </View>

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>Last Name *</Text>
                    <TextInput
                      style={styles.input}
                      placeholder="e.g. Rao"
                      placeholderTextColor={Colors.textMuted}
                      value={lastName}
                      onChangeText={setLastName}
                      autoCapitalize="words"
                    />
                  </View>

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>Institution</Text>
                    <TextInput
                      style={styles.input}
                      value={institution}
                      onChangeText={setInstitution}
                    />
                  </View>

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>Academic Department / Division</Text>
                    <TextInput
                      style={styles.input}
                      placeholder="e.g. Computer Science & Engineering"
                      placeholderTextColor={Colors.textMuted}
                      value={department}
                      onChangeText={setDepartment}
                    />
                  </View>

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>Profile Visibility</Text>
                    <View style={styles.chipRow}>
                      {(['institution_only', 'public', 'private'] as const).map((vis) => (
                        <TouchableOpacity
                          key={vis}
                          style={[styles.chip, profileVisibility === vis && styles.chipActive]}
                          onPress={() => {
                            setProfileVisibility(vis);
                            if (vis === 'private') setDiscoverable(false);
                          }}
                        >
                          <Text style={[styles.chipText, profileVisibility === vis && styles.chipTextActive]}>
                            {vis === 'institution_only' ? 'Institution Only' : vis === 'public' ? 'Public' : 'Private'}
                          </Text>
                        </TouchableOpacity>
                      ))}
                    </View>
                  </View>

                  <View style={styles.switchRow}>
                    <Text style={styles.switchLabel}>Allow peers to discover my profile</Text>
                    <Switch value={discoverable} onValueChange={setDiscoverable} />
                  </View>
                </View>
              )}

              {step === 2 && (
                <View>
                  <Text style={styles.title}>
                    {isStudent
                      ? 'Academic & Career Profile'
                      : isAlumni
                      ? 'Alumni Career Profile'
                      : 'Institutional Administrator Profile'}
                  </Text>
                  <Text style={styles.subtitle}>
                    Used for personalized recommendations and optional resume building. Leave optional fields blank if preferred.
                  </Text>

                  {(isStudent || isAlumni) && (
                    <>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Degree Program</Text>
                        <TextInput style={styles.input} value={degreeProgram} onChangeText={setDegreeProgram} />
                      </View>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>{isStudent ? 'Expected Graduation Year' : 'Graduation Year'}</Text>
                        <TextInput
                          style={styles.input}
                          value={graduationYear}
                          onChangeText={setGraduationYear}
                          keyboardType="numeric"
                        />
                      </View>
                    </>
                  )}

                  {isStudent && (
                    <View style={styles.inputGroup}>
                      <Text style={styles.label}>Academic Performance / CGPA (Optional)</Text>
                      <TextInput
                        style={styles.input}
                        placeholder="e.g. 8.7 / 10"
                        placeholderTextColor={Colors.textMuted}
                        value={gpa}
                        onChangeText={setGpa}
                      />
                    </View>
                  )}

                  {!isStudent && (
                    <>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Current Company / Organization</Text>
                        <TextInput
                          style={styles.input}
                          placeholder="e.g. Rakuten Symphony"
                          placeholderTextColor={Colors.textMuted}
                          value={currentCompany}
                          onChangeText={setCurrentCompany}
                        />
                      </View>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Current Title</Text>
                        <TextInput
                          style={styles.input}
                          placeholder="e.g. Senior Engineer / Assistant Professor"
                          placeholderTextColor={Colors.textMuted}
                          value={currentTitle}
                          onChangeText={setCurrentTitle}
                        />
                      </View>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Industry / Domain</Text>
                        <TextInput
                          style={styles.input}
                          placeholder="e.g. Artificial Intelligence"
                          placeholderTextColor={Colors.textMuted}
                          value={industry}
                          onChangeText={setIndustry}
                        />
                      </View>
                    </>
                  )}

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>Technical Skills (comma-separated)</Text>
                    <TextInput
                      style={styles.input}
                      placeholder="e.g. Machine Learning, FastAPI, System Design"
                      placeholderTextColor={Colors.textMuted}
                      value={skillsCsv}
                      onChangeText={setSkillsCsv}
                    />
                  </View>

                  {isStudent && (
                    <>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Programming Languages & Tools (comma-separated)</Text>
                        <TextInput
                          style={styles.input}
                          placeholder="e.g. Python, TypeScript, Docker"
                          placeholderTextColor={Colors.textMuted}
                          value={languagesCsv}
                          onChangeText={setLanguagesCsv}
                        />
                      </View>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Preferred Roles / Career Interests</Text>
                        <TextInput
                          style={styles.input}
                          placeholder="e.g. AI Engineer, Backend Developer"
                          placeholderTextColor={Colors.textMuted}
                          value={preferredRolesCsv}
                          onChangeText={(t) => {
                            setPreferredRolesCsv(t);
                            setInterestsCsv(t);
                          }}
                        />
                      </View>
                      <View style={styles.inputGroup}>
                        <Text style={styles.label}>Featured Project Title & Summary (Optional)</Text>
                        <TextInput
                          style={[styles.input, { marginBottom: Spacing.xs }]}
                          placeholder="Project title"
                          placeholderTextColor={Colors.textMuted}
                          value={projectTitle}
                          onChangeText={setProjectTitle}
                        />
                        <TextInput
                          style={styles.input}
                          placeholder="Your contribution & outcome"
                          placeholderTextColor={Colors.textMuted}
                          value={projectDesc}
                          onChangeText={setProjectDesc}
                        />
                      </View>
                    </>
                  )}

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>Certifications / Achievements (Optional)</Text>
                    <TextInput
                      style={styles.input}
                      placeholder="Comma-separated certifications"
                      placeholderTextColor={Colors.textMuted}
                      value={certificationsCsv}
                      onChangeText={setCertificationsCsv}
                    />
                  </View>

                  <View style={styles.inputGroup}>
                    <Text style={styles.label}>LinkedIn / GitHub / Portfolio (Optional)</Text>
                    <TextInput
                      style={[styles.input, { marginBottom: Spacing.xs }]}
                      placeholder="https://linkedin.com/in/..."
                      placeholderTextColor={Colors.textMuted}
                      value={linkedinUrl}
                      onChangeText={setLinkedinUrl}
                    />
                    <TextInput
                      style={styles.input}
                      placeholder="https://github.com/..."
                      placeholderTextColor={Colors.textMuted}
                      value={githubUrl}
                      onChangeText={setGithubUrl}
                    />
                  </View>

                  {isAlumni && (
                    <View style={styles.switchRow}>
                      <Text style={styles.switchLabel}>Available for student mentorship</Text>
                      <Switch value={mentorshipAvailable} onValueChange={setMentorshipAvailable} />
                    </View>
                  )}
                </View>
              )}

              {step === 3 && !isAdmin && (
                <View>
                  <Text style={styles.title}>Personalize Avatar & Resume</Text>
                  <Text style={styles.subtitle}>
                    Create your MSGI One avatar and optionally preview your auto-generated ATS resume.
                  </Text>

                  <View style={styles.previewBox}>
                    <MSGIAvatarBuilder value={avatarConfig} onChange={setAvatarConfig} showGlobeToggle />
                  </View>

                  <TouchableOpacity
                    style={styles.secondaryButton}
                    onPress={handleGenerateResumePreview}
                    disabled={generatingResume}
                  >
                    {generatingResume ? (
                      <ActivityIndicator color={Colors.primary} />
                    ) : (
                      <Text style={styles.secondaryButtonText}>
                        {resumePreview ? 'Regenerate Resume Preview' : 'Preview Auto-Generated ATS Resume'}
                      </Text>
                    )}
                  </TouchableOpacity>

                  {resumePreview && (
                    <View style={styles.previewBox}>
                      <Text style={styles.previewScore}>
                        Completeness: {resumePreview.completeness_score}% • Mode: {resumePreview.ai_mode}
                      </Text>
                      <Text style={styles.previewBody}>{resumePreview.content?.professional_summary}</Text>
                      {resumePreview.content?.education_line ? (
                        <Text style={styles.previewMeta}>{resumePreview.content.education_line}</Text>
                      ) : null}
                    </View>
                  )}
                </View>
              )}

              <View style={styles.actionsRow}>
                {step > 1 && (
                  <TouchableOpacity
                    style={styles.backButton}
                    onPress={() => setStep((s) => Math.max(1, s - 1))}
                    disabled={isSubmitting || isLoading}
                  >
                    <Text style={styles.backButtonText}>Back</Text>
                  </TouchableOpacity>
                )}

                {step < totalSteps ? (
                  <TouchableOpacity style={[styles.primaryButton, { flex: 1 }]} onPress={handleNext}>
                    <Text style={styles.primaryButtonText}>Save & Continue</Text>
                  </TouchableOpacity>
                ) : (
                  <View style={{ flex: 1, gap: Spacing.xs }}>
                    {resumePreview && (
                      <TouchableOpacity
                        style={[styles.primaryButton, (isSubmitting || isLoading) && styles.buttonDisabled]}
                        onPress={() => handleFinalize(true)}
                        disabled={isSubmitting || isLoading}
                      >
                        {isSubmitting || isLoading ? (
                          <ActivityIndicator color="#FFFFFF" />
                        ) : (
                          <Text style={styles.primaryButtonText}>Approve Resume & Activate</Text>
                        )}
                      </TouchableOpacity>
                    )}
                    <TouchableOpacity
                      style={[
                        resumePreview ? styles.skipButton : styles.primaryButton,
                        (isSubmitting || isLoading) && styles.buttonDisabled,
                      ]}
                      onPress={() => handleFinalize(false)}
                      disabled={isSubmitting || isLoading}
                    >
                      {isSubmitting || isLoading ? (
                        <ActivityIndicator color={resumePreview ? Colors.primary : '#FFFFFF'} />
                      ) : (
                        <Text style={resumePreview ? styles.skipButtonText : styles.primaryButtonText}>
                          {isStudent || isAlumni ? 'Skip Resume & Activate Profile' : 'Activate Institutional Profile'}
                        </Text>
                      )}
                    </TouchableOpacity>
                  </View>
                )}
              </View>
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </CampusBackground>
  );
}

const styles = StyleSheet.create({
  keyboardContainer: { flex: 1 },
  scrollContent: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  responsiveColumn: {
    width: '100%',
    maxWidth: 560,
  },
  pageHeadingWrap: {
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  pageHeading: {
    fontSize: Typography.fontSize.title, fontWeight: "700",
    color: '#FFFFFF',
    textAlign: 'center',
  },
  card: {
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    padding: Spacing.xl,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 10 },
    shadowOpacity: 0.25,
    shadowRadius: 20,
    elevation: 10,
  },
  cardCompact: {
    padding: Spacing.lg,
  },
  progressHeader: {
    marginBottom: Spacing.md,
    gap: Spacing.xs,
  },
  stepBadge: {
    alignSelf: 'flex-start',
    backgroundColor: '#EBF2FA',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 4,
    borderRadius: BorderRadius.full,
  },
  stepText: {
    fontSize: Typography.fontSize.xs,
    color: Colors.primary,
    fontWeight: '700',
  },
  progressBarBg: {
    height: 6,
    borderRadius: 3,
    backgroundColor: Colors.border,
    overflow: 'hidden',
  },
  progressBarFill: {
    height: '100%',
    backgroundColor: Colors.accent,
  },
  title: {
    fontSize: Typography.fontSize.xl, fontWeight: "700",
    color: Colors.primary,
    marginBottom: Spacing.xs,
  },
  subtitle: {
    fontSize: Typography.fontSize.sm,
    color: Colors.textSecondary,
    marginBottom: Spacing.md,
    lineHeight: 20,
  },
  errorBanner: {
    backgroundColor: '#FEF2F2',
    borderColor: '#FECACA',
    borderWidth: 1,
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.md,
  },
  errorText: {
    fontSize: Typography.fontSize.sm,
    color: '#B91C1C',
    fontWeight: '600',
  },
  inputGroup: {
    marginBottom: Spacing.sm,
  },
  label: {
    fontSize: Typography.fontSize.sm, fontWeight: "600",
    color: Colors.text,
    marginBottom: 4,
  },
  input: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: 10,
    fontSize: Typography.fontSize.md,
    color: Colors.text,
  },
  chipRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: Spacing.xs,
  },
  chip: {
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
    borderRadius: BorderRadius.full,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.background,
  },
  chipActive: {
    backgroundColor: Colors.primary,
    borderColor: Colors.primary,
  },
  chipText: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    fontWeight: '600',
  },
  chipTextActive: {
    color: '#FFFFFF',
  },
  switchRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: Spacing.xs,
    marginBottom: Spacing.sm,
  },
  switchLabel: {
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
    flex: 1,
    paddingRight: Spacing.sm,
  },
  secondaryButton: {
    backgroundColor: '#FEF9E7',
    borderWidth: 1,
    borderColor: Colors.accent,
    borderRadius: BorderRadius.md,
    paddingVertical: Spacing.sm,
    alignItems: 'center',
    marginBottom: Spacing.md,
  },
  secondaryButtonText: {
    fontSize: Typography.fontSize.md, fontWeight: "700",
    color: Colors.primary,
  },
  previewBox: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.md,
  },
  previewScore: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '700',
    color: Colors.primary,
    marginBottom: Spacing.xs,
  },
  previewBody: {
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
    lineHeight: 20,
  },
  previewMeta: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textSecondary,
    marginTop: Spacing.xs,
  },
  actionsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
    marginTop: Spacing.md,
  },
  backButton: {
    paddingHorizontal: Spacing.md,
    paddingVertical: 12,
    borderRadius: BorderRadius.md,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  backButtonText: {
    fontSize: Typography.fontSize.md, fontWeight: "700",
    color: Colors.textSecondary,
  },
  primaryButton: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingVertical: 13,
    alignItems: 'center',
  },
  primaryButtonText: {
    fontSize: Typography.fontSize.md, fontWeight: "700",
    color: '#FFFFFF',
  },
  skipButton: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingVertical: 11,
    alignItems: 'center',
  },
  skipButtonText: {
    fontSize: Typography.fontSize.sm,
    fontWeight: '700',
    color: Colors.primary,
  },
  buttonDisabled: {
    opacity: 0.6,
  },
});
