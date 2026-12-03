/**
 * MSGI One — Shared Authenticated API Client
 * Wraps all backend requests with Bearer JWT injection, MSGI standard envelope unwrapping,
 * timeout handling, and structured error propagation.
 */

import { Platform } from 'react-native';
import { supabase, isSupabaseConfigured, getDevSession } from './supabase';
import {
  StandardEnvelope,
  UserProfileResponse,
  UserUpdateRequest,
  UserOnboardingRequest,
  PublicUserProfileResponse,
} from '../types/auth';

// Android emulator routes host machine loopback to 10.0.2.2; iOS and Web use localhost
const DEFAULT_API_BASE = Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://localhost:8000';
export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || DEFAULT_API_BASE;

export class ApiError extends Error {
  code: string;
  status: number;
  details?: Record<string, unknown> | null;

  constructor(message: string, code: string = 'API_ERROR', status: number = 500, details?: Record<string, unknown> | null) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

interface RequestOptions extends RequestInit {
  timeoutMs?: number;
}

export async function request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
  const { timeoutMs = 15000, ...fetchOptions } = options;

  // Retrieve current active Supabase or local dev session
  let token: string | undefined;
  if (isSupabaseConfigured) {
    const { data: sessionData } = await supabase.auth.getSession();
    token = sessionData.session?.access_token;
  } else {
    const devSession = await getDevSession();
    token = devSession?.access_token;
  }

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE_URL}${endpoint}`;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...fetchOptions,
      headers,
      signal: controller.signal,
    });

    clearTimeout(timeoutId);

    const data: StandardEnvelope<T> = await response.json().catch(() => null);

    if (!response.ok) {
      const errorCode = data?.error?.code || `HTTP_${response.status}`;
      const errorMessage = data?.error?.message || response.statusText || 'Unknown server error occurred';
      throw new ApiError(errorMessage, errorCode, response.status, data?.error?.details);
    }

    if (data && data.status === 'error') {
      throw new ApiError(
        data.error?.message || 'Operation failed',
        data.error?.code || 'OPERATION_FAILED',
        response.status,
        data.error?.details
      );
    }

    return (data?.data ?? data) as T;
  } catch (error: any) {
    clearTimeout(timeoutId);

    if (error instanceof ApiError) {
      throw error;
    }

    if (error.name === 'AbortError') {
      throw new ApiError('Request timed out after 15 seconds', 'TIMEOUT_ERROR', 408);
    }

    throw new ApiError(
      error.message || 'Network communication error',
      'NETWORK_ERROR',
      0
    );
  }
}

export const api = {
  get: <T>(endpoint: string, options?: RequestOptions) =>
    request<T>(endpoint, { ...options, method: 'GET' }),

  post: <T>(endpoint: string, body?: any, options?: RequestOptions) =>
    request<T>(endpoint, {
      ...options,
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    }),

  patch: <T>(endpoint: string, body?: any, options?: RequestOptions) =>
    request<T>(endpoint, {
      ...options,
      method: 'PATCH',
      body: body ? JSON.stringify(body) : undefined,
    }),

  delete: <T>(endpoint: string, options?: RequestOptions) =>
    request<T>(endpoint, { ...options, method: 'DELETE' }),

  // User Profile Typed Methods
  getMyProfile: () => api.get<UserProfileResponse>('/api/v1/users/me'),
  updateMyProfile: (data: UserUpdateRequest) => api.patch<UserProfileResponse>('/api/v1/users/me', data),
  completeOnboarding: (data: UserOnboardingRequest) => api.post<UserProfileResponse>('/api/v1/users/me/onboard', data),
  getPublicProfile: (userId: string) => api.get<PublicUserProfileResponse>(`/api/v1/users/${userId}`),

  // Module 1: Alumni Network
  searchAlumni: (params: Record<string, any> = {}) => {
    const queryStr = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') queryStr.append(k, String(v));
    });
    const qs = queryStr.toString();
    return api.get<any>(`/api/v1/alumni${qs ? `?${qs}` : ''}`);
  },
  getAlumniDetails: (alumniId: string) => api.get<any>(`/api/v1/alumni/${alumniId}`),
  listAlumniCompanies: (query?: string) =>
    api.get<any[]>(`/api/v1/alumni/companies${query ? `?query=${encodeURIComponent(query)}` : ''}`),
  listMsecStudents: (params: Record<string, any> = {}) => {
    const queryStr = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') queryStr.append(k, String(v));
    });
    const qs = queryStr.toString();
    return api.get<any>(`/api/v1/alumni/msec-students${qs ? `?${qs}` : ''}`);
  },

  // Module 2: CareerBridge
  listJobs: (params: Record<string, any> = {}) => {
    const queryStr = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') queryStr.append(k, String(v));
    });
    const qs = queryStr.toString();
    return api.get<any[]>(`/api/v1/jobs${qs ? `?${qs}` : ''}`);
  },
  getJobDetails: (jobId: string) => api.get<any>(`/api/v1/jobs/${jobId}`),
  listReferrals: () => api.get<any[]>('/api/v1/jobs/referrals'),
  createJob: (payload: {
    title: string;
    company: string;
    location: string;
    country?: string;
    opportunity_type?: string;
    workplace_type?: string;
    description: string;
    requirements?: string[];
    required_skills?: string[];
  }) => api.post<any>('/api/v1/jobs', payload),
  applyToJob: (jobId: string, payload: { resume_url?: string; cover_note?: string }) =>
    api.post<any>(`/api/v1/jobs/${jobId}/applications`, payload),
  getMyApplications: () => api.get<any[]>('/api/v1/me/applications'),

  // Module 3: MentorMatch
  listMentors: (params: Record<string, any> = {}) => {
    const queryStr = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') queryStr.append(k, String(v));
    });
    const qs = queryStr.toString();
    return api.get<any[]>(`/api/v1/mentors${qs ? `?${qs}` : ''}`);
  },
  submitMentorRequest: (payload: { mentor_id: string; topic: string; career_goal: string; message?: string }) =>
    api.post<any>('/api/v1/mentor-requests', payload),
  getMyMentorRequests: () => api.get<any[]>('/api/v1/me/mentor-requests'),
  updateMentorRequest: (requestId: string, status: string, notes?: string) =>
    api.patch<any>(`/api/v1/mentor-requests/${requestId}`, { status, mentor_notes: notes }),

  // Module 4: Events & Reunions
  listEvents: (params: Record<string, any> = {}) => {
    const queryStr = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') queryStr.append(k, String(v));
    });
    const qs = queryStr.toString();
    return api.get<any[]>(`/api/v1/events${qs ? `?${qs}` : ''}`);
  },
  registerForEvent: (eventId: string) => api.post<any>(`/api/v1/events/${eventId}/registrations`),
  getMyEventRegistrations: () => api.get<any[]>('/api/v1/me/event-registrations'),
  cancelEventRegistration: (eventId: string) => api.delete<any>(`/api/v1/events/${eventId}/registrations`),

  // Module 5: Global Alumni Connect (P1)
  getGlobalLocations: () => api.get<any[]>('/api/v1/global/locations'),
  getGlobalChapters: () => api.get<any[]>('/api/v1/global/chapters'),
  getGlobalMapPins: (limit: number = 150) => api.get<any[]>(`/api/v1/global/map-pins?limit=${limit}`),

  // Module 6: MSGI AI Command Centre (Phase 3)
  chatWithAI: (prompt: string, sessionId?: string, tone: 'professional' | 'friendly' = 'professional') =>
    api.post<any>('/api/v1/ai/chat', { prompt, session_id: sessionId, tone }),
  triggerAIWorkflow: (prompt: string, sessionId?: string) =>
    api.post<any>('/api/v1/ai/workflows', { prompt, session_id: sessionId }),
  getAIWorkflow: (sessionId: string) => api.get<any>(`/api/v1/ai/workflows/${sessionId}`),
  getPendingApprovals: () => api.get<any[]>('/api/v1/ai/approvals/pending'),
  decideApproval: (approvalId: string, decision: 'approved' | 'rejected', decisionNote?: string) =>
    api.post<any>(`/api/v1/ai/approvals/${approvalId}/decision`, { decision, decision_note: decisionNote }),

  // Module 9: Learning Academy (Phase 4)
  listLearningResources: (params: Record<string, any> = {}) => {
    const qs = new URLSearchParams(params).toString();
    return api.get<any[]>(`/api/v1/learning/resources${qs ? `?${qs}` : ''}`);
  },
  getLearningResource: (resourceId: string) => api.get<any>(`/api/v1/learning/resources/${resourceId}`),
  enrollInCourse: (resourceId: string) => api.post<any>('/api/v1/learning/enrollments', { resource_id: resourceId }),
  getMyLearning: () => api.get<any[]>('/api/v1/learning/me'),
  updateLearningProgress: (enrollmentId: string, progressPercentage: number) =>
    api.patch<any>(`/api/v1/learning/progress/${enrollmentId}`, { progress_percentage: progressPercentage }),

  // Module 10: Communities & Groups (Phase 4)
  listCommunities: (params: Record<string, any> = {}) => {
    const qs = new URLSearchParams(params).toString();
    return api.get<any[]>(`/api/v1/communities${qs ? `?${qs}` : ''}`);
  },
  getCommunity: (communityId: string) => api.get<any>(`/api/v1/communities/${communityId}`),
  joinCommunity: (communityId: string) => api.post<any>(`/api/v1/communities/${communityId}/join`),
  leaveCommunity: (communityId: string) => api.delete<any>(`/api/v1/communities/${communityId}/join`),
  getMyCommunities: () => api.get<any[]>('/api/v1/communities/me'),
  moderateCommunityMembership: (communityId: string, membershipId: string, status: 'active' | 'rejected') =>
    api.patch<any>(`/api/v1/communities/${communityId}/memberships/${membershipId}`, { status }),

  // Module 12: Institutional Administration (Phase 4)
  getPendingVerifications: () => api.get<any[]>('/api/v1/admin/verifications'),
  decideVerification: (requestId: string, decision: 'approved' | 'rejected', reviewNotes?: string) =>
    api.post<any>(`/api/v1/admin/verifications/${requestId}/decision`, { decision, review_notes: reviewNotes }),
  getAdminSummary: () => api.get<any>('/api/v1/admin/summary'),
  getAdminAuditLogs: () => api.get<any[]>('/api/v1/admin/audit-logs'),
  getAdminUsers: () => api.get<any[]>('/api/v1/admin/users'),
  assignUserRole: (userId: string, role: 'student' | 'alumni' | 'admin') =>
    api.post<any>(`/api/v1/admin/users/${userId}/role`, { role }),

  // Realtime In-App Notifications (Phase 4)
  getNotifications: () => api.get<any[]>('/api/v1/notifications'),
  getUnreadNotificationCount: () => api.get<{ unread_count: number }>('/api/v1/notifications/unread-count'),
  markNotificationAsRead: (notificationId: string) => api.patch<any>(`/api/v1/notifications/${notificationId}/read`),
  markAllNotificationsAsRead: () => api.post<{ marked_read: number }>('/api/v1/notifications/read-all'),

  // Extended P1 Modules: Projects, Startups, Impact
  listProjects: (skill?: string) => api.get<any[]>(`/api/v1/projects${skill ? `?skill=${skill}` : ''}`),
  getProject: (projectId: string) => api.get<any>(`/api/v1/projects/${projectId}`),
  joinProject: (projectId: string) => api.post<any>(`/api/v1/projects/${projectId}/join-requests`),
  getMyProjects: () => api.get<any[]>('/api/v1/projects/me'),

  listStartups: (params: Record<string, any> = {}) => {
    const qs = new URLSearchParams(params).toString();
    return api.get<any[]>(`/api/v1/startups${qs ? `?${qs}` : ''}`);
  },
  getStartup: (startupId: string) => api.get<any>(`/api/v1/startups/${startupId}`),
  requestStartupIntro: (startupId: string, intent: string, message: string) =>
    api.post<any>(`/api/v1/startups/${startupId}/connection-requests`, { intent, message }),

  listImpactProgrammes: () => api.get<any[]>('/api/v1/impact/programmes'),
  getImpactProgramme: (programmeId: string) => api.get<any>(`/api/v1/impact/programmes/${programmeId}`),
  registerVolunteerInterest: (programmeId: string, interestNote: string) =>
    api.post<any>(`/api/v1/impact/programmes/${programmeId}/volunteer-interest`, { interest_note: interestNote }),

  // AI Document Upload & Grounded Analysis
  uploadAiDocument: async (file: File) => {
    let token: string | undefined;
    if (isSupabaseConfigured) {
      const { data: sessionData } = await supabase.auth.getSession();
      token = sessionData.session?.access_token;
    } else {
      const devSession = await getDevSession();
      token = devSession?.access_token;
    }
    const form = new FormData();
    form.append('file', file);
    const resp = await fetch(`${API_BASE_URL}/api/v1/ai/documents/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    });
    const json = await resp.json();
    if (!resp.ok) {
      throw new ApiError(json?.error?.message || json?.detail?.message || 'Upload failed', 'UPLOAD_ERROR', resp.status);
    }
    return json.data;
  },
  analyzeAiDocument: (documentId: string, prompt: string, tone: 'professional' | 'friendly' = 'professional') =>
    api.post<any>(`/api/v1/ai/documents/${documentId}/analyze`, { prompt, tone }, { timeoutMs: 30000 }),

  // Phase 1: Real Member Discovery & Connections
  getDiscoveryMembers: (limit: number = 12) =>
    api.get<any>(`/api/v1/discovery/members?limit=${limit}`),
  connectMember: (targetUserId: string) =>
    api.post<any>(`/api/v1/discovery/connect/${targetUserId}`),
  dismissRecommendation: (targetUserId: string) =>
    api.post<any>(`/api/v1/discovery/dismiss/${targetUserId}`),

  // Phase 1: Resume Workspace
  listResumes: () => api.get<any>('/api/v1/resumes'),
  generateResume: (profile: any, templateId: string = 'classic_ats') =>
    api.post<any>('/api/v1/resumes/generate', { profile, template_id: templateId }, { timeoutMs: 30000 }),
  saveResume: (payload: any) => api.post<any>('/api/v1/resumes', payload),
  updateResume: (resumeId: string, payload: any) => api.patch<any>(`/api/v1/resumes/${resumeId}`, payload),
  regenerateResumeSection: (resumeId: string, section: string) =>
    api.post<any>(`/api/v1/resumes/${resumeId}/regenerate-section`, { section }, { timeoutMs: 30000 }),
  getResumePdfUrl: (resumeId: string) => `${API_BASE_URL}/api/v1/resumes/${resumeId}/export-pdf`,

  // Phase 2: Communities Discussions
  getDiscussionTopics: () => api.get<string[]>('/api/v1/communities/topics'),
  listDiscussionPosts: (params: Record<string, any> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.append(k, String(v));
    });
    const s = qs.toString();
    return api.get<any[]>(`/api/v1/communities/posts${s ? `?${s}` : ''}`);
  },
  createDiscussionPost: (payload: any) => api.post<any>('/api/v1/communities/posts', payload),
  getPostDetail: (postId: string) => api.get<any>(`/api/v1/communities/posts/${postId}`),
  addPostComment: (postId: string, body: string, parentCommentId?: string) =>
    api.post<any>(`/api/v1/communities/posts/${postId}/comments`, { body, parent_comment_id: parentCommentId }),
  votePost: (postId: string, direction: -1 | 0 | 1) =>
    api.post<any>(`/api/v1/communities/posts/${postId}/vote`, { direction }),
  votePoll: (postId: string, optionId: string) =>
    api.post<any>(`/api/v1/communities/posts/${postId}/poll-vote`, { option_id: optionId }),
  toggleSavePost: (postId: string) => api.post<any>(`/api/v1/communities/posts/${postId}/save`),
  reportPost: (postId: string, reason: string) =>
    api.post<any>(`/api/v1/communities/posts/${postId}/report`, { reason }),
  aiAssistPost: (title: string, body: string, postId?: string) =>
    api.post<any>('/api/v1/communities/posts/ai-assist', { title, body, post_id: postId }),

  // Phase 2: Messages & WebRTC Calls
  listConversations: () => api.get<any[]>('/api/v1/messages/conversations'),
  createConversation: (participantIds: string[], title?: string, participantNames?: Record<string, string>) =>
    api.post<any>('/api/v1/messages/conversations', {
      participant_ids: participantIds,
      title,
      participant_names: participantNames || {},
    }),
  getConversationMessages: (convId: string) => api.get<any[]>(`/api/v1/messages/conversations/${convId}/messages`),
  sendMessage: (convId: string, body: string, attachment?: { name: string; type: string; url: string }) =>
    api.post<any>(`/api/v1/messages/conversations/${convId}/messages`, { body, attachment }),
  markConversationRead: (convId: string) => api.post<any>(`/api/v1/messages/conversations/${convId}/read`),
  listCallHistory: (convId: string) => api.get<any[]>(`/api/v1/messages/conversations/${convId}/calls`),
  recordCallEvent: (convId: string, callType: 'audio' | 'video', status: 'started' | 'ended' | 'missed' | 'scheduled') =>
    api.post<any>(`/api/v1/messages/conversations/${convId}/calls`, { call_type: callType, status }),
  setPresence: (presence: 'online' | 'busy' | 'offline') => api.post<any>('/api/v1/messages/presence', { presence }),
  blockUser: (targetUserId: string) => api.post<any>(`/api/v1/messages/block/${targetUserId}`),

  // Phase 3: External Learning Discovery & AI Advisor
  searchExternalCourses: (params: Record<string, any> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.append(k, String(v));
    });
    const s = qs.toString();
    return api.get<any>(`/api/v1/learning/external${s ? `?${s}` : ''}`);
  },
  toggleCourseBookmark: (courseId: string) => api.post<any>(`/api/v1/learning/bookmarks/${courseId}`),
  getLearningAdvisor: (goal: string) =>
    api.post<any>('/api/v1/learning/advisor', { goal }, { timeoutMs: 30000 }),

  // Phase 4: Global Connect 3D Avatar & Opt-In Location Consent
  getMyAvatar: () => api.get<any>('/api/v1/global/avatar'),
  saveMyAvatar: (payload: any) => request<any>('/api/v1/global/avatar', { method: 'PUT', body: JSON.stringify(payload) }),
  getLocationPreferences: () => api.get<any>('/api/v1/global/location-preferences'),
  saveLocationPreferences: (payload: any) =>
    request<any>('/api/v1/global/location-preferences', { method: 'PUT', body: JSON.stringify(payload) }),

  // Phase 5: Goal-to-Outcome Orchestration
  runGoalToOutcome: (goal: string, targetRole?: string) =>
    api.post<any>('/api/v1/ai/goal-to-outcome', { goal, target_role: targetRole }, { timeoutMs: 30000 }),
};
