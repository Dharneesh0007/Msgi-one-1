import { Router } from 'expo-router';

export const SIDEBAR_ROUTE_MAP: Record<string, string> = {
  home: '/(tabs)',
  ai: '/(tabs)/ai',
  network: '/(tabs)/network',
  map: '/(tabs)/map',
  career: '/(tabs)/opportunities',
  mentors: '/(tabs)/mentormatch',
  events: '/(tabs)/events',
  startups: '/(tabs)/startup-hub',
  learning: '/(tabs)/learning-academy',
  communities: '/(tabs)/communities',
  messages: '/(tabs)/messages',
  impact: '/(tabs)/social-impact',
  institutional: '/(tabs)/institutional-connect',
  'admin-governance': '/(tabs)/admin-governance',
  profile: '/(tabs)/profile',
};

export function navigateToSidebarModule(router: Router, id: string): void {
  const target = SIDEBAR_ROUTE_MAP[id] || '/(tabs)';
  router.push(target as any);
}
