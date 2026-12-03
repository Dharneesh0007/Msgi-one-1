import React, { useState } from 'react';
import {
  View,
  ScrollView,
  Modal,
  TouchableOpacity,
  RefreshControl,
  StyleSheet,
  useWindowDimensions,
} from 'react-native';
import { Platform } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { Colors, Spacing, Layout } from '../../constants/theme';
import { SidebarNav } from '../dashboard/SidebarNav';
import { ModuleHeader } from './ModuleHeader';
import { ThreeAmbientBackdrop } from '../three/ThreeAmbientBackdrop';
import { navigateToSidebarModule } from '../../lib/navigation';

interface ModulePageLayoutProps {
  activeNavId: string;
  title: string;
  subtitle?: string;
  icon?: string;
  rightSlot?: React.ReactNode;
  children: React.ReactNode;
  scrollable?: boolean;
  refreshing?: boolean;
  onRefresh?: () => void;
}

export function ModulePageLayout({
  activeNavId,
  title,
  subtitle,
  icon,
  rightSlot,
  children,
  scrollable = true,
  refreshing = false,
  onRefresh,
}: ModulePageLayoutProps) {
  const router = useRouter();
  const { width } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const isDesktop = width >= 960;
  const [drawerOpen, setDrawerOpen] = useState(false);

  const handleSelectNav = (id: string) => {
    navigateToSidebarModule(router, id);
  };

  return (
    <View style={[styles.shell, !isDesktop && { paddingTop: insets.top }]}>
      {isDesktop && <SidebarNav activeId={activeNavId} onSelect={handleSelectNav} />}

      <Modal
        visible={drawerOpen && !isDesktop}
        transparent
        animationType="fade"
        onRequestClose={() => setDrawerOpen(false)}
      >
        <View style={styles.drawerBackdrop}>
          <SidebarNav
            activeId={activeNavId}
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

      <View
        style={[
          styles.main,
          Platform.OS === 'web'
            ? ({
                backgroundImage:
                  'radial-gradient(at 0% 0%, rgba(26, 54, 93, 0.06) 0px, transparent 52%), radial-gradient(at 100% 0%, rgba(212, 175, 55, 0.07) 0px, transparent 48%), linear-gradient(180deg, #F1F5FB 0%, #EBF1F9 100%)',
              } as any)
            : undefined,
        ]}
      >
        <ThreeAmbientBackdrop />
        <ModuleHeader
          title={title}
          subtitle={subtitle}
          icon={icon}
          rightSlot={rightSlot}
          showMenuButton={!isDesktop}
          onOpenMenu={() => setDrawerOpen(true)}
        />

        {scrollable ? (
          <ScrollView
            style={styles.scroll}
            contentContainerStyle={styles.scrollContent}
            refreshControl={
              onRefresh ? (
                <RefreshControl
                  refreshing={refreshing}
                  onRefresh={onRefresh}
                  colors={[Colors.primary]}
                />
              ) : undefined
            }
          >
            {children}
          </ScrollView>
        ) : (
          <View style={styles.nonScrollContent}>{children}</View>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  shell: {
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
  main: {
    flex: 1,
    backgroundColor: '#F4F7FB',
  },
  scroll: {
    flex: 1,
  },
  scrollContent: {
    padding: Spacing.md,
    paddingBottom: Spacing.xxl,
    width: '100%',
    maxWidth: Layout.maxContentWidth,
    alignSelf: 'center',
  },
  nonScrollContent: {
    flex: 1,
    width: '100%',
    maxWidth: Layout.maxContentWidth,
    alignSelf: 'center',
  },
});
