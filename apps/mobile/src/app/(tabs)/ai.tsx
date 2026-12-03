/**
 * MSGI One — MSGI AI Command Centre Screen (Phase 3)
 * Full interface for LangGraph Agentic AI orchestration, skill-gap analysis,
 * sequenced learning roadmaps, and Human-In-The-Loop (HITL) approval gateways.
 * Principles: Sommerville Requirements Traceability & Pressman Usability.
 */

import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  ActivityIndicator,
  Modal,
  Alert,
  Platform,
} from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { api } from '../../lib/api';
import { ModulePageLayout } from '../../components/ui/ModulePageLayout';

interface Message {
  id: string;
  role: 'ai' | 'user';
  text: string;
  timestamp: string;
  aiData?: any;
}

export default function AiScreen() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [attachedDoc, setAttachedDoc] = useState<{ document_id: string; display_name: string; chunk_count: number } | null>(null);
  const [tone, setTone] = useState<'professional' | 'friendly'>('professional');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [feedbackMap, setFeedbackMap] = useState<Record<string, 'up' | 'down'>>({});
  const fileInputRef = useRef<any>(null);
  const [pendingApproval, setPendingApproval] = useState<any | null>(null);
  const [approvalSubmitting, setApprovalSubmitting] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome-001',
      role: 'ai',
      text: 'Welcome to MSGI AI Command Centre. I orchestrate alumni discovery, career skill-gap analysis, learning roadmaps, and mentor matching grounded in institutional data.',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);

  const samplePrompts = [
    'Goal-to-Outcome: I want to become an AI engineer within one year',
    'Analyze my skill gap for AI Engineer',
    'Recommend mentors for AI in Japan',
    'Generate learning roadmap for missing skills',
    'Apply to AI Research Intern at Rakuten Symphony',
  ];

  // Check for any outstanding pending approvals on mount
  useEffect(() => {
    loadPendingApprovals();
  }, []);

  const loadPendingApprovals = async () => {
    try {
      const res = await api.getPendingApprovals();
      if (res && res.length > 0) {
        setPendingApproval(res[0]);
      }
    } catch {
      // Non-blocking in offline / unauthenticated preview
    }
  };

  const handleSend = async (textToSend?: string) => {
    const promptText = (textToSend || query).trim();
    if (!promptText || loading) return;

    const userMsgId = `user-${Date.now()}`;
    const userMsg: Message = {
      id: userMsgId,
      role: 'user',
      text: promptText,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setQuery('');
    setLoading(true);

    try {
      if (
        !attachedDoc &&
        (promptText.toLowerCase().startsWith('goal-to-outcome') ||
          promptText.toLowerCase().includes('within one year') ||
          promptText.toLowerCase().includes('become an ai engineer'))
      ) {
        const g2o = await api.runGoalToOutcome(promptText);
        setMessages((prev) => [
          ...prev,
          {
            id: `ai-g2o-${Date.now()}`,
            role: 'ai',
            text: g2o.executive_plan,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            aiData: { goalToOutcome: g2o },
          },
        ]);
        return;
      }

      if (attachedDoc) {
        const docRes = await api.analyzeAiDocument(attachedDoc.document_id, promptText, tone);
        setMessages((prev) => [
          ...prev,
          {
            id: `ai-doc-${Date.now()}`,
            role: 'ai',
            text: docRes.analysis || 'Document analysis complete.',
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          },
        ]);
        return;
      }

      const res = await api.chatWithAI(promptText, undefined, tone);
      const aiMsgId = `ai-${Date.now()}`;
      const aiMsg: Message = {
        id: aiMsgId,
        role: 'ai',
        text: res.final_summary || 'Analysis complete.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        aiData: res,
      };

      setMessages((prev) => [...prev, aiMsg]);

      if (res.status === 'interrupted' && res.pending_approval) {
        setPendingApproval(res.pending_approval);
      }
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `ai-err-${Date.now()}`,
          role: 'ai',
          text: `Service Notice: ${err.message || 'Unable to connect to MSGI AI Command Centre.'}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleApprovalDecision = async (decision: 'approved' | 'rejected') => {
    if (!pendingApproval) return;
    setApprovalSubmitting(true);
    try {
      await api.decideApproval(pendingApproval.id, decision);
      Alert.alert(
        decision === 'approved' ? 'Action Approved' : 'Action Cancelled',
        decision === 'approved'
          ? `Successfully executed ${pendingApproval.action_type} for ${pendingApproval.target_entity_name}.`
          : 'The action has been rejected and will not be executed.'
      );
      setPendingApproval(null);

      // Append result message to chat
      setMessages((prev) => [
        ...prev,
        {
          id: `approval-res-${Date.now()}`,
          role: 'ai',
          text: decision === 'approved'
            ? `Confirmation: Action '${pendingApproval.action_type}' for ${pendingApproval.target_entity_name} has been verified and executed.`
            : `Notice: Action '${pendingApproval.action_type}' was declined by user.`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } catch (err: any) {
      Alert.alert('Approval Error', err.message || 'Failed to process decision.');
    } finally {
      setApprovalSubmitting(false);
    }
  };

  return (
    <ModulePageLayout
      activeNavId="ai"
      title="MSGI AI Assistant"
      subtitle="Multi-Agent LangGraph Orchestrator • Grounded Institutional Data"
      icon="🤖"
      scrollable={false}
    >
    <View style={styles.container}>
      {/* Centered ChatGPT / Claude / Gemini Style Workspace */}
      <View style={{ flex: 1, maxWidth: 860, width: '100%', alignSelf: 'center' }}>
      {/* Top AI Command Bar */}
      <View style={[styles.headerBar, { borderRadius: 16, marginHorizontal: 14, marginTop: 10 }]}>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
          <View style={styles.headerStatusRow}>
            <View style={styles.statusDot} />
            <Text style={styles.headerTitle}>MSGI Intelligence</Text>
          </View>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <TouchableOpacity
              onPress={() => {
                setMessages([messages[0]]);
                setAttachedDoc(null);
              }}
              style={{
                paddingHorizontal: 10,
                paddingVertical: 5,
                borderRadius: 999,
                backgroundColor: 'rgba(255,255,255,0.14)',
                borderWidth: 1,
                borderColor: 'rgba(255,255,255,0.2)',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: '#FFFFFF' }}>+ New Chat</Text>
            </TouchableOpacity>
            <View style={{ flexDirection: 'row', backgroundColor: 'rgba(255,255,255,0.12)', borderRadius: 999, padding: 3, gap: 4 }}>
            <TouchableOpacity
              onPress={() => setTone('friendly')}
              style={{
                paddingHorizontal: 10,
                paddingVertical: 4,
                borderRadius: 999,
                backgroundColor: tone === 'friendly' ? Colors.accent : 'transparent',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: tone === 'friendly' ? Colors.primaryDark : '#E2E8F0' }}>
                🤝 Friendly
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              onPress={() => setTone('professional')}
              style={{
                paddingHorizontal: 10,
                paddingVertical: 4,
                borderRadius: 999,
                backgroundColor: tone === 'professional' ? Colors.accent : 'transparent',
              }}
            >
              <Text style={{ fontSize: 11, fontWeight: '700', color: tone === 'professional' ? Colors.primaryDark : '#E2E8F0' }}>
                💼 Professional
              </Text>
            </TouchableOpacity>
            </View>
          </View>
        </View>
        <Text style={styles.headerSubtitle}>
          5-Dataset HF Grounded • Dolly-15k + CodeAlpaca + CareerFit + OASST1 + SamSum
        </Text>
      </View>

      {/* Chat Messages and Structured Artifacts */}
      <ScrollView contentContainerStyle={[styles.chatScroll, { paddingHorizontal: 16 }]}>
        {messages.length === 1 && (
          <View style={{ alignItems: 'center', paddingVertical: 18, gap: 12 }}>
            <View style={{ width: 52, height: 52, borderRadius: 26, backgroundColor: Colors.primaryDark, alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: Colors.accent }}>
              <Text style={{ fontSize: 22 }}>✨</Text>
            </View>
            <Text style={{ ...Typography.presets.displayHeading, fontSize: 22, color: Colors.primaryDark, textAlign: 'center' }}>
              How can MSGI Intelligence help today?
            </Text>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10, justifyContent: 'center', width: '100%' }}>
              {[
                { icon: '🎯', title: '1-Year AI Roadmap', q: 'Goal-to-Outcome: I want to become an AI engineer within one year' },
                { icon: '🤝', title: 'Find Alumni Mentors', q: 'Recommend mentors for AI in Japan' },
                { icon: '📊', title: 'Skill Gap Analysis', q: 'Analyze my skill gap for AI Engineer' },
                { icon: '📄', title: 'Scan & Explain Files', q: 'What can you do with uploaded PDF, DOCX, or code files?' },
              ].map((card) => (
                <TouchableOpacity
                  key={card.title}
                  onPress={() => handleSend(card.q)}
                  style={{
                    width: '47%',
                    minWidth: 200,
                    backgroundColor: '#FFFFFF',
                    borderRadius: 14,
                    padding: 12,
                    borderWidth: 1,
                    borderColor: Colors.border,
                    shadowColor: '#0F172A',
                    shadowOpacity: 0.06,
                    shadowRadius: 8,
                    shadowOffset: { width: 0, height: 3 },
                  }}
                >
                  <Text style={{ fontSize: 16, marginBottom: 4 }}>{card.icon}  <Text style={{ fontSize: 13, fontWeight: '700', color: Colors.primaryDark }}>{card.title}</Text></Text>
                  <Text style={{ fontSize: 11.5, color: Colors.textSecondary }} numberOfLines={2}>{card.q}</Text>
                </TouchableOpacity>
              ))}
            </View>
          </View>
        )}
        {messages.filter((m) => !(messages.length === 1 && m.id === 'welcome-001')).map((msg) => (
          <View key={msg.id} style={styles.messageContainer}>
            <View
              style={[
                styles.messageBubble,
                msg.role === 'user' ? styles.userBubble : styles.aiBubble,
              ]}
            >
              <View style={styles.bubbleHeader}>
                <Text style={styles.bubbleSender}>
                  {msg.role === 'user' ? 'You' : '✨ MSGI Intelligence'}
                </Text>
                <Text style={styles.bubbleTime}>{msg.timestamp}</Text>
              </View>
              <Text
                style={[
                  styles.bubbleText,
                  msg.role === 'user' ? styles.userBubbleText : styles.aiBubbleText,
                ]}
              >
                {msg.text}
              </Text>
              {msg.role === 'ai' && msg.id !== 'welcome-001' && (
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 8, paddingTop: 6, borderTopWidth: 1, borderTopColor: '#F1F5F9' }}>
                  <TouchableOpacity
                    onPress={() => {
                      if (Platform.OS === 'web' && typeof navigator !== 'undefined' && navigator.clipboard) {
                        navigator.clipboard.writeText(msg.text).catch(() => {});
                      }
                      setCopiedId(msg.id);
                      setTimeout(() => setCopiedId(null), 1800);
                    }}
                  >
                    <Text style={{ fontSize: 11, fontWeight: '600', color: Colors.textSecondary }}>
                      {copiedId === msg.id ? '✓ Copied' : '📋 Copy'}
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    onPress={() => {
                      const lastUser = [...messages].reverse().find((m) => m.role === 'user');
                      if (lastUser) handleSend(lastUser.text);
                    }}
                  >
                    <Text style={{ fontSize: 11, fontWeight: '600', color: Colors.textSecondary }}>↻ Regenerate</Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    onPress={() => setFeedbackMap((f) => ({ ...f, [msg.id]: 'up' }))}
                  >
                    <Text style={{ fontSize: 12, opacity: feedbackMap[msg.id] === 'up' ? 1 : 0.45 }}>👍</Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    onPress={() => setFeedbackMap((f) => ({ ...f, [msg.id]: 'down' }))}
                  >
                    <Text style={{ fontSize: 12, opacity: feedbackMap[msg.id] === 'down' ? 1 : 0.45 }}>👎</Text>
                  </TouchableOpacity>
                </View>
              )}
            </View>

            {/* Render Structured Artifacts if attached to AI response */}
            {msg.aiData && (
              <View style={styles.artifactsContainer}>
                {/* 0. Goal-to-Outcome Cross-Module Plan */}
                {msg.aiData.goalToOutcome?.milestones && (
                  <View style={styles.artifactCard}>
                    <Text style={styles.artifactTitle}>
                      Goal-to-Outcome Plan (Trace: {msg.aiData.goalToOutcome.trace_id} • {msg.aiData.goalToOutcome.ai_mode})
                    </Text>
                    {msg.aiData.goalToOutcome.milestones.map((ms: any) => (
                      <View key={ms.step} style={styles.roadmapStep}>
                        <View style={styles.stepNumberBadge}>
                          <Text style={styles.stepNumberText}>{ms.step}</Text>
                        </View>
                        <View style={styles.stepContent}>
                          <Text style={styles.stepTitle}>
                            {ms.module}: {ms.title}
                          </Text>
                          <Text style={styles.stepMeta}>
                            {ms.items?.join(' • ') || ms.detail}
                            {ms.requires_approval ? ' (Requires Approval)' : ''}
                          </Text>
                        </View>
                      </View>
                    ))}
                  </View>
                )}

                {/* 1. Skill Gap Analysis Artifact */}
                {msg.aiData.skill_gap && (
                  <View style={styles.artifactCard}>
                    <View style={styles.artifactHeader}>
                      <Text style={styles.artifactTitle}>
                        Competency Gap Analysis — {msg.aiData.skill_gap.target_role}
                      </Text>
                      <Text style={styles.matchScoreBadge}>
                        {msg.aiData.skill_gap.match_percentage}% MATCH
                      </Text>
                    </View>

                    {/* Progress Bar */}
                    <View style={styles.progressBarBackground}>
                      <View
                        style={[
                          styles.progressBarFill,
                          { width: `${msg.aiData.skill_gap.match_percentage}%` },
                        ]}
                      />
                    </View>

                    {/* Missing Skills */}
                    <Text style={styles.sectionHeading}>Target Competency Gaps:</Text>
                    <View style={styles.chipsRow}>
                      {msg.aiData.skill_gap.missing_skills?.map((s: any, idx: number) => (
                        <View key={idx} style={styles.missingSkillChip}>
                          <Text style={styles.missingSkillText}>
                            {s.skill_name} (Wt: {s.importance_weight})
                          </Text>
                        </View>
                      ))}
                    </View>

                    {/* Covered Skills */}
                    {msg.aiData.skill_gap.covered_skills?.length > 0 && (
                      <>
                        <Text style={[styles.sectionHeading, { marginTop: Spacing.sm }]}>
                          Acquired Baseline Skills:
                        </Text>
                        <View style={styles.chipsRow}>
                          {msg.aiData.skill_gap.covered_skills.map((s: any, idx: number) => (
                            <View key={idx} style={styles.coveredSkillChip}>
                              <Text style={styles.coveredSkillText}>✓ {s.skill_name}</Text>
                            </View>
                          ))}
                        </View>
                      </>
                    )}
                  </View>
                )}

                {/* 2. Sequenced Learning Roadmap Artifact */}
                {msg.aiData.learning_roadmap && msg.aiData.learning_roadmap.length > 0 && (
                  <View style={styles.artifactCard}>
                    <Text style={styles.artifactTitle}>
                      Sequenced Learning Roadmap ({msg.aiData.learning_roadmap.length} Milestones)
                    </Text>
                    {msg.aiData.learning_roadmap.map((step: any, idx: number) => (
                      <View key={idx} style={styles.roadmapStep}>
                        <View style={styles.stepNumberBadge}>
                          <Text style={styles.stepNumberText}>{step.step || idx + 1}</Text>
                        </View>
                        <View style={styles.stepContent}>
                          <Text style={styles.stepTitle}>{step.course_title}</Text>
                          <Text style={styles.stepMeta}>
                            {step.provider} • {step.duration_hours}h • {step.difficulty} • ★ {step.rating}
                          </Text>
                        </View>
                      </View>
                    ))}
                  </View>
                )}

                {/* 3. Recommended Mentors Artifact */}
                {msg.aiData.recommended_mentors && msg.aiData.recommended_mentors.length > 0 && (
                  <View style={styles.artifactCard}>
                    <Text style={styles.artifactTitle}>Verified Alumni Mentors</Text>
                    {msg.aiData.recommended_mentors.map((m: any, idx: number) => (
                      <View key={idx} style={styles.mentorItem}>
                        <View style={styles.mentorInfo}>
                          <Text style={styles.mentorName}>{m.full_name}</Text>
                          <Text style={styles.mentorRole}>
                            {m.current_title} at {m.current_company} ({m.country})
                          </Text>
                        </View>
                        <TouchableOpacity
                          style={styles.connectButton}
                          onPress={() => handleSend(`Send mentorship request to ${m.full_name}`)}
                        >
                          <Text style={styles.connectButtonText}>Connect</Text>
                        </TouchableOpacity>
                      </View>
                    ))}
                  </View>
                )}

                {/* 4. Evidence Grounding Audit */}
                {msg.aiData.evidence && msg.aiData.evidence.length > 0 && (
                  <View style={styles.evidenceAuditBar}>
                    <Text style={styles.evidenceTitle}>Ground-Truth Verification Sources:</Text>
                    {msg.aiData.evidence.map((ev: any, idx: number) => (
                      <Text key={idx} style={styles.evidenceItem}>
                        • {ev.source} ({ev.count !== undefined ? `${ev.count} records verified` : 'confirmed'})
                      </Text>
                    ))}
                  </View>
                )}
              </View>
            )}
          </View>
        ))}

        {loading && (
          <View style={styles.loadingBubble}>
            <ActivityIndicator size="small" color={Colors.primary} />
            <Text style={styles.loadingText}>Orchestrating agents and querying tools...</Text>
          </View>
        )}
      </ScrollView>

      {/* Suggested Goal Prompts (shown during active conversation) */}
      {messages.length > 1 && (
        <View style={styles.promptSuggestions}>
          <ScrollView horizontal showsHorizontalScrollIndicator={false}>
            {samplePrompts.map((prompt, idx) => (
              <TouchableOpacity
                key={idx}
                style={styles.suggestionPill}
                onPress={() => handleSend(prompt)}
              >
                <Text style={styles.suggestionText}>{prompt}</Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        </View>
      )}

      {/* Attached Document Pill */}
      {attachedDoc && (
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', backgroundColor: '#EEF2FF', paddingHorizontal: 12, paddingVertical: 6, borderTopWidth: 1, borderColor: Colors.border }}>
          <Text style={{ fontSize: Typography.fontSize.xs, color: Colors.primary, fontWeight: '600' }}>
            Attached: {attachedDoc.display_name} ({attachedDoc.chunk_count} chunk(s))
          </Text>
          <TouchableOpacity onPress={() => setAttachedDoc(null)}>
            <Text style={{ fontSize: Typography.fontSize.xs, color: Colors.error, fontWeight: '600' }}>Remove</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Floating ChatGPT/Claude Pill Composer */}
      <View
        style={[
          styles.inputBar,
          {
            marginHorizontal: 14,
            marginBottom: 14,
            borderRadius: 24,
            borderWidth: 1,
            borderColor: Colors.border,
            backgroundColor: '#FFFFFF',
            paddingHorizontal: 12,
            paddingVertical: 8,
            shadowColor: '#0F172A',
            shadowOpacity: 0.08,
            shadowRadius: 14,
            shadowOffset: { width: 0, height: 4 },
          },
        ]}
      >
        {Platform.OS === 'web' && (
          <>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt,.csv"
              style={{ display: 'none' }}
              onChange={async (e: any) => {
                const file = e.target?.files?.[0];
                if (!file) return;
                setUploadingDoc(true);
                try {
                  const meta = await api.uploadAiDocument(file);
                  setAttachedDoc(meta);
                } catch (err: any) {
                  setMessages((prev) => [
                    ...prev,
                    {
                      id: `doc-err-${Date.now()}`,
                      role: 'ai',
                      text: `Document Upload Notice: ${err.message || 'Unsupported or invalid file.'}`,
                      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                    },
                  ]);
                } finally {
                  setUploadingDoc(false);
                  if (e.target) e.target.value = '';
                }
              }}
            />
            <TouchableOpacity
              style={[styles.sendButton, { backgroundColor: '#F1F5F9', borderRadius: 999, marginRight: 6 }, uploadingDoc && styles.sendButtonDisabled]}
              onPress={() => fileInputRef.current?.click()}
              disabled={uploadingDoc}
            >
              <Text style={[styles.sendButtonText, { color: Colors.primaryDark }]}>{uploadingDoc ? '...' : '+ Attach'}</Text>
            </TouchableOpacity>
          </>
        )}
        <TextInput
          style={[styles.input, { borderWidth: 0, backgroundColor: 'transparent' }]}
          placeholder="Message MSGI Intelligence (or attach a PDF/DOCX/TXT)..."
          placeholderTextColor={Colors.textMuted}
          value={query}
          onChangeText={setQuery}
          onSubmitEditing={() => handleSend()}
        />
        <TouchableOpacity
          style={[styles.sendButton, { borderRadius: 999, paddingHorizontal: 16 }, loading && styles.sendButtonDisabled]}
          onPress={() => handleSend()}
          disabled={loading}
          accessibilityLabel="Send"
        >
          <Text style={styles.sendButtonText}>Send ↑</Text>
        </TouchableOpacity>
      </View>
      </View>

      {/* Rule 15: Human-In-The-Loop Consequential Action Modal */}
      {pendingApproval && (
        <Modal
          visible={!!pendingApproval}
          transparent={true}
          animationType="fade"
          onRequestClose={() => setPendingApproval(null)}
        >
          <View style={styles.modalOverlay}>
            <View style={styles.modalCard}>
              <View style={styles.modalAlertHeader}>
                <Text style={styles.modalAlertBadge}>HUMAN-IN-THE-LOOP REQUIRED</Text>
                <Text style={styles.ruleNotice}>Safety Law 15: Consequential Action Gate</Text>
              </View>

              <Text style={styles.modalPrompt}>
                The AI Command Centre has prepared an institutional action that requires your explicit confirmation:
              </Text>

              <View style={styles.approvalDetailBox}>
                <Text style={styles.approvalDetailLabel}>Action Type:</Text>
                <Text style={styles.approvalDetailVal}>{pendingApproval.action_type}</Text>

                <Text style={styles.approvalDetailLabel}>Target Entity:</Text>
                <Text style={styles.approvalDetailVal}>{pendingApproval.target_entity_name}</Text>

                <Text style={styles.approvalDetailLabel}>Entity ID:</Text>
                <Text style={styles.approvalDetailVal}>{pendingApproval.target_entity_id}</Text>
              </View>

              {approvalSubmitting ? (
                <ActivityIndicator size="small" color={Colors.primary} style={{ marginVertical: Spacing.md }} />
              ) : (
                <View style={styles.modalActionButtons}>
                  <TouchableOpacity
                    style={[styles.modalButton, styles.rejectButton]}
                    onPress={() => handleApprovalDecision('rejected')}
                  >
                    <Text style={styles.rejectButtonText}>Reject / Cancel</Text>
                  </TouchableOpacity>

                  <TouchableOpacity
                    style={[styles.modalButton, styles.approveButton]}
                    onPress={() => handleApprovalDecision('approved')}
                  >
                    <Text style={styles.approveButtonText}>Confirm & Execute</Text>
                  </TouchableOpacity>
                </View>
              )}
            </View>
          </View>
        </Modal>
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
  headerBar: {
    backgroundColor: '#0F172A',
    padding: Spacing.md,
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  headerStatusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 4,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#10B981',
  },
  headerTitle: {
    ...Typography.presets.displayHeading,
    fontSize: Typography.fontSize.md,
    lineHeight: 22,
    color: '#F8FAFC',
    letterSpacing: 0.5,
    paddingRight: 4,
  },
  headerSubtitle: {
    ...Typography.presets.secondaryHighlight,
    fontSize: Typography.fontSize.xs,
    lineHeight: 18,
    color: '#CBD5E1',
  },
  chatScroll: {
    padding: Spacing.md,
    paddingBottom: Spacing.xl,
  },
  messageContainer: {
    marginBottom: Spacing.md,
  },
  messageBubble: {
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    maxWidth: '90%',
  },
  aiBubble: {
    backgroundColor: Colors.card,
    borderWidth: 1,
    borderColor: Colors.border,
    alignSelf: 'flex-start',
  },
  userBubble: {
    backgroundColor: Colors.primary,
    alignSelf: 'flex-end',
  },
  bubbleHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  bubbleSender: {
    fontSize: 10,
    fontWeight: 'bold',
    color: Colors.textMuted,
    textTransform: 'uppercase',
  },
  bubbleTime: {
    fontSize: 10,
    color: Colors.textMuted,
    marginLeft: 8,
  },
  bubbleText: {
    fontSize: Typography.fontSize.sm,
    lineHeight: 20,
  },
  aiBubbleText: {
    color: Colors.text,
  },
  userBubbleText: {
    color: '#FFFFFF',
  },
  artifactsContainer: {
    marginTop: Spacing.sm,
    gap: Spacing.sm,
  },
  artifactCard: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
  },
  artifactHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: Spacing.xs,
  },
  artifactTitle: {
    fontSize: Typography.fontSize.sm,
    fontWeight: 'bold',
    color: Colors.text,
    flex: 1,
  },
  matchScoreBadge: {
    backgroundColor: '#DEF7EC',
    color: '#03543F',
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: BorderRadius.sm,
  },
  progressBarBackground: {
    height: 8,
    backgroundColor: '#E2E8F0',
    borderRadius: 4,
    marginVertical: Spacing.xs,
    overflow: 'hidden',
  },
  progressBarFill: {
    height: '100%',
    backgroundColor: Colors.primary,
    borderRadius: 4,
  },
  sectionHeading: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
    color: Colors.textMuted,
    marginTop: Spacing.xs,
    marginBottom: 4,
  },
  chipsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
  },
  missingSkillChip: {
    backgroundColor: '#FEF3C7',
    borderWidth: 1,
    borderColor: '#FCD34D',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  missingSkillText: {
    fontSize: Typography.fontSize.xs,
    color: '#92400E',
    fontWeight: '500',
  },
  coveredSkillChip: {
    backgroundColor: '#ECFDF5',
    borderWidth: 1,
    borderColor: '#A7F3D0',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  coveredSkillText: {
    fontSize: Typography.fontSize.xs,
    color: '#065F46',
    fontWeight: '500',
  },
  roadmapStep: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: Spacing.sm,
    marginTop: Spacing.sm,
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
    paddingTop: Spacing.xs,
  },
  stepNumberBadge: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: Colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepNumberText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: 'bold',
  },
  stepContent: {
    flex: 1,
  },
  stepTitle: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
    color: Colors.text,
  },
  stepMeta: {
    fontSize: 11,
    color: Colors.textMuted,
    marginTop: 2,
  },
  mentorItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: Spacing.sm,
    borderTopWidth: 1,
    borderTopColor: '#F1F5F9',
    paddingTop: Spacing.xs,
  },
  mentorInfo: {
    flex: 1,
  },
  mentorName: {
    fontSize: Typography.fontSize.xs,
    fontWeight: 'bold',
    color: Colors.text,
  },
  mentorRole: {
    fontSize: 11,
    color: Colors.textMuted,
  },
  connectButton: {
    backgroundColor: Colors.primary,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: BorderRadius.sm,
  },
  connectButtonText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: 'bold',
  },
  evidenceAuditBar: {
    backgroundColor: '#F1F5F9',
    padding: Spacing.sm,
    borderRadius: BorderRadius.sm,
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
  },
  evidenceTitle: {
    fontSize: 11,
    fontWeight: 'bold',
    color: Colors.textMuted,
    marginBottom: 2,
  },
  evidenceItem: {
    fontSize: 10,
    color: '#64748B',
  },
  loadingBubble: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
    padding: Spacing.md,
    alignSelf: 'flex-start',
  },
  loadingText: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textMuted,
    fontStyle: 'italic',
  },
  promptSuggestions: {
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.xs,
    backgroundColor: Colors.card,
    borderTopWidth: 1,
    borderTopColor: Colors.borderLight,
  },
  suggestionPill: {
    backgroundColor: '#F1F5F9',
    borderRadius: BorderRadius.full,
    paddingHorizontal: Spacing.md,
    paddingVertical: 6,
    marginRight: Spacing.xs,
  },
  suggestionText: {
    fontSize: Typography.fontSize.xs,
    color: Colors.primary,
    fontWeight: '500',
  },
  inputBar: {
    flexDirection: 'row',
    padding: Spacing.md,
    backgroundColor: Colors.card,
    borderTopWidth: 1,
    borderTopColor: Colors.border,
    alignItems: 'center',
    gap: Spacing.sm,
  },
  input: {
    flex: 1,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
  },
  sendButton: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
  },
  sendButtonDisabled: {
    opacity: 0.5,
  },
  sendButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
    fontSize: Typography.fontSize.sm,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.6)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: Spacing.lg,
  },
  modalCard: {
    width: '100%',
    backgroundColor: '#FFFFFF',
    borderRadius: BorderRadius.lg,
    padding: Spacing.lg,
    elevation: 8,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
  },
  modalAlertHeader: {
    marginBottom: Spacing.md,
  },
  modalAlertBadge: {
    color: '#DC2626',
    fontWeight: 'bold',
    fontSize: Typography.fontSize.xs,
    letterSpacing: 0.5,
  },
  ruleNotice: {
    fontSize: Typography.fontSize.xs,
    color: Colors.textMuted,
    marginTop: 2,
  },
  modalPrompt: {
    fontSize: Typography.fontSize.sm,
    color: Colors.text,
    lineHeight: 20,
    marginBottom: Spacing.md,
  },
  approvalDetailBox: {
    backgroundColor: '#F8FAFC',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    borderRadius: BorderRadius.md,
    padding: Spacing.md,
    marginBottom: Spacing.lg,
  },
  approvalDetailLabel: {
    fontSize: 10,
    fontWeight: 'bold',
    color: Colors.textMuted,
    textTransform: 'uppercase',
  },
  approvalDetailVal: {
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
    color: Colors.text,
    marginBottom: 6,
  },
  modalActionButtons: {
    flexDirection: 'row',
    gap: Spacing.md,
  },
  modalButton: {
    flex: 1,
    paddingVertical: Spacing.md,
    borderRadius: BorderRadius.md,
    alignItems: 'center',
  },
  rejectButton: {
    backgroundColor: '#F1F5F9',
  },
  rejectButtonText: {
    color: '#475569',
    fontWeight: '600',
    fontSize: Typography.fontSize.sm,
  },
  approveButton: {
    backgroundColor: '#10B981',
  },
  approveButtonText: {
    color: '#FFFFFF',
    fontWeight: 'bold',
    fontSize: Typography.fontSize.sm,
  },
});
