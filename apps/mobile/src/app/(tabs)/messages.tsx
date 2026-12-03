/**
 * MSGI One — Dedicated Messages & Real-Time Audio/Video Calls Workspace
 * Two-panel responsive layout preserving the MSGI One navy/white/gold identity.
 * Real-time messaging via WebSocket + real peer-to-peer WebRTC audio/video/screen-share.
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
  useWindowDimensions,
} from 'react-native';
import { api, API_BASE_URL } from '@/lib/api';
import { getDevSession, isSupabaseConfigured, supabase } from '@/lib/supabase';
import { useAuth } from '@/context/AuthContext';
import { Colors, Typography, Spacing, BorderRadius } from '@/constants/theme';
import { ModulePageLayout } from '@/components/ui/ModulePageLayout';
import { EmptyState, StatusBadge } from '@/components/ui/DesignSystem';

export default function MessagesScreen() {
  const { user } = useAuth();
  const { width } = useWindowDimensions();
  const isWide = width >= 820;

  const [conversations, setConversations] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [selectedConv, setSelectedConv] = useState<any | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [callHistory, setCallHistory] = useState<any[]>([]);
  const [composer, setComposer] = useState('');
  const [attachmentUrl, setAttachmentUrl] = useState('');
  const [showAttach, setShowAttach] = useState(false);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [wsStatus, setWsStatus] = useState<'connecting' | 'connected' | 'disconnected'>('disconnected');

  // WebRTC call state
  const [callState, setCallState] = useState<'idle' | 'calling' | 'incoming' | 'connected' | 'error'>('idle');
  const [callType, setCallType] = useState<'audio' | 'video'>('video');
  const [callError, setCallError] = useState<string | null>(null);
  const [incomingOffer, setIncomingOffer] = useState<any | null>(null);
  const [micMuted, setMicMuted] = useState(false);
  const [camOff, setCamOff] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const pcRef = useRef<any>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const localVideoRef = useRef<HTMLVideoElement | null>(null);
  const remoteVideoRef = useRef<HTMLVideoElement | null>(null);

  const loadConversations = useCallback(async () => {
    try {
      const list = await api.listConversations();
      const arr = Array.isArray(list) ? list : [];
      setConversations(arr);
      if (arr.length > 0 && !selectedConv) {
        setSelectedConv(arr[0]);
      }
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }, [selectedConv]);

  const loadThread = useCallback(async (convId: string) => {
    try {
      const [msgs, calls] = await Promise.all([
        api.getConversationMessages(convId),
        api.listCallHistory(convId),
      ]);
      setMessages(Array.isArray(msgs) ? msgs : []);
      setCallHistory(Array.isArray(calls) ? calls : []);
      await api.markConversationRead(convId);
      setConversations((prev) =>
        prev.map((c) => (c.id === convId ? { ...c, unread_count: 0 } : c))
      );
    } catch {
      setMessages([]);
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  useEffect(() => {
    if (selectedConv?.id) {
      loadThread(selectedConv.id);
    }
  }, [selectedConv?.id, loadThread]);

  const cleanupCall = useCallback(() => {
    if (pcRef.current) {
      try {
        pcRef.current.close();
      } catch {
        // ignore
      }
      pcRef.current = null;
    }
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((t) => t.stop());
      localStreamRef.current = null;
    }
    setCallState('idle');
    setIncomingOffer(null);
    setMicMuted(false);
    setCamOff(false);
  }, []);

  // Connect real-time WebSocket for messages & WebRTC signaling
  useEffect(() => {
    if (Platform.OS !== 'web') return;
    let closed = false;

    async function connectWs() {
      let token: string | undefined;
      if (isSupabaseConfigured) {
        const { data } = await supabase.auth.getSession();
        token = data.session?.access_token;
      } else {
        const dev = await getDevSession();
        token = dev?.access_token;
      }
      if (!token || closed) return;

      const wsBase = API_BASE_URL.replace(/^http/, 'ws');
      setWsStatus('connecting');
      const ws = new WebSocket(`${wsBase}/api/v1/messages/ws?token=${encodeURIComponent(token)}`);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!closed) setWsStatus('connected');
      };
      ws.onclose = () => {
        if (!closed) setWsStatus('disconnected');
      };
      ws.onmessage = async (evt) => {
        try {
          const payload = JSON.parse(evt.data);
          if (payload.type === 'new_message' && payload.data) {
            const msg = payload.data;
            if (msg.conversation_id === selectedConv?.id) {
              setMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]));
            }
            loadConversations();
          } else if (payload.type === 'call_offer') {
            setIncomingOffer(payload);
            setCallType(payload.call_type || 'video');
            setCallState('incoming');
          } else if (payload.type === 'call_answer' && pcRef.current && payload.sdp) {
            await pcRef.current.setRemoteDescription(new RTCSessionDescription(payload.sdp));
            setCallState('connected');
          } else if (payload.type === 'ice_candidate' && pcRef.current && payload.candidate) {
            await pcRef.current.addIceCandidate(new RTCIceCandidate(payload.candidate));
          } else if (payload.type === 'call_hangup' || payload.type === 'call_reject') {
            cleanupCall();
          }
        } catch {
          // ignore malformed WS frames
        }
      };
    }

    connectWs();
    return () => {
      closed = true;
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [selectedConv?.id, loadConversations, cleanupCall]);

  const targetParticipantId = useMemo(() => {
    if (!selectedConv || !user) return null;
    return (selectedConv.participant_ids || []).find((pid: string) => pid !== user.id) || null;
  }, [selectedConv, user]);

  const createPeerConnection = (peerUserId: string) => {
    const pc = new RTCPeerConnection({
      iceServers: [{ urls: 'stun:stun.l.google.com:19302' }],
    });
    pc.onicecandidate = (event) => {
      if (event.candidate && wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: 'ice_candidate',
            target_user_id: peerUserId,
            conversation_id: selectedConv?.id,
            candidate: event.candidate,
          })
        );
      }
    };
    pc.ontrack = (event) => {
      if (remoteVideoRef.current && event.streams?.[0]) {
        remoteVideoRef.current.srcObject = event.streams[0];
      }
    };
    pc.onconnectionstatechange = () => {
      if (pc.connectionState === 'failed' || pc.connectionState === 'disconnected') {
        setCallError('Peer connection interrupted.');
      }
    };
    pcRef.current = pc;
    return pc;
  };

  const startCall = async (mode: 'audio' | 'video') => {
    if (Platform.OS !== 'web' || typeof navigator === 'undefined' || !navigator.mediaDevices) {
      setCallError('Audio/video calling requires a WebRTC-capable browser with camera/microphone permissions.');
      setCallState('error');
      return;
    }
    if (!targetParticipantId || !selectedConv) return;
    setCallError(null);
    setCallType(mode);
    setCallState('calling');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
        video: mode === 'video',
      });
      localStreamRef.current = stream;
      if (localVideoRef.current) {
        localVideoRef.current.srcObject = stream;
      }
      const pc = createPeerConnection(targetParticipantId);
      stream.getTracks().forEach((track) => pc.addTrack(track, stream));
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);

      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: 'call_offer',
            target_user_id: targetParticipantId,
            conversation_id: selectedConv.id,
            call_type: mode,
            sdp: offer,
          })
        );
      }
      await api.recordCallEvent(selectedConv.id, mode, 'started');
      loadThread(selectedConv.id);
    } catch (err: any) {
      setCallError(err?.message || 'Camera/microphone permission denied or unavailable.');
      setCallState('error');
    }
  };

  const acceptIncomingCall = async () => {
    if (!incomingOffer || !navigator.mediaDevices) return;
    setCallError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
        video: incomingOffer.call_type === 'video',
      });
      localStreamRef.current = stream;
      if (localVideoRef.current) localVideoRef.current.srcObject = stream;

      const pc = createPeerConnection(incomingOffer.from_user_id);
      stream.getTracks().forEach((t) => pc.addTrack(t, stream));
      await pc.setRemoteDescription(new RTCSessionDescription(incomingOffer.sdp));
      const answer = await pc.createAnswer();
      await pc.setLocalDescription(answer);

      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: 'call_answer',
            target_user_id: incomingOffer.from_user_id,
            conversation_id: incomingOffer.conversation_id,
            sdp: answer,
          })
        );
      }
      setCallState('connected');
      setIncomingOffer(null);
    } catch (err: any) {
      setCallError(err?.message || 'Failed to answer call.');
      setCallState('error');
    }
  };

  const hangupCall = async () => {
    if (targetParticipantId && wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'call_hangup',
          target_user_id: targetParticipantId,
          conversation_id: selectedConv?.id,
        })
      );
    }
    if (selectedConv?.id && callState !== 'idle') {
      await api.recordCallEvent(selectedConv.id, callType, 'ended').catch(() => {});
    }
    cleanupCall();
  };

  const toggleMic = () => {
    const next = !micMuted;
    localStreamRef.current?.getAudioTracks().forEach((t) => {
      t.enabled = !next;
    });
    setMicMuted(next);
  };

  const toggleCam = () => {
    const next = !camOff;
    localStreamRef.current?.getVideoTracks().forEach((t) => {
      t.enabled = !next;
    });
    setCamOff(next);
  };

  const handleSend = async () => {
    if (!selectedConv?.id || !composer.trim()) return;
    setSending(true);
    try {
      const attachment = attachmentUrl.trim()
        ? { name: attachmentUrl.trim().split('/').pop() || 'attachment', type: 'link', url: attachmentUrl.trim() }
        : undefined;
      const sent = await api.sendMessage(selectedConv.id, composer.trim(), attachment);
      setMessages((prev) => (prev.some((m) => m.id === sent.id) ? prev : [...prev, sent]));
      setComposer('');
      setAttachmentUrl('');
      setShowAttach(false);
    } finally {
      setSending(false);
    }
  };

  const filteredConvs = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return conversations;
    return conversations.filter((c) => (c.title || '').toLowerCase().includes(q));
  }, [conversations, search]);

  return (
    <ModulePageLayout
      activeNavId="messages"
      title="Messages"
      subtitle="Direct & group conversations with real-time WebRTC audio and video calls."
    >
      <View style={[styles.splitContainer, !isWide && styles.splitColumn]}>
        {/* Left Panel: Conversations */}
        <View style={[styles.leftPanel, !isWide && styles.leftPanelMobile]}>
          <View style={styles.wsRow}>
            <Text style={styles.panelTitle}>Conversations</Text>
            <StatusBadge
              label={wsStatus === 'connected' ? 'Live' : wsStatus === 'connecting' ? 'Connecting' : 'Offline'}
              tone={wsStatus === 'connected' ? 'success' : 'muted'}
            />
          </View>
          <TextInput
            style={styles.searchInput}
            placeholder="Search conversations..."
            placeholderTextColor={Colors.textMuted}
            value={search}
            onChangeText={setSearch}
          />
          {loading ? (
            <ActivityIndicator color={Colors.primary} style={{ marginTop: Spacing.md }} />
          ) : filteredConvs.length === 0 ? (
            <EmptyState title="No conversations" description="Start a chat from Alumni Network or MentorMatch." />
          ) : (
            <ScrollView style={{ maxHeight: isWide ? 520 : 210 }}>
              {filteredConvs.map((c) => {
                const active = selectedConv?.id === c.id;
                return (
                  <TouchableOpacity
                    key={c.id}
                    style={[styles.convItem, active && styles.convItemActive]}
                    onPress={() => setSelectedConv(c)}
                  >
                    <View style={styles.convHeader}>
                      <Text style={styles.convTitle} numberOfLines={1}>
                        {c.is_group ? '👥 ' : ''}{c.title}
                      </Text>
                      {c.unread_count > 0 && (
                        <View style={styles.unreadBadge}>
                          <Text style={styles.unreadText}>{c.unread_count}</Text>
                        </View>
                      )}
                    </View>
                    <Text style={styles.convPreview} numberOfLines={1}>
                      {c.last_message?.body || 'No messages yet'}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </ScrollView>
          )}
        </View>

        {/* Right Panel: Active Thread & Calls */}
        <View style={styles.rightPanel}>
          {!selectedConv ? (
            <EmptyState title="Select a conversation" description="Choose a thread on the left to message or call." />
          ) : (
            <>
              <View style={styles.threadHeader}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.threadTitle}>{selectedConv.title}</Text>
                  <Text style={styles.threadMeta}>
                    {selectedConv.is_group ? 'Group Thread' : `Presence: ${selectedConv.presence || 'offline'}`}
                  </Text>
                </View>
                <View style={styles.callActions}>
                  <TouchableOpacity style={styles.callBtn} onPress={() => startCall('audio')}>
                    <Text style={styles.callBtnText}>📞 Audio</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.callBtnPrimary} onPress={() => startCall('video')}>
                    <Text style={styles.callBtnPrimaryText}>📹 Video</Text>
                  </TouchableOpacity>
                </View>
              </View>

              {/* Active Call / Incoming Call / Error Bar */}
              {callState !== 'idle' && (
                <View style={styles.callPanel}>
                  {callState === 'incoming' && (
                    <View style={styles.incomingRow}>
                      <Text style={styles.callStatusText}>Incoming {callType} call...</Text>
                      <TouchableOpacity style={styles.acceptBtn} onPress={acceptIncomingCall}>
                        <Text style={styles.acceptBtnText}>Accept</Text>
                      </TouchableOpacity>
                      <TouchableOpacity style={styles.hangupBtn} onPress={hangupCall}>
                        <Text style={styles.hangupBtnText}>Decline</Text>
                      </TouchableOpacity>
                    </View>
                  )}
                  {(callState === 'calling' || callState === 'connected') && (
                    <View>
                      <Text style={styles.callStatusText}>
                        {callState === 'calling' ? `Calling (${callType})...` : `Connected (${callType})`}
                      </Text>
                      {Platform.OS === 'web' && callType === 'video' && (
                        <View style={styles.videoGrid}>
                          <video ref={localVideoRef as any} autoPlay muted playsInline style={{ width: 140, height: 95, borderRadius: 8, backgroundColor: '#000' }} />
                          <video ref={remoteVideoRef as any} autoPlay playsInline style={{ width: 200, height: 130, borderRadius: 8, backgroundColor: '#000' }} />
                        </View>
                      )}
                      <View style={styles.callControlsRow}>
                        <TouchableOpacity style={styles.ctrlBtn} onPress={toggleMic}>
                          <Text style={styles.ctrlBtnText}>{micMuted ? 'Unmute Mic' : 'Mute Mic'}</Text>
                        </TouchableOpacity>
                        {callType === 'video' && (
                          <TouchableOpacity style={styles.ctrlBtn} onPress={toggleCam}>
                            <Text style={styles.ctrlBtnText}>{camOff ? 'Camera On' : 'Camera Off'}</Text>
                          </TouchableOpacity>
                        )}
                        <TouchableOpacity style={styles.hangupBtn} onPress={hangupCall}>
                          <Text style={styles.hangupBtnText}>Leave Call</Text>
                        </TouchableOpacity>
                      </View>
                    </View>
                  )}
                  {callState === 'error' && callError && (
                    <View style={styles.incomingRow}>
                      <Text style={[styles.callStatusText, { color: '#B91C1C' }]}>{callError}</Text>
                      <TouchableOpacity style={styles.ctrlBtn} onPress={cleanupCall}>
                        <Text style={styles.ctrlBtnText}>Dismiss</Text>
                      </TouchableOpacity>
                    </View>
                  )}
                </View>
              )}

              {/* Message History */}
              <ScrollView style={styles.messagesList}>
                {messages.map((m) => {
                  const isMine = m.sender_id === user?.id;
                  return (
                    <View key={m.id} style={[styles.msgBubble, isMine ? styles.msgMine : styles.msgTheirs]}>
                      <Text style={styles.msgSender}>{m.sender_name}</Text>
                      <Text style={[styles.msgBody, isMine && { color: '#FFFFFF' }]}>{m.body}</Text>
                      {m.attachment?.url && (
                        <Text style={[styles.msgAttach, isMine && { color: Colors.accent }]}>
                          📎 {m.attachment.name}: {m.attachment.url}
                        </Text>
                      )}
                      <Text style={[styles.msgTime, isMine && { color: 'rgba(255,255,255,0.7)' }]}>
                        {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </Text>
                    </View>
                  );
                })}
                {callHistory.length > 0 && (
                  <Text style={styles.callHistoryNote}>
                    Recent call log: {callHistory[0].call_type} ({callHistory[0].status})
                  </Text>
                )}
              </ScrollView>

              {/* Composer */}
              {showAttach && (
                <TextInput
                  style={styles.attachInput}
                  placeholder="Optional image or document URL..."
                  placeholderTextColor={Colors.textMuted}
                  value={attachmentUrl}
                  onChangeText={setAttachmentUrl}
                />
              )}
              <View style={styles.composerRow}>
                <TouchableOpacity style={styles.attachBtn} onPress={() => setShowAttach(!showAttach)}>
                  <Text style={styles.attachBtnText}>📎</Text>
                </TouchableOpacity>
                <TextInput
                  style={styles.composerInput}
                  placeholder="Write a message..."
                  placeholderTextColor={Colors.textMuted}
                  value={composer}
                  onChangeText={setComposer}
                  onSubmitEditing={handleSend}
                />
                <TouchableOpacity style={styles.sendBtn} onPress={handleSend} disabled={sending || !composer.trim()}>
                  <Text style={styles.sendBtnText}>{sending ? '...' : 'Send'}</Text>
                </TouchableOpacity>
              </View>
            </>
          )}
        </View>
      </View>
    </ModulePageLayout>
  );
}

const styles = StyleSheet.create({
  splitContainer: {
    flexDirection: 'row',
    gap: Spacing.md,
    minHeight: 540,
  },
  splitColumn: {
    flexDirection: 'column',
  },
  leftPanel: {
    width: 280,
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: Spacing.md,
  },
  leftPanelMobile: {
    width: '100%',
  },
  rightPanel: {
    flex: 1,
    backgroundColor: Colors.card,
    borderRadius: BorderRadius.lg,
    borderWidth: 1,
    borderColor: Colors.border,
    padding: Spacing.md,
    justifyContent: 'space-between',
  },
  wsRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: Spacing.sm },
  panelTitle: { fontSize: Typography.fontSize.lg, fontWeight: "700", color: Colors.primary },
  searchInput: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 8,
    marginBottom: Spacing.sm,
    fontSize: Typography.fontSize.sm,
  },
  convItem: {
    padding: Spacing.sm,
    borderRadius: BorderRadius.md,
    borderWidth: 1,
    borderColor: Colors.borderLight,
    marginBottom: Spacing.xs,
  },
  convItemActive: {
    backgroundColor: '#EBF2FA',
    borderColor: Colors.primary,
  },
  convHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  convTitle: { fontSize: Typography.fontSize.sm, fontWeight: "600", color: Colors.primary, flex: 1 },
  convPreview: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, marginTop: 2 },
  unreadBadge: {
    backgroundColor: Colors.accent,
    borderRadius: BorderRadius.full,
    paddingHorizontal: 6,
    paddingVertical: 1,
  },
  unreadText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  threadHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
    paddingBottom: Spacing.sm,
    marginBottom: Spacing.sm,
  },
  threadTitle: { fontSize: Typography.fontSize.lg, fontWeight: "700", color: Colors.primary },
  threadMeta: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary },
  callActions: { flexDirection: 'row', gap: Spacing.xs },
  callBtn: {
    borderWidth: 1,
    borderColor: Colors.primary,
    borderRadius: BorderRadius.sm,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
  },
  callBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  callBtnPrimary: {
    backgroundColor: Colors.accent,
    borderRadius: BorderRadius.sm,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
  },
  callBtnPrimaryText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  callPanel: {
    backgroundColor: '#EBF2FA',
    borderRadius: BorderRadius.md,
    padding: Spacing.sm,
    marginBottom: Spacing.sm,
  },
  incomingRow: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm, flexWrap: 'wrap' },
  callStatusText: { fontSize: Typography.fontSize.sm, fontWeight: '700', color: Colors.primary, flex: 1 },
  videoGrid: { flexDirection: 'row', gap: Spacing.sm, marginVertical: Spacing.xs, flexWrap: 'wrap' },
  callControlsRow: { flexDirection: 'row', gap: Spacing.xs, marginTop: Spacing.xs, flexWrap: 'wrap' },
  ctrlBtn: { backgroundColor: '#FFFFFF', borderWidth: 1, borderColor: Colors.border, borderRadius: BorderRadius.sm, paddingHorizontal: 10, paddingVertical: 6 },
  ctrlBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  acceptBtn: { backgroundColor: '#15803D', borderRadius: BorderRadius.sm, paddingHorizontal: 10, paddingVertical: 6 },
  acceptBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: '#FFFFFF' },
  hangupBtn: { backgroundColor: '#B91C1C', borderRadius: BorderRadius.sm, paddingHorizontal: 10, paddingVertical: 6 },
  hangupBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: '#FFFFFF' },
  messagesList: { flex: 1, maxHeight: 360, marginBottom: Spacing.sm },
  msgBubble: {
    padding: Spacing.sm,
    borderRadius: BorderRadius.md,
    marginBottom: Spacing.xs,
    maxWidth: '82%',
  },
  msgMine: { alignSelf: 'flex-end', backgroundColor: Colors.primary },
  msgTheirs: { alignSelf: 'flex-start', backgroundColor: Colors.background, borderWidth: 1, borderColor: Colors.border },
  msgSender: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.accent, marginBottom: 2 },
  msgBody: { fontSize: Typography.fontSize.sm, color: Colors.text },
  msgAttach: { fontSize: Typography.fontSize.xs, color: Colors.primary, marginTop: 4 },
  msgTime: { color: Colors.textMuted, marginTop: 4, fontSize: 10 },
  callHistoryNote: { fontSize: Typography.fontSize.xs, color: Colors.textMuted, textAlign: 'center', marginVertical: 4 },
  attachInput: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
    marginBottom: Spacing.xs,
    fontSize: Typography.fontSize.xs,
  },
  composerRow: { flexDirection: 'row', alignItems: 'center', gap: Spacing.xs },
  attachBtn: {
    paddingHorizontal: Spacing.sm,
    paddingVertical: 8,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
  },
  attachBtnText: { fontSize: 16 },
  composerInput: {
    flex: 1,
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 8,
    fontSize: Typography.fontSize.sm,
  },
  sendBtn: {
    backgroundColor: Colors.primary,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.md,
    paddingVertical: 10,
  },
  sendBtnText: { fontSize: Typography.fontSize.md, fontWeight: "700", color: '#FFFFFF' },
});
