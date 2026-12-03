/**
 * MSGI One — Centralized Three-Role Architecture & Permissions Configuration
 * Approved Account Roles: 'student' | 'alumni' | 'admin'
 */

import { UserRole } from '../types/auth';

export type EffectiveRole = UserRole | 'guest';

export interface NavItemConfig {
  id: string;
  label: string;
  icon: string;
  adminOnly?: boolean;
}

export const SHARED_NAV_DESTINATIONS: NavItemConfig[] = [
  { id: 'home', label: 'Home', icon: '🏠' },
  { id: 'ai', label: 'AI Assistant', icon: '🤖' },
  { id: 'network', label: 'Network', icon: '👥' },
  { id: 'map', label: 'Global Connect', icon: '🌐' },
  { id: 'career', label: 'CareerBridge', icon: '💼' },
  { id: 'mentors', label: 'MentorMatch', icon: '🎓' },
  { id: 'events', label: 'Events & Reunions', icon: '📅' },
  { id: 'startups', label: 'Startup Hub', icon: '🚀' },
  { id: 'learning', label: 'Learning Academy', icon: '📚' },
  { id: 'communities', label: 'Communities', icon: '🤝' },
  { id: 'messages', label: 'Messages', icon: '💬' },
  { id: 'impact', label: 'Social Impact', icon: '🌱' },
  { id: 'institutional', label: 'Institutional Connect', icon: '🏛️' },
];

export const ADMIN_GOVERNANCE_NAV_ITEM: NavItemConfig = {
  id: 'admin-governance',
  label: 'Admin Governance',
  icon: '🛡️',
  adminOnly: true,
};

export function getVisibleNavItems(role: EffectiveRole): NavItemConfig[] {
  if (role === 'admin') {
    return [...SHARED_NAV_DESTINATIONS, ADMIN_GOVERNANCE_NAV_ITEM];
  }
  return SHARED_NAV_DESTINATIONS;
}

export type FeaturePermission =
  | 'discover_alumni'
  | 'discover_students'
  | 'discover_alumni_peers'
  | 'offer_mentorship'
  | 'publish_job_referrals'
  | 'moderate_communities'
  | 'create_institutional_events'
  | 'create_startup_opportunities'
  | 'manage_announcements'
  | 'verify_accounts'
  | 'manage_roles'
  | 'institutional_analytics'
  | 'audit_logs'
  | 'admin_governance';

export const ROLE_PERMISSIONS: Record<UserRole, Record<FeaturePermission, boolean>> = {
  student: {
    discover_alumni: true,
    discover_students: false,
    discover_alumni_peers: false,
    offer_mentorship: false,
    publish_job_referrals: false,
    moderate_communities: false,
    create_institutional_events: false,
    create_startup_opportunities: false,
    manage_announcements: false,
    verify_accounts: false,
    manage_roles: false,
    institutional_analytics: false,
    audit_logs: false,
    admin_governance: false,
  },
  alumni: {
    discover_alumni: true,
    discover_students: true,
    discover_alumni_peers: true,
    offer_mentorship: true,
    publish_job_referrals: true,
    moderate_communities: false,
    create_institutional_events: false,
    create_startup_opportunities: true,
    manage_announcements: false,
    verify_accounts: false,
    manage_roles: false,
    institutional_analytics: false,
    audit_logs: false,
    admin_governance: false,
  },
  admin: {
    discover_alumni: true,
    discover_students: true,
    discover_alumni_peers: true,
    offer_mentorship: true,
    publish_job_referrals: true,
    moderate_communities: true,
    create_institutional_events: true,
    create_startup_opportunities: true,
    manage_announcements: true,
    verify_accounts: true,
    manage_roles: true,
    institutional_analytics: true,
    audit_logs: true,
    admin_governance: true,
  },
};

export function hasPermission(role: EffectiveRole, permission: FeaturePermission): boolean {
  if (role === 'guest') return false;
  return Boolean(ROLE_PERMISSIONS[role]?.[permission]);
}
