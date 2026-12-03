import React from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ImageBackground,
  Platform,
} from 'react-native';
import { Colors, Typography, Spacing, BorderRadius, Elevation, Glass } from '../../constants/theme';
import { AiCore3D } from '../three/AiCore3D';

const MSEC_CAMPUS_IMAGE = require('../../../assets/msec-campus.jpg');

export function StatCard({
  icon,
  value,
  label,
  tintBg = '#EFF6FF',
}: {
  icon: string;
  value: string;
  label: string;
  tintBg?: string;
}) {
  return (
    <View style={styles.statCard}>
      <View style={[styles.statIconBox, { backgroundColor: tintBg }]}>
        <Text style={styles.statIcon}>{icon}</Text>
      </View>
      <View style={styles.statTextWrap}>
        <Text style={styles.statValue} numberOfLines={1}>
          {value}
        </Text>
        <Text style={styles.statLabel} numberOfLines={1}>
          {label}
        </Text>
      </View>
    </View>
  );
}

export function FeatureBannerCard({ onPressDiscover }: { onPressDiscover: () => void }) {
  const webHeroScrim =
    Platform.OS === 'web'
      ? ({
          backgroundColor: 'transparent',
          backgroundImage:
            'linear-gradient(90deg, rgba(8,22,48,0.88) 0%, rgba(10,28,60,0.68) 55%, rgba(8,22,48,0.32) 100%)',
        } as any)
      : undefined;

  return (
    <ImageBackground
      source={MSEC_CAMPUS_IMAGE}
      style={styles.heroCard}
      imageStyle={styles.heroImage}
      resizeMode="cover"
    >
      <View style={[styles.heroScrim, webHeroScrim]} />
      <View style={styles.heroContent}>
        <Text style={styles.heroTitle}>Meet • Mentor • Grow</Text>
        <Text style={styles.heroSubtitle}>
          with the Global{'\n'}MSGI Community
        </Text>
        <TouchableOpacity
          style={styles.goldCtaButton}
          onPress={onPressDiscover}
          activeOpacity={0.85}
        >
          <Text style={styles.goldCtaText}>Discover Now →</Text>
        </TouchableOpacity>
      </View>
    </ImageBackground>
  );
}

export function AiAssistantCard({ onPressChat }: { onPressChat: () => void }) {
  return (
    <View style={styles.aiCard}>
      <View style={styles.aiHeaderRow}>
        <View style={styles.aiTextCol}>
          <Text style={styles.aiTitle}>MSGI AI Assistant</Text>
          <Text style={styles.aiDesc}>
            Ask anything. I can help you connect, find mentors, jobs, events and more.
          </Text>
        </View>
        <AiCore3D size={58} />
      </View>

      <TouchableOpacity
        style={styles.goldCtaButton}
        onPress={onPressChat}
        activeOpacity={0.85}
      >
        <Text style={styles.goldCtaText}>Chat with MSGI AI →</Text>
      </TouchableOpacity>
    </View>
  );
}

export interface ProgressStepItem {
  id: string;
  label: string;
  done: boolean;
  onPress: () => void;
}

export function ProgressPanel({
  percent,
  steps,
}: {
  percent: number;
  steps: ProgressStepItem[];
}) {
  return (
    <View style={styles.panelCard}>
      <Text style={styles.panelTitle}>Your Progress</Text>
      <View style={styles.progressBody}>
        <View style={styles.progressRing}>
          <Text style={styles.progressPercent}>{percent}%</Text>
        </View>
        <View style={styles.progressList}>
          {steps.map((step) => (
            <TouchableOpacity
              key={step.id}
              onPress={step.onPress}
              style={styles.progressRow}
              activeOpacity={0.75}
            >
              <Text style={styles.progressDot}>{step.done ? '✓' : '○'}</Text>
              <Text
                style={[styles.progressLabel, step.done && styles.progressLabelDone]}
                numberOfLines={1}
              >
                {step.label}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>
    </View>
  );
}

export interface ActivityFeedItem {
  id: string;
  icon: string;
  title: string;
  time: string;
  onPress?: () => void;
}

export function ActivityFeed({
  items,
  onPressViewAll,
}: {
  items: ActivityFeedItem[];
  onPressViewAll: () => void;
}) {
  return (
    <View style={styles.panelCard}>
      <Text style={styles.panelTitle}>Activity Feed</Text>
      <View style={styles.feedList}>
        {items.map((item) => (
          <TouchableOpacity
            key={item.id}
            onPress={item.onPress}
            disabled={!item.onPress}
            style={styles.feedRow}
            activeOpacity={0.75}
          >
            <View style={styles.feedIconCircle}>
              <Text style={styles.feedIcon}>{item.icon}</Text>
            </View>
            <View style={styles.feedTextCol}>
              <Text style={styles.feedTitle} numberOfLines={2}>
                {item.title}
              </Text>
              <Text style={styles.feedTime}>{item.time}</Text>
            </View>
          </TouchableOpacity>
        ))}
      </View>

      <TouchableOpacity onPress={onPressViewAll} style={styles.viewAllBtn}>
        <Text style={styles.viewAllText}>View All →</Text>
      </TouchableOpacity>
    </View>
  );
}

export interface RecommendationItem {
  id: string;
  icon: string;
  title: string;
  subtitle: string;
  tintBg: string;
  onPress: () => void;
}

export function RecommendationGrid({ items }: { items: RecommendationItem[] }) {
  return (
    <View style={styles.recSection}>
      <Text style={styles.recHeading}>Recommended for You</Text>
      <View style={styles.recGrid}>
        {items.map((item) => (
          <TouchableOpacity
            key={item.id}
            style={styles.recCard}
            onPress={item.onPress}
            activeOpacity={0.8}
          >
            <View style={[styles.recIconBox, { backgroundColor: item.tintBg }]}>
              <Text style={styles.recIcon}>{item.icon}</Text>
            </View>
            <Text style={styles.recTitle} numberOfLines={1}>
              {item.title}
            </Text>
            <Text style={styles.recSubtitle} numberOfLines={2}>
              {item.subtitle}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  statCard: {
    flex: 1,
    minWidth: 132,
    backgroundColor: Glass.background,
    borderRadius: Glass.radius,
    borderWidth: 1,
    borderColor: Glass.border,
    paddingHorizontal: 12,
    paddingVertical: 10,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    ...(Platform.OS === 'web'
      ? ({
          backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.94) 0%, rgba(246,249,255,0.86) 100%)',
          backdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          WebkitBackdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          boxShadow:
            '0 12px 28px -10px rgba(15, 39, 75, 0.14), 0 3px 10px -2px rgba(15, 39, 75, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.95)',
        } as any)
      : Elevation.sm),
  },
  statIconBox: {
    width: 36,
    height: 36,
    borderRadius: 10,
    justifyContent: 'center',
    alignItems: 'center',
  },
  statIcon: {
    fontSize: 17,
  },
  statTextWrap: {
    flex: 1,
  },
  statValue: {
    ...Typography.presets.button,
    fontSize: 16,
    color: Colors.primaryDark,
  },
  statLabel: {
    ...Typography.presets.body,
    fontSize: 11,
    color: Colors.textSecondary,
  },
  heroCard: {
    flex: 1.35,
    minHeight: 196,
    borderRadius: BorderRadius.lg,
    overflow: 'hidden',
    justifyContent: 'flex-end',
    backgroundColor: Colors.primaryDark,
    ...(Platform.OS === 'web'
      ? ({
          boxShadow:
            '0 20px 44px -14px rgba(8, 22, 48, 0.42), 0 6px 16px -4px rgba(8, 22, 48, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.25)',
        } as any)
      : Elevation.md),
  },
  heroImage: {
    borderRadius: BorderRadius.lg,
  },
  heroScrim: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(8, 22, 48, 0.65)',
  },
  heroContent: {
    padding: Spacing.lg,
    gap: 6,
  },
  heroTitle: {
    ...Typography.presets.displayHeading,
    fontSize: 22,
    lineHeight: 28,
    color: '#FFFFFF',
  },
  heroSubtitle: {
    ...Typography.presets.body,
    fontSize: 14,
    lineHeight: 20,
    color: '#E2E8F0',
    marginBottom: 8,
  },
  goldCtaButton: {
    alignSelf: 'flex-start',
    backgroundColor: '#F2CA58',
    borderRadius: BorderRadius.full,
    paddingHorizontal: 16,
    paddingVertical: 9,
    borderWidth: 1,
    borderColor: '#FFE9A0',
    minHeight: 38,
    justifyContent: 'center',
    ...(Platform.OS === 'web'
      ? ({
          backgroundImage: 'linear-gradient(180deg, #F9DC78 0%, #E7BA3C 100%)',
          boxShadow:
            '0 8px 18px -4px rgba(212, 175, 55, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.72)',
        } as any)
      : {}),
  },
  goldCtaText: {
    ...Typography.presets.button,
    fontSize: 12.5,
    color: Colors.primaryDark,
  },
  aiCard: {
    flex: 1,
    minHeight: 196,
    backgroundColor: 'rgba(241, 245, 255, 0.82)',
    borderRadius: Glass.radius,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.75)',
    padding: Spacing.lg,
    justifyContent: 'space-between',
    ...(Platform.OS === 'web'
      ? ({
          backgroundImage: 'linear-gradient(145deg, rgba(247,250,255,0.95) 0%, rgba(232,240,254,0.88) 100%)',
          backdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          WebkitBackdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          boxShadow:
            '0 16px 36px -12px rgba(15, 39, 75, 0.16), 0 4px 12px -2px rgba(15, 39, 75, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.96)',
        } as any)
      : Elevation.md),
  },
  aiHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  aiTextCol: {
    flex: 1,
  },
  aiTitle: {
    ...Typography.presets.displayHeading,
    fontSize: 18,
    lineHeight: 24,
    color: Colors.primary,
    marginBottom: 4,
  },
  aiDesc: {
    ...Typography.presets.body,
    fontSize: 12.5,
    lineHeight: 18,
    color: Colors.textSecondary,
  },
  aiBotOrb: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: '#FFFFFF',
    borderWidth: 1.5,
    borderColor: '#BFDBFE',
    justifyContent: 'center',
    alignItems: 'center',
  },
  aiBotEmoji: {
    fontSize: 28,
  },
  panelCard: {
    backgroundColor: Glass.background,
    borderRadius: Glass.radius,
    borderWidth: 1,
    borderColor: Glass.border,
    padding: Spacing.md,
    ...(Platform.OS === 'web'
      ? ({
          backdropFilter: `blur(${Glass.blurPx}px) saturate(160%)`,
          WebkitBackdropFilter: `blur(${Glass.blurPx}px) saturate(160%)`,
          boxShadow: '0 8px 28px rgba(16, 39, 75, 0.07), inset 0 1px 0 rgba(255, 255, 255, 0.8)',
        } as any)
      : Elevation.sm),
  },
  panelTitle: {
    ...Typography.presets.displayHeading,
    fontSize: 16,
    lineHeight: 22,
    color: Colors.primary,
    marginBottom: Spacing.sm,
  },
  progressBody: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.md,
  },
  progressRing: {
    width: 72,
    height: 72,
    borderRadius: 36,
    borderWidth: 7,
    borderColor: Colors.primary,
    borderTopColor: '#F2CA58',
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F8FAFC',
  },
  progressPercent: {
    ...Typography.presets.button,
    fontSize: 16,
    color: Colors.primaryDark,
  },
  progressList: {
    flex: 1,
    gap: 6,
  },
  progressRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  progressDot: {
    fontSize: 12,
    fontWeight: '700',
    color: Colors.success,
    width: 14,
  },
  progressLabel: {
    ...Typography.presets.body,
    fontSize: 12.5,
    color: Colors.text,
    flex: 1,
  },
  progressLabelDone: {
    color: Colors.textSecondary,
  },
  feedList: {
    gap: 10,
  },
  feedRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
    paddingBottom: 8,
    borderBottomWidth: 1,
    borderBottomColor: Colors.borderLight,
  },
  feedIconCircle: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#EFF6FF',
    justifyContent: 'center',
    alignItems: 'center',
  },
  feedIcon: {
    fontSize: 14,
  },
  feedTextCol: {
    flex: 1,
  },
  feedTitle: {
    ...Typography.presets.label,
    fontSize: 12.5,
    lineHeight: 17,
    color: Colors.text,
  },
  feedTime: {
    ...Typography.presets.body,
    fontSize: 11,
    color: Colors.textMuted,
    marginTop: 2,
  },
  viewAllBtn: {
    alignItems: 'center',
    paddingTop: 10,
  },
  viewAllText: {
    ...Typography.presets.label,
    fontSize: 12.5,
    color: Colors.primary,
  },
  recSection: {
    marginTop: Spacing.md,
    marginBottom: Spacing.md,
  },
  recHeading: {
    ...Typography.presets.displayHeading,
    fontSize: 17,
    lineHeight: 24,
    color: Colors.primary,
    marginBottom: Spacing.sm,
  },
  recGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
  },
  recCard: {
    flex: 1,
    minWidth: 145,
    backgroundColor: Glass.background,
    borderRadius: Glass.radius,
    borderWidth: 1,
    borderColor: Glass.border,
    padding: 12,
    alignItems: 'center',
    ...(Platform.OS === 'web'
      ? ({
          backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,0.94) 0%, rgba(246,249,255,0.86) 100%)',
          backdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          WebkitBackdropFilter: `blur(${Glass.blurPx}px) saturate(175%)`,
          boxShadow:
            '0 12px 28px -10px rgba(15, 39, 75, 0.14), 0 3px 10px -2px rgba(15, 39, 75, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.95)',
        } as any)
      : Elevation.sm),
  },
  recIconBox: {
    width: 40,
    height: 40,
    borderRadius: 12,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  recIcon: {
    fontSize: 18,
  },
  recTitle: {
    ...Typography.presets.label,
    fontSize: 13,
    color: Colors.text,
    textAlign: 'center',
    marginBottom: 3,
  },
  recSubtitle: {
    ...Typography.presets.body,
    fontSize: 11,
    lineHeight: 15,
    color: Colors.textSecondary,
    textAlign: 'center',
  },
});
