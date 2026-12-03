/**
 * MSGI One — Original Institutional Custom Avatar Preview & Builder
 * Renders a polished, cross-device consistent avatar with configurable base style,
 * skin tone, hair style, outfit color, accessory, and pose, persisted via /api/v1/global/avatar.
 */

import React from 'react';
import { StyleSheet, Switch, Text, TouchableOpacity, View } from 'react-native';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

export interface AvatarConfigState {
  base_style: 'scholar' | 'engineer' | 'founder' | 'mentor';
  skin_tone: string;
  hair_style: string;
  outfit_color: string;
  accessory: 'none' | 'glasses' | 'headset' | 'grad_cap';
  pose: 'idle' | 'wave' | 'present';
  show_on_globe: boolean;
}

export const DEFAULT_AVATAR_CONFIG: AvatarConfigState = {
  base_style: 'scholar',
  skin_tone: '#D9A077',
  hair_style: 'short_wave',
  outfit_color: '#1A365D',
  accessory: 'glasses',
  pose: 'idle',
  show_on_globe: false,
};

const SKIN_TONES = ['#F3D2B3', '#D9A077', '#B67852', '#7C4B32'];
const OUTFIT_COLORS = ['#1A365D', '#0F766E', '#334155', '#B8972E'];
const HAIR_STYLES = ['short_wave', 'side_part', 'curly', 'bun'];
const ACCESSORIES: ('none' | 'glasses' | 'headset' | 'grad_cap')[] = ['none', 'glasses', 'headset', 'grad_cap'];
const POSES: ('idle' | 'wave' | 'present')[] = ['idle', 'wave', 'present'];

export function AvatarPreviewBadge({ config, size = 76 }: { config: AvatarConfigState; size?: number }) {
  const accIcon =
    config.accessory === 'grad_cap'
      ? '🎓'
      : config.accessory === 'headset'
      ? '🎧'
      : config.accessory === 'glasses'
      ? '👓'
      : '';
  const poseIcon = config.pose === 'wave' ? '👋' : config.pose === 'present' ? '💼' : '';

  return (
    <View
      style={[
        styles.avatarCircle,
        {
          width: size,
          height: size,
          borderRadius: size / 2,
          backgroundColor: config.outfit_color || Colors.primary,
          borderColor: Colors.accent,
        },
      ]}
    >
      <View
        style={[
          styles.headCircle,
          {
            width: size * 0.48,
            height: size * 0.48,
            borderRadius: (size * 0.48) / 2,
            backgroundColor: config.skin_tone || '#D9A077',
          },
        ]}
      >
        <Text style={{ fontSize: size * 0.22 }}>{accIcon || '🧑'}</Text>
      </View>
      {poseIcon ? <Text style={styles.poseTag}>{poseIcon}</Text> : null}
    </View>
  );
}

export function MSGIAvatarBuilder({
  value,
  onChange,
  showGlobeToggle = false,
}: {
  value: AvatarConfigState;
  onChange: (next: AvatarConfigState) => void;
  showGlobeToggle?: boolean;
}) {
  return (
    <View style={styles.container}>
      <View style={styles.previewRow}>
        <AvatarPreviewBadge config={value} size={74} />
        <View style={{ flex: 1 }}>
          <Text style={styles.previewTitle}>MSGI Identity Avatar</Text>
          <Text style={styles.previewMeta}>
            Style: {value.base_style} • Hair: {value.hair_style.replace('_', ' ')} • Pose: {value.pose}
          </Text>
        </View>
      </View>

      <Text style={styles.label}>Base Persona</Text>
      <View style={styles.chipRow}>
        {(['scholar', 'engineer', 'founder', 'mentor'] as const).map((b) => (
          <TouchableOpacity
            key={b}
            style={[styles.chip, value.base_style === b && styles.chipActive]}
            onPress={() => onChange({ ...value, base_style: b })}
          >
            <Text style={[styles.chipText, value.base_style === b && styles.chipTextActive]}>{b}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={styles.label}>Skin Tone & Attire</Text>
      <View style={styles.swatchRow}>
        {SKIN_TONES.map((tone) => (
          <TouchableOpacity
            key={tone}
            style={[styles.swatch, { backgroundColor: tone }, value.skin_tone === tone && styles.swatchSelected]}
            onPress={() => onChange({ ...value, skin_tone: tone })}
          />
        ))}
        <View style={styles.divider} />
        {OUTFIT_COLORS.map((col) => (
          <TouchableOpacity
            key={col}
            style={[styles.swatch, { backgroundColor: col }, value.outfit_color === col && styles.swatchSelected]}
            onPress={() => onChange({ ...value, outfit_color: col })}
          />
        ))}
      </View>

      <Text style={styles.label}>Hairstyle</Text>
      <View style={styles.chipRow}>
        {HAIR_STYLES.map((h) => (
          <TouchableOpacity
            key={h}
            style={[styles.chip, value.hair_style === h && styles.chipActive]}
            onPress={() => onChange({ ...value, hair_style: h })}
          >
            <Text style={[styles.chipText, value.hair_style === h && styles.chipTextActive]}>
              {h.replace('_', ' ')}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={styles.label}>Accessory & Pose</Text>
      <View style={styles.chipRow}>
        {ACCESSORIES.map((acc) => (
          <TouchableOpacity
            key={acc}
            style={[styles.chip, value.accessory === acc && styles.chipActive]}
            onPress={() => onChange({ ...value, accessory: acc })}
          >
            <Text style={[styles.chipText, value.accessory === acc && styles.chipTextActive]}>{acc}</Text>
          </TouchableOpacity>
        ))}
        {POSES.map((p) => (
          <TouchableOpacity
            key={p}
            style={[styles.chip, value.pose === p && styles.chipActive]}
            onPress={() => onChange({ ...value, pose: p })}
          >
            <Text style={[styles.chipText, value.pose === p && styles.chipTextActive]}>pose: {p}</Text>
          </TouchableOpacity>
        ))}
      </View>

      {showGlobeToggle && (
        <View style={styles.switchRow}>
          <Text style={styles.switchLabel}>Show my avatar on Global Connect (opt-in)</Text>
          <Switch
            value={value.show_on_globe}
            onValueChange={(v) => onChange({ ...value, show_on_globe: v })}
          />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: Spacing.xs },
  previewRow: { flexDirection: 'row', alignItems: 'center', gap: Spacing.md, marginBottom: Spacing.xs },
  avatarCircle: {
    borderWidth: 2.5,
    alignItems: 'center',
    justifyContent: 'center',
    position: 'relative',
  },
  headCircle: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  poseTag: {
    position: 'absolute',
    bottom: -2,
    right: -2,
    fontSize: 16,
    backgroundColor: '#FFFFFF',
    borderRadius: 10,
    overflow: 'hidden',
  },
  previewTitle: { fontSize: Typography.fontSize.md, fontWeight: '700', color: Colors.primary },
  previewMeta: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, marginTop: 2 },
  label: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.textSecondary, marginTop: 4 },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: BorderRadius.full,
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: Colors.background,
  },
  chipActive: { backgroundColor: Colors.primary, borderColor: Colors.primary },
  chipText: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, fontWeight: '600' },
  chipTextActive: { color: '#FFFFFF' },
  swatchRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginVertical: 4 },
  swatch: { width: 24, height: 24, borderRadius: 12, borderWidth: 1, borderColor: Colors.border },
  swatchSelected: { borderWidth: 2.5, borderColor: Colors.accent },
  divider: { width: 1, height: 20, backgroundColor: Colors.border, marginHorizontal: 4 },
  switchRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 6 },
  switchLabel: { fontSize: Typography.fontSize.xs, color: Colors.text, flex: 1 },
});
