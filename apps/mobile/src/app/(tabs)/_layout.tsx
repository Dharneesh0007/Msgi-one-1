/**
 * MSGI One — Authenticated Main Tab & Multi-Page Ecosystem Navigator
 * Primary mobile bottom tabs + hidden direct routes for all 12 institutional modules.
 */

import React from 'react';
import { Tabs } from 'expo-router';
import { Text, Platform, StyleSheet, useWindowDimensions } from 'react-native';
import { Colors, Typography } from '../../constants/theme';

function TabIcon({ name }: { name: string }) {
  const icons: Record<string, string> = {
    dashboard: '🏛️',
    network: '🌐',
    map: '🗺️',
    opportunities: '💼',
    ai: '🤖',
    profile: '👤',
  };

  return <Text style={styles.tabIcon}>{icons[name] || '•'}</Text>;
}

export default function TabLayout() {
  const { width } = useWindowDimensions();
  const isDesktop = width >= 960;

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarLabelStyle: {
          ...Typography.presets.label,
          fontSize: 11,
        },
        tabBarActiveTintColor: Colors.primary,
        tabBarInactiveTintColor: Colors.textMuted,
        tabBarStyle: isDesktop
          ? { display: 'none' }
          : {
              backgroundColor: '#FFFFFF',
              borderTopColor: Colors.border,
              height: Platform.OS === 'ios' ? 88 : 64,
              paddingBottom: Platform.OS === 'ios' ? 24 : 8,
              paddingTop: 8,
            },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: 'Dashboard',
          tabBarLabel: 'Home',
          tabBarIcon: () => <TabIcon name="dashboard" />,
        }}
      />
      <Tabs.Screen
        name="network"
        options={{
          title: 'Network',
          tabBarLabel: 'Network',
          tabBarIcon: () => <TabIcon name="network" />,
        }}
      />
      <Tabs.Screen
        name="map"
        options={{
          title: 'Global Connect',
          tabBarLabel: 'Map',
          tabBarIcon: () => <TabIcon name="map" />,
        }}
      />
      <Tabs.Screen
        name="opportunities"
        options={{
          title: 'CareerBridge',
          tabBarLabel: 'Career',
          tabBarIcon: () => <TabIcon name="opportunities" />,
        }}
      />
      <Tabs.Screen
        name="ai"
        options={{
          title: 'AI Assistant',
          tabBarLabel: 'AI',
          tabBarIcon: () => <TabIcon name="ai" />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: 'Profile',
          tabBarLabel: 'Profile',
          tabBarIcon: () => <TabIcon name="profile" />,
        }}
      />

      {/* Independent Module Pages (navigated via Sidebar & Home shortcuts, hidden from mobile bottom tab bar) */}
      <Tabs.Screen name="mentormatch" options={{ href: null }} />
      <Tabs.Screen name="events" options={{ href: null }} />
      <Tabs.Screen name="innovation-hub" options={{ href: null }} />
      <Tabs.Screen name="startup-hub" options={{ href: null }} />
      <Tabs.Screen name="learning-academy" options={{ href: null }} />
      <Tabs.Screen name="communities" options={{ href: null }} />
      <Tabs.Screen name="social-impact" options={{ href: null }} />
      <Tabs.Screen name="institutional-connect" options={{ href: null }} />
      <Tabs.Screen name="admin-governance" options={{ href: null }} />
      <Tabs.Screen name="alumni-detail" options={{ href: null }} />
      <Tabs.Screen name="company-detail" options={{ href: null }} />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  tabIcon: {
    fontSize: 20,
    marginBottom: 2,
  },
});
