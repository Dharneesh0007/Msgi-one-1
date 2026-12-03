/**
 * MSGI One — Executive Resume Studio (Embedded in Profile)
 * Collects full user-supplied resume sections (Contact, Summary, Work History,
 * Education, Skills, Certifications, Achievements), generates AI-enhanced ATS
 * resumes, and renders live 3D-elevated Classic ATS & Modern Executive previews.
 */

import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ActivityIndicator,
  Linking,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  useWindowDimensions,
  View,
} from 'react-native';
import { api } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { MSGIGlassCard } from '../ui/MSGIGlassCard';

type TemplateId = 'classic_ats' | 'modern_executive' | 'academic_cv';
type FormSection = 'contact' | 'experience' | 'education' | 'extras';

interface WorkItem {
  role: string;
  organization: string;
  location: string;
  duration: string;
  highlightsText: string;
}

interface EducationItem {
  degree: string;
  institution: string;
  location: string;
  year: string;
}

const TEMPLATE_CARDS: { id: TemplateId; name: string; tag: string; accent: string }[] = [
  { id: 'classic_ats', name: 'Classic ATS', tag: 'Centered + Rules', accent: '#0F172A' },
  { id: 'modern_executive', name: 'Modern Executive', tag: 'Monogram + 2-Col', accent: '#1A365D' },
  { id: 'academic_cv', name: 'Academic CV', tag: 'Research & Grants', accent: '#7C2D12' },
];

const QUICK_SKILLS = ['Python', 'TypeScript', 'React', 'System Design', 'AWS', 'AI / ML', 'Leadership'];

export function ResumeWorkspaceCard() {
  const { user, activeRole } = useAuth();
  const { width } = useWindowDimensions();
  const isWide = width >= 960;

  const [versions, setVersions] = useState<any[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState<TemplateId>('modern_executive');
  const [activeVersion, setActiveVersion] = useState<any | null>(null);
  const [activeTab, setActiveTab] = useState<FormSection>('contact');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // User-supplied resume fields
  const defaultName = `${user?.first_name || ''} ${user?.last_name || ''}`.trim() || 'MSGI Member';
  const defaultDept = user?.student_profile?.department || user?.alumni_profile?.major || 'Computer Science & Engineering';
  const defaultDegree = user?.student_profile?.degree_program || user?.alumni_profile?.degree || 'B.Tech';
  const defaultGradYear = String(
    user?.student_profile?.expected_graduation_year || user?.alumni_profile?.graduation_year || 2024
  );

  const [fullNameInput, setFullNameInput] = useState(defaultName);
  const [targetRoleInput, setTargetRoleInput] = useState(user?.alumni_profile?.current_title || '');
  const [emailInput, setEmailInput] = useState(user?.email || '');
  const [phoneInput, setPhoneInput] = useState('');
  const [locationInput, setLocationInput] = useState('Chennai, India');
  const [linkedinInput, setLinkedinInput] = useState('');
  const [summaryDraft, setSummaryDraft] = useState('');
  const [skillsInput, setSkillsInput] = useState('');

  const [workItems, setWorkItems] = useState<WorkItem[]>(() =>
    user?.alumni_profile?.current_company
      ? [
          {
            role: user.alumni_profile.current_title || 'Software Engineer',
            organization: user.alumni_profile.current_company,
            location: 'Chennai, India',
            duration: 'Present',
            highlightsText:
              'Architected scalable production systems with high reliability.\nCollaborated across engineering and product teams to deliver key milestones.',
          },
        ]
      : [
          {
            role: '',
            organization: '',
            location: '',
            duration: '',
            highlightsText: '',
          },
        ]
  );

  const [educationItems, setEducationItems] = useState<EducationItem[]>([
    {
      degree: `${defaultDegree} in ${defaultDept}`,
      institution: 'Meenakshi Sundararajan Engineering College',
      location: 'Chennai, India',
      year: defaultGradYear,
    },
  ]);

  const [certificationsText, setCertificationsText] = useState('');
  const [achievementsText, setAchievementsText] = useState('');

  const loadResumes = useCallback(async () => {
    try {
      setLoading(true);
      const res = await api.listResumes();
      const vers = res?.versions || [];
      setVersions(vers);
      if (vers.length > 0 && !activeVersion) {
        setActiveVersion(vers[0]);
        setSelectedTemplate((vers[0]?.template_id as TemplateId) || 'modern_executive');
        setSummaryDraft(vers[0]?.content?.professional_summary || '');
      }
    } catch {
      // ignore if offline
    } finally {
      setLoading(false);
    }
  }, [activeVersion]);

  useEffect(() => {
    loadResumes();
  }, [loadResumes]);

  const parsedSkills = useMemo(() => {
    const manual = skillsInput
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const saved = Array.isArray(activeVersion?.content?.skills)
      ? activeVersion.content.skills
      : [];
    return Array.from(new Set([...manual, ...saved]));
  }, [skillsInput, activeVersion]);

  const parsedCerts = useMemo(
    () =>
      certificationsText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean),
    [certificationsText]
  );

  const parsedAchievements = useMemo(
    () =>
      achievementsText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean),
    [achievementsText]
  );

  const liveScore = useMemo(() => {
    if (activeVersion?.completeness_score) return activeVersion.completeness_score;
    let score = 30;
    if (fullNameInput.trim()) score += 10;
    if (emailInput.trim()) score += 8;
    if (phoneInput.trim() || locationInput.trim()) score += 7;
    if (targetRoleInput.trim()) score += 10;
    if (workItems.some((w) => w.role.trim() && w.organization.trim())) score += 15;
    if (educationItems.some((e) => e.degree.trim() && e.institution.trim())) score += 10;
    if (parsedSkills.length >= 3) score += 6;
    if (parsedCerts.length > 0 || parsedAchievements.length > 0) score += 4;
    return Math.min(99, score);
  }, [
    activeVersion,
    fullNameInput,
    emailInput,
    phoneInput,
    locationInput,
    targetRoleInput,
    workItems,
    educationItems,
    parsedSkills,
    parsedCerts,
    parsedAchievements,
  ]);

  if (activeRole === 'admin') {
    return null;
  }

  const toggleQuickSkill = (skill: string) => {
    const list = skillsInput
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    const exists = list.some((s) => s.toLowerCase() === skill.toLowerCase());
    const next = exists
      ? list.filter((s) => s.toLowerCase() !== skill.toLowerCase())
      : [...list, skill];
    setSkillsInput(next.join(', '));
  };

  const updateWork = (idx: number, field: keyof WorkItem, value: string) => {
    setWorkItems((prev) => prev.map((item, i) => (i === idx ? { ...item, [field]: value } : item)));
  };

  const updateEdu = (idx: number, field: keyof EducationItem, value: string) => {
    setEducationItems((prev) => prev.map((item, i) => (i === idx ? { ...item, [field]: value } : item)));
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setStatusMsg(null);
    try {
      const formattedWork = workItems
        .filter((w) => w.role.trim() || w.organization.trim())
        .map((w) => ({
          organization: w.organization.trim() || 'Organization',
          role: w.role.trim() || 'Team Member',
          location: w.location.trim() || undefined,
          duration: w.duration.trim() || 'Present',
          highlights: w.highlightsText
            .split('\n')
            .map((h) => h.trim())
            .filter(Boolean),
        }));

      const preview = await api.generateResume(
        {
          full_name: fullNameInput.trim() || defaultName,
          email: emailInput.trim() || user?.email,
          phone: phoneInput.trim() || undefined,
          location: locationInput.trim() || undefined,
          linkedin_url: linkedinInput.trim() || undefined,
          department: defaultDept,
          degree: educationItems[0]?.degree || defaultDegree,
          graduation_year: Number(educationItems[0]?.year) || Number(defaultGradYear) || undefined,
          target_role: targetRoleInput.trim() || undefined,
          technical_skills: parsedSkills,
          work_experience: formattedWork,
          certifications: parsedCerts,
          achievements: parsedAchievements,
        },
        selectedTemplate
      );

      setActiveVersion({
        id: null,
        title: targetRoleInput.trim() ? `${targetRoleInput.trim()} Variant` : 'Primary Resume',
        template_id: preview.template_id || selectedTemplate,
        completeness_score: preview.completeness_score,
        missing_sections: preview.missing_sections,
        input_profile: preview.input_profile,
        content: preview.content,
        visibility: 'private',
        is_primary: versions.length === 0,
      });
      if (!summaryDraft && preview.content?.professional_summary) {
        setSummaryDraft(preview.content.professional_summary);
      }
      setStatusMsg(`AI Resume generated (${preview.ai_mode} mode • ${preview.completeness_score}% ATS score).`);
    } catch (err: any) {
      setStatusMsg(err.message || 'Failed to generate resume.');
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveVersion = async (asVariant: boolean) => {
    if (!activeVersion) return;
    setSaving(true);
    setStatusMsg(null);
    try {
      const updatedContent = {
        ...activeVersion.content,
        professional_summary: summaryDraft || activeVersion.content?.professional_summary,
      };
      if (activeVersion.id && !asVariant) {
        const updated = await api.updateResume(activeVersion.id, {
          template_id: selectedTemplate,
          content: updatedContent,
        });
        setActiveVersion(updated);
        setStatusMsg('Resume version updated.');
      } else {
        const saved = await api.saveResume({
          title:
            asVariant && targetRoleInput.trim()
              ? `${targetRoleInput.trim()} Resume`
              : activeVersion.title || 'Primary Resume',
          template_id: selectedTemplate,
          target_role: targetRoleInput.trim() || undefined,
          visibility: activeVersion.visibility || 'private',
          is_primary: !asVariant,
          confirm_replace: !asVariant,
          input_profile: activeVersion.input_profile,
          content: updatedContent,
        });
        setActiveVersion(saved);
        setVersions((prev) => [saved, ...prev]);
        setStatusMsg('Resume saved to your verified profile.');
      }
    } catch (err: any) {
      setStatusMsg(err.message || 'Unable to save resume.');
    } finally {
      setSaving(false);
    }
  };

  const handleExportPdf = async () => {
    if (activeVersion?.id) {
      const url = api.getResumePdfUrl(activeVersion.id);
      await Linking.openURL(url);
      return;
    }
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      window.print();
    }
  };

  const initials = (fullNameInput || 'MS')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const contactLine = [emailInput, phoneInput, locationInput, linkedinInput]
    .map((x) => x.trim())
    .filter(Boolean)
    .join('  •  ');

  const previewSummary =
    summaryDraft.trim() ||
    activeVersion?.content?.professional_summary ||
    `${targetRoleInput.trim() || 'Results-driven professional'} with verified credentials from ${
      educationItems[0]?.institution || 'MSEC'
    }${parsedSkills.length > 0 ? `, skilled in ${parsedSkills.slice(0, 5).join(', ')}` : ''}.`;

  const previewWork = workItems.filter((w) => w.role.trim() || w.organization.trim());
  const isClassic = selectedTemplate === 'classic_ats';
  const isModernExec = selectedTemplate === 'modern_executive';

  return (
    <MSGIGlassCard variant="strong" style={styles.studioCard}>
      {/* Studio Header */}
      <View style={styles.headerRow}>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>Executive Resume Studio</Text>
          <Text style={styles.subtitle}>
            Enter your contact, work history, education, skills, certifications & achievements to generate an ATS-ready resume.
          </Text>
        </View>
        <View style={styles.scoreRingPill}>
          <Text style={styles.scorePercent}>{liveScore}%</Text>
          <Text style={styles.scoreSub}>ATS Ready</Text>
        </View>
      </View>

      {statusMsg ? (
        <View style={styles.banner}>
          <Text style={styles.bannerText}>{statusMsg}</Text>
        </View>
      ) : null}

      <View style={isWide ? styles.twoCol : styles.oneCol}>
        {/* Left: Guided User Input Studio */}
        <View style={[styles.controlsCol, isWide && { flex: 1.05 }]}>
          <Text style={styles.sectionLabel}>1. Resume Template</Text>
          <View style={styles.tplRow}>
            {TEMPLATE_CARDS.map((tpl) => {
              const active = selectedTemplate === tpl.id;
              return (
                <TouchableOpacity
                  key={tpl.id}
                  style={[styles.tplCard, active && styles.tplCardActive]}
                  onPress={() => setSelectedTemplate(tpl.id)}
                >
                  <View style={[styles.tplMiniBar, { backgroundColor: tpl.accent }]} />
                  <Text style={[styles.tplName, active && { color: Colors.primary }]} numberOfLines={1}>
                    {tpl.name}
                  </Text>
                  <Text style={styles.tplTag} numberOfLines={1}>
                    {tpl.tag}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>

          {/* Guided Form Section Tabs */}
          <Text style={styles.sectionLabel}>2. Your Resume Details</Text>
          <View style={styles.tabRow}>
            {(
              [
                ['contact', 'Contact & Summary'],
                ['experience', `Work (${previewWork.length})`],
                ['education', `Education (${educationItems.length})`],
                ['extras', 'Skills, Certs & Awards'],
              ] as [FormSection, string][]
            ).map(([id, label]) => {
              const active = activeTab === id;
              return (
                <TouchableOpacity
                  key={id}
                  style={[styles.tabPill, active && styles.tabPillActive]}
                  onPress={() => setActiveTab(id)}
                >
                  <Text style={[styles.tabText, active && { color: '#FFFFFF' }]}>{label}</Text>
                </TouchableOpacity>
              );
            })}
          </View>

          {/* Tab 1: Contact & Summary */}
          {activeTab === 'contact' && (
            <View style={styles.formGroup}>
              <TextInput
                style={styles.input}
                placeholder="Full Name *"
                placeholderTextColor={Colors.textMuted}
                value={fullNameInput}
                onChangeText={setFullNameInput}
              />
              <TextInput
                style={styles.input}
                placeholder="Target Role / Headline (e.g. Chartered Accountant, AI Engineer)"
                placeholderTextColor={Colors.textMuted}
                value={targetRoleInput}
                onChangeText={setTargetRoleInput}
              />
              <View style={styles.inlineInputs}>
                <TextInput
                  style={[styles.input, { flex: 1 }]}
                  placeholder="Email Address"
                  placeholderTextColor={Colors.textMuted}
                  value={emailInput}
                  onChangeText={setEmailInput}
                />
                <TextInput
                  style={[styles.input, { flex: 1 }]}
                  placeholder="Phone (+91 98105...)"
                  placeholderTextColor={Colors.textMuted}
                  value={phoneInput}
                  onChangeText={setPhoneInput}
                />
              </View>
              <View style={styles.inlineInputs}>
                <TextInput
                  style={[styles.input, { flex: 1 }]}
                  placeholder="City, Country (e.g. Mumbai, India)"
                  placeholderTextColor={Colors.textMuted}
                  value={locationInput}
                  onChangeText={setLocationInput}
                />
                <TextInput
                  style={[styles.input, { flex: 1 }]}
                  placeholder="LinkedIn / Portfolio URL"
                  placeholderTextColor={Colors.textMuted}
                  value={linkedinInput}
                  onChangeText={setLinkedinInput}
                />
              </View>
              <TextInput
                style={[styles.input, styles.textArea]}
                placeholder="Professional Summary (or leave blank for AI to draft from your details)"
                placeholderTextColor={Colors.textMuted}
                multiline
                value={summaryDraft}
                onChangeText={setSummaryDraft}
              />
            </View>
          )}

          {/* Tab 2: Work History */}
          {activeTab === 'experience' && (
            <View style={styles.formGroup}>
              {workItems.map((w, idx) => (
                <View key={idx} style={styles.subCard}>
                  <View style={styles.subCardHeader}>
                    <Text style={styles.subCardTitle}>Role #{idx + 1}</Text>
                    {workItems.length > 1 && (
                      <TouchableOpacity
                        onPress={() => setWorkItems((prev) => prev.filter((_, i) => i !== idx))}
                      >
                        <Text style={styles.removeLink}>Remove</Text>
                      </TouchableOpacity>
                    )}
                  </View>
                  <TextInput
                    style={styles.input}
                    placeholder="Job Title (e.g. Senior Finance Manager)"
                    placeholderTextColor={Colors.textMuted}
                    value={w.role}
                    onChangeText={(t) => updateWork(idx, 'role', t)}
                  />
                  <View style={styles.inlineInputs}>
                    <TextInput
                      style={[styles.input, { flex: 1 }]}
                      placeholder="Company (e.g. HSBC, Deloitte)"
                      placeholderTextColor={Colors.textMuted}
                      value={w.organization}
                      onChangeText={(t) => updateWork(idx, 'organization', t)}
                    />
                    <TextInput
                      style={[styles.input, { flex: 1 }]}
                      placeholder="Dates (e.g. Jan 2017 - Present)"
                      placeholderTextColor={Colors.textMuted}
                      value={w.duration}
                      onChangeText={(t) => updateWork(idx, 'duration', t)}
                    />
                  </View>
                  <TextInput
                    style={styles.input}
                    placeholder="Work Location (e.g. Hong Kong, Bengaluru)"
                    placeholderTextColor={Colors.textMuted}
                    value={w.location}
                    onChangeText={(t) => updateWork(idx, 'location', t)}
                  />
                  <TextInput
                    style={[styles.input, styles.textArea]}
                    placeholder="Key bullet achievements (one per line)"
                    placeholderTextColor={Colors.textMuted}
                    multiline
                    value={w.highlightsText}
                    onChangeText={(t) => updateWork(idx, 'highlightsText', t)}
                  />
                </View>
              ))}
              <TouchableOpacity
                style={styles.addRowBtn}
                onPress={() =>
                  setWorkItems((prev) => [
                    ...prev,
                    { role: '', organization: '', location: '', duration: '', highlightsText: '' },
                  ])
                }
              >
                <Text style={styles.addRowText}>+ Add Another Work Experience</Text>
              </TouchableOpacity>
            </View>
          )}

          {/* Tab 3: Education */}
          {activeTab === 'education' && (
            <View style={styles.formGroup}>
              {educationItems.map((ed, idx) => (
                <View key={idx} style={styles.subCard}>
                  <View style={styles.subCardHeader}>
                    <Text style={styles.subCardTitle}>Degree #{idx + 1}</Text>
                    {educationItems.length > 1 && (
                      <TouchableOpacity
                        onPress={() => setEducationItems((prev) => prev.filter((_, i) => i !== idx))}
                      >
                        <Text style={styles.removeLink}>Remove</Text>
                      </TouchableOpacity>
                    )}
                  </View>
                  <TextInput
                    style={styles.input}
                    placeholder="Degree & Major (e.g. M.Com in Accounting & Finance)"
                    placeholderTextColor={Colors.textMuted}
                    value={ed.degree}
                    onChangeText={(t) => updateEdu(idx, 'degree', t)}
                  />
                  <TextInput
                    style={styles.input}
                    placeholder="University / College"
                    placeholderTextColor={Colors.textMuted}
                    value={ed.institution}
                    onChangeText={(t) => updateEdu(idx, 'institution', t)}
                  />
                  <View style={styles.inlineInputs}>
                    <TextInput
                      style={[styles.input, { flex: 1 }]}
                      placeholder="Location (e.g. Chennai, India)"
                      placeholderTextColor={Colors.textMuted}
                      value={ed.location}
                      onChangeText={(t) => updateEdu(idx, 'location', t)}
                    />
                    <TextInput
                      style={[styles.input, { flex: 0.7 }]}
                      placeholder="Year (2021)"
                      placeholderTextColor={Colors.textMuted}
                      value={ed.year}
                      onChangeText={(t) => updateEdu(idx, 'year', t)}
                    />
                  </View>
                </View>
              ))}
              <TouchableOpacity
                style={styles.addRowBtn}
                onPress={() =>
                  setEducationItems((prev) => [
                    ...prev,
                    { degree: '', institution: '', location: '', year: '' },
                  ])
                }
              >
                <Text style={styles.addRowText}>+ Add Another Degree</Text>
              </TouchableOpacity>
            </View>
          )}

          {/* Tab 4: Skills, Certifications & Achievements */}
          {activeTab === 'extras' && (
            <View style={styles.formGroup}>
              <TextInput
                style={styles.input}
                placeholder="Skills (comma-separated, e.g. Python, IFRS, Risk Management)"
                placeholderTextColor={Colors.textMuted}
                value={skillsInput}
                onChangeText={setSkillsInput}
              />
              <View style={styles.quickSkillsRow}>
                {QUICK_SKILLS.map((sk) => {
                  const added = parsedSkills.some((s) => s.toLowerCase() === sk.toLowerCase());
                  return (
                    <TouchableOpacity
                      key={sk}
                      style={[styles.quickChip, added && styles.quickChipActive]}
                      onPress={() => toggleQuickSkill(sk)}
                    >
                      <Text style={[styles.quickChipText, added && { color: '#FFFFFF' }]}>
                        {added ? `✓ ${sk}` : `+ ${sk}`}
                      </Text>
                    </TouchableOpacity>
                  );
                })}
              </View>
              <TextInput
                style={[styles.input, styles.textArea]}
                placeholder="Certifications & Training (one per line, e.g. AWS Solutions Architect - 2024)"
                placeholderTextColor={Colors.textMuted}
                multiline
                value={certificationsText}
                onChangeText={setCertificationsText}
              />
              <TextInput
                style={[styles.input, styles.textArea]}
                placeholder="Achievements & Awards (one per line)"
                placeholderTextColor={Colors.textMuted}
                multiline
                value={achievementsText}
                onChangeText={setAchievementsText}
              />
            </View>
          )}

          {/* Primary Actions */}
          <View style={styles.actionRow}>
            <TouchableOpacity
              style={[
                styles.primaryBtn,
                Platform.OS === 'web'
                  ? ({
                      backgroundImage: 'linear-gradient(135deg, #F9DC78 0%, #D4AF37 100%)',
                      boxShadow: '0 8px 20px -4px rgba(212, 175, 55, 0.45)',
                    } as any)
                  : undefined,
              ]}
              onPress={handleGenerate}
              disabled={generating || loading}
            >
              {generating ? (
                <ActivityIndicator color={Colors.primaryDark} size="small" />
              ) : (
                <Text style={styles.primaryBtnText}>✨ Generate AI Resume</Text>
              )}
            </TouchableOpacity>

            <TouchableOpacity style={styles.secondaryBtn} onPress={handleExportPdf}>
              <Text style={styles.secondaryBtnText}>📄 Export PDF</Text>
            </TouchableOpacity>
          </View>

          {activeVersion ? (
            <View style={styles.saveRow}>
              <TouchableOpacity
                style={styles.outlineBtn}
                onPress={() => handleSaveVersion(false)}
                disabled={saving}
              >
                <Text style={styles.outlineBtnText}>
                  {saving ? 'Saving...' : activeVersion.id ? 'Update Saved' : 'Save as Primary'}
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={styles.outlineBtn}
                onPress={() => handleSaveVersion(true)}
                disabled={saving}
              >
                <Text style={styles.outlineBtnText}>Save Variant</Text>
              </TouchableOpacity>
            </View>
          ) : null}
        </View>

        {/* Right: Live Paper Preview matching Reference Layouts */}
        <View
          style={[
            styles.paperSheet,
            isWide && { flex: 1.05 },
            Platform.OS === 'web'
              ? ({
                  boxShadow:
                    '0 24px 52px -14px rgba(15, 39, 75, 0.22), 0 6px 16px -4px rgba(15, 39, 75, 0.08)',
                } as any)
              : undefined,
          ]}
        >
          {isModernExec ? (
            /* Modern Executive (Monogram Square + Two-Column Left Label / Right Content) */
            <View style={{ padding: 16, gap: 12 }}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
                <View style={styles.monogramBox}>
                  <Text style={styles.monogramText}>{initials}</Text>
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.execName}>{(fullNameInput || defaultName).toUpperCase()}</Text>
                  <Text style={styles.execContact} numberOfLines={2}>
                    {contactLine || 'Add email, phone & location'}
                  </Text>
                </View>
              </View>

              <View style={styles.execRow}>
                <Text style={styles.execLeftLabel}>PROFESSIONAL{'\n'}SUMMARY</Text>
                <Text style={[styles.paperText, { flex: 1 }]}>{previewSummary}</Text>
              </View>

              {previewWork.length > 0 && (
                <View style={styles.execRow}>
                  <Text style={styles.execLeftLabel}>WORK{'\n'}HISTORY</Text>
                  <View style={{ flex: 1, gap: 8 }}>
                    {previewWork.map((w, i) => (
                      <View key={i}>
                        <View style={styles.splitLine}>
                          <Text style={styles.paperRole}>
                            {w.role || 'Role'} {w.organization ? `| ${w.organization}` : ''}
                          </Text>
                          <Text style={styles.paperDuration}>{w.duration}</Text>
                        </View>
                        {w.location ? <Text style={styles.paperOrg}>{w.location}</Text> : null}
                        {w.highlightsText
                          .split('\n')
                          .map((b) => b.trim())
                          .filter(Boolean)
                          .slice(0, 3)
                          .map((b, bi) => (
                            <Text key={bi} style={styles.paperBullet}>
                              • {b}
                            </Text>
                          ))}
                      </View>
                    ))}
                  </View>
                </View>
              )}

              {parsedSkills.length > 0 && (
                <View style={styles.execRow}>
                  <Text style={styles.execLeftLabel}>SKILLS</Text>
                  <View style={[styles.twoColSkills, { flex: 1 }]}>
                    {parsedSkills.map((sk) => (
                      <Text key={sk} style={styles.twoColSkillItem}>
                        • {sk}
                      </Text>
                    ))}
                  </View>
                </View>
              )}

              <View style={styles.execRow}>
                <Text style={styles.execLeftLabel}>EDUCATION</Text>
                <View style={{ flex: 1, gap: 4 }}>
                  {educationItems.map((ed, i) => (
                    <View key={i}>
                      <Text style={styles.paperRole}>{ed.institution}</Text>
                      <Text style={styles.paperOrg}>
                        {ed.degree} {ed.year ? `• ${ed.year}` : ''}
                      </Text>
                    </View>
                  ))}
                </View>
              </View>

              {parsedCerts.length > 0 && (
                <View style={styles.execRow}>
                  <Text style={styles.execLeftLabel}>CERTIFICATIONS</Text>
                  <View style={{ flex: 1 }}>
                    {parsedCerts.map((c, i) => (
                      <Text key={i} style={styles.paperBullet}>
                        • {c}
                      </Text>
                    ))}
                  </View>
                </View>
              )}

              {parsedAchievements.length > 0 && (
                <View style={styles.execRow}>
                  <Text style={styles.execLeftLabel}>ACHIEVEMENTS</Text>
                  <View style={{ flex: 1 }}>
                    {parsedAchievements.map((a, i) => (
                      <Text key={i} style={styles.paperBullet}>
                        • {a}
                      </Text>
                    ))}
                  </View>
                </View>
              )}
            </View>
          ) : (
            /* Classic ATS & Academic CV (Centered Header + Horizontal Rule + Full-Width Sections) */
            <View style={{ padding: 16, gap: 10 }}>
              <View style={[styles.classicHeader, !isClassic && { borderBottomColor: '#7C2D12' }]}>
                <Text style={styles.classicName}>{(fullNameInput || defaultName).toUpperCase()}</Text>
                {targetRoleInput.trim() ? (
                  <Text style={styles.classicRole}>{targetRoleInput.trim()}</Text>
                ) : null}
                <Text style={styles.classicContact}>{contactLine}</Text>
              </View>

              <View>
                <Text style={styles.classicSecTitle}>SUMMARY</Text>
                <Text style={styles.paperText}>{previewSummary}</Text>
              </View>

              {parsedSkills.length > 0 && (
                <View>
                  <Text style={styles.classicSecTitle}>SKILLS</Text>
                  <Text style={styles.paperText}>{parsedSkills.join(', ')}</Text>
                </View>
              )}

              {previewWork.length > 0 && (
                <View>
                  <Text style={styles.classicSecTitle}>WORK EXPERIENCE</Text>
                  {previewWork.map((w, i) => (
                    <View key={i} style={{ marginTop: 4 }}>
                      <View style={styles.splitLine}>
                        <Text style={styles.paperRole}>{w.role}</Text>
                        <Text style={styles.paperDuration}>{w.duration}</Text>
                      </View>
                      <Text style={styles.paperOrg}>
                        {w.organization}
                        {w.location ? ` • 📍 ${w.location}` : ''}
                      </Text>
                      {w.highlightsText
                        .split('\n')
                        .map((b) => b.trim())
                        .filter(Boolean)
                        .slice(0, 3)
                        .map((b, bi) => (
                          <Text key={bi} style={styles.paperBullet}>
                            • {b}
                          </Text>
                        ))}
                    </View>
                  ))}
                </View>
              )}

              <View>
                <Text style={styles.classicSecTitle}>EDUCATION</Text>
                {educationItems.map((ed, i) => (
                  <View key={i} style={{ marginTop: 3 }}>
                    <View style={styles.splitLine}>
                      <Text style={styles.paperRole}>{ed.degree}</Text>
                      <Text style={styles.paperDuration}>{ed.year}</Text>
                    </View>
                    <Text style={styles.paperOrg}>
                      {ed.institution}
                      {ed.location ? ` • ${ed.location}` : ''}
                    </Text>
                  </View>
                ))}
              </View>

              {parsedCerts.length > 0 && (
                <View>
                  <Text style={styles.classicSecTitle}>CERTIFICATIONS AND TRAINING</Text>
                  {parsedCerts.map((c, i) => (
                    <Text key={i} style={styles.paperBullet}>
                      • {c}
                    </Text>
                  ))}
                </View>
              )}

              {parsedAchievements.length > 0 && (
                <View>
                  <Text style={styles.classicSecTitle}>ACHIEVEMENTS</Text>
                  {parsedAchievements.map((a, i) => (
                    <Text key={i} style={styles.paperBullet}>
                      • {a}
                    </Text>
                  ))}
                </View>
              )}
            </View>
          )}
        </View>
      </View>
    </MSGIGlassCard>
  );
}

const styles = StyleSheet.create({
  studioCard: { marginBottom: Spacing.md },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: Spacing.sm,
    marginBottom: Spacing.sm,
  },
  title: {
    ...Typography.presets.displayHeading,
    fontSize: 20,
    color: Colors.primaryDark,
  },
  subtitle: {
    ...Typography.presets.body,
    fontSize: 12.5,
    color: Colors.textSecondary,
    marginTop: 2,
  },
  scoreRingPill: {
    backgroundColor: Colors.primaryDark,
    borderRadius: 14,
    paddingHorizontal: 12,
    paddingVertical: 7,
    alignItems: 'center',
    borderWidth: 1.5,
    borderColor: Colors.accent,
  },
  scorePercent: {
    ...Typography.presets.displayHeading,
    fontSize: 17,
    color: Colors.accentLight,
  },
  scoreSub: {
    fontSize: 10,
    fontWeight: '700',
    color: '#FFFFFF',
    textTransform: 'uppercase',
  },
  banner: {
    backgroundColor: '#EFF6FF',
    borderWidth: 1,
    borderColor: '#BFDBFE',
    padding: Spacing.sm,
    borderRadius: BorderRadius.md,
    marginBottom: Spacing.sm,
  },
  bannerText: { fontSize: 12, fontWeight: '600', color: Colors.primary },
  twoCol: { flexDirection: 'row', gap: Spacing.md, alignItems: 'flex-start' },
  oneCol: { gap: Spacing.md },
  controlsCol: { gap: 8 },
  sectionLabel: {
    ...Typography.presets.label,
    fontSize: 11.5,
    color: Colors.primary,
    textTransform: 'uppercase',
    letterSpacing: 0.4,
    marginTop: 2,
  },
  tplRow: { flexDirection: 'row', gap: 8 },
  tplCard: {
    flex: 1,
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: 12,
    padding: 8,
  },
  tplCardActive: { backgroundColor: '#FFFFFF', borderColor: Colors.primary, borderWidth: 2 },
  tplMiniBar: { height: 4, width: 28, borderRadius: 2, marginBottom: 5 },
  tplName: { fontSize: 12, fontWeight: '700', color: Colors.text },
  tplTag: { fontSize: 10, color: Colors.textMuted, marginTop: 1 },
  tabRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  tabPill: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F1F5F9',
    borderWidth: 1,
    borderColor: Colors.border,
  },
  tabPillActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  tabText: { fontSize: 11.5, fontWeight: '700', color: Colors.primary },
  formGroup: { gap: 7 },
  inlineInputs: { flexDirection: 'row', gap: 7 },
  input: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: 11,
    paddingVertical: 8,
    fontSize: 12.5,
    color: Colors.text,
  },
  textArea: { minHeight: 64, textAlignVertical: 'top' },
  subCard: {
    backgroundColor: '#F8FAFC',
    borderRadius: 10,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: 9,
    gap: 6,
  },
  subCardHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  subCardTitle: { fontSize: 11.5, fontWeight: '700', color: Colors.primary },
  removeLink: { fontSize: 11, fontWeight: '700', color: '#DC2626' },
  addRowBtn: {
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingVertical: 8,
    alignItems: 'center',
  },
  addRowText: { fontSize: 12, fontWeight: '700', color: Colors.primary },
  quickSkillsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  quickChip: {
    paddingHorizontal: 9,
    paddingVertical: 4,
    borderRadius: BorderRadius.full,
    backgroundColor: '#F1F5F9',
    borderWidth: 1,
    borderColor: Colors.border,
  },
  quickChipActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  quickChipText: { fontSize: 11, fontWeight: '600', color: Colors.textSecondary },
  actionRow: { flexDirection: 'row', gap: 8, marginTop: 4 },
  primaryBtn: {
    flex: 1.4,
    backgroundColor: Colors.accent,
    borderRadius: BorderRadius.md,
    paddingVertical: 11,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryBtnText: { ...Typography.presets.button, fontSize: 13, color: Colors.primaryDark },
  secondaryBtn: {
    flex: 1,
    backgroundColor: Colors.primaryDark,
    borderRadius: BorderRadius.md,
    paddingVertical: 11,
    alignItems: 'center',
    justifyContent: 'center',
  },
  secondaryBtnText: { ...Typography.presets.button, fontSize: 12.5, color: '#FFFFFF' },
  saveRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  outlineBtn: {
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.sm,
    paddingHorizontal: 10,
    paddingVertical: 6,
    backgroundColor: '#FFFFFF',
  },
  outlineBtnText: { fontSize: 11.5, fontWeight: '700', color: Colors.primary },
  paperSheet: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#CBD5E1',
    overflow: 'hidden',
  },
  monogramBox: {
    width: 48,
    height: 48,
    borderWidth: 1.5,
    borderColor: Colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#FFFBEB',
  },
  monogramText: { fontSize: 18, fontWeight: '800', color: Colors.primary },
  execName: { ...Typography.presets.displayHeading, fontSize: 20, color: '#1E293B', letterSpacing: 1 },
  execContact: { fontSize: 10.5, color: '#475569', marginTop: 2 },
  execRow: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  execLeftLabel: {
    width: 96,
    fontSize: 10,
    fontWeight: '800',
    color: '#D97706',
    letterSpacing: 0.5,
    paddingTop: 2,
  },
  twoColSkills: { flexDirection: 'row', flexWrap: 'wrap' },
  twoColSkillItem: { width: '50%', fontSize: 11, color: '#334155', marginBottom: 2 },
  classicHeader: {
    alignItems: 'center',
    paddingBottom: 8,
    borderBottomWidth: 2,
    borderBottomColor: '#0F172A',
  },
  classicName: { ...Typography.presets.displayHeading, fontSize: 19, color: '#0F172A', letterSpacing: 0.8 },
  classicRole: { fontSize: 11.5, fontWeight: '600', color: '#334155', marginTop: 2 },
  classicContact: { fontSize: 10.5, color: '#475569', marginTop: 3, textAlign: 'center' },
  classicSecTitle: {
    fontSize: 11,
    fontWeight: '800',
    color: '#0F172A',
    letterSpacing: 0.6,
    marginBottom: 3,
  },
  splitLine: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline', gap: 8 },
  paperText: { fontSize: 11, lineHeight: 16, color: '#334155' },
  paperRole: { fontSize: 11.5, fontWeight: '700', color: '#0F172A', flex: 1 },
  paperDuration: { fontSize: 10.5, color: '#64748B', fontWeight: '600' },
  paperOrg: { fontSize: 10.5, color: '#475569' },
  paperBullet: { fontSize: 10.8, color: '#334155', marginTop: 2, paddingLeft: 4 },
});
