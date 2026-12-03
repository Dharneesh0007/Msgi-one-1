/**
 * MSGI One — Custom 3D Avatar Customizer & Opt-In Location Privacy Panel
 * Integrated into Global Connect. Ensures location sharing is hidden by default
 * and requires explicit consent with pause and revocation controls.
 */

import React, { useCallback, useEffect, useState } from 'react';
import {
  StyleSheet,
  Switch,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { api } from '@/lib/api';
import { Colors, Typography, Spacing, BorderRadius } from '@/constants/theme';
import { MSGIGlassCard } from '@/components/ui/MSGIGlassCard';
import { Avatar3DPreview } from '@/components/three/Avatar3DPreview';

export function GlobalAvatarAndPrivacyPanel({ onUpdated }: { onUpdated?: () => void }) {
  const [avatar, setAvatar] = useState<any>({
    base_style: 'scholar',
    skin_tone: '#D9A077',
    outfit_color: '#0B1E3D',
    accessory: 'glasses',
    pose: 'idle',
    show_on_globe: false,
  });
  const [locPrefs, setLocPrefs] = useState<any>({
    sharing_mode: 'hidden',
    paused: false,
    consent_granted: false,
    city: '',
    country_name: '',
    updated_at: null,
  });
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadSettings = useCallback(async () => {
    try {
      const [av, lp] = await Promise.all([api.getMyAvatar(), api.getLocationPreferences()]);
      if (av) setAvatar(av);
      if (lp) setLocPrefs(lp);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  const handleSaveAvatar = async () => {
    const saved = await api.saveMyAvatar(avatar);
    setAvatar(saved);
    setStatusMsg('Custom avatar saved across devices.');
    onUpdated?.();
  };

  const handleSaveLocation = async (mode: 'hidden' | 'city' | 'precise', paused: boolean, consent: boolean) => {
    const updated = await api.saveLocationPreferences({
      sharing_mode: mode,
      paused,
      consent_granted: consent,
      city: locPrefs.city || 'Chennai',
      country_name: locPrefs.country_name || 'India',
    });
    setLocPrefs(updated);
    setStatusMsg(
      mode === 'hidden'
        ? 'Location sharing stopped and consent revoked.'
        : paused
        ? 'Location sharing paused.'
        : `Location sharing updated (${mode}).`
    );
    onUpdated?.();
  };

  return (
    <View style={{ gap: Spacing.sm }}>
      {statusMsg && (
        <View style={styles.banner}>
          <Text style={styles.bannerText}>{statusMsg}</Text>
        </View>
      )}

      {/* Custom 3D Avatar Customizer */}
      <MSGIGlassCard>
        <Text style={styles.title}>MSGI One Custom Avatar</Text>
        <Text style={styles.subtitle}>
          Personalize your avatar for Profile and optional Global Connect display.
        </Text>

        <View style={styles.previewStrip}>
          <Avatar3DPreview config={avatar} />
          <View style={{ flex: 1 }}>
            <Text style={styles.metaText}>
              Style: {avatar.base_style} • Pose: {avatar.pose}
            </Text>
            <Text style={[styles.subtitle, { marginBottom: 0, marginTop: 2 }]}>
              Drag 3D preview to rotate
            </Text>
          </View>
        </View>

        <View style={styles.chipRow}>
          {(['scholar', 'engineer', 'founder', 'mentor'] as const).map((b) => (
            <TouchableOpacity
              key={b}
              style={[styles.chip, avatar.base_style === b && styles.chipActive]}
              onPress={() => setAvatar((a: any) => ({ ...a, base_style: b }))}
            >
              <Text style={[styles.chipText, avatar.base_style === b && styles.chipTextActive]}>{b}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <View style={styles.chipRow}>
          {(['none', 'glasses', 'headset', 'grad_cap'] as const).map((acc) => (
            <TouchableOpacity
              key={acc}
              style={[styles.chip, avatar.accessory === acc && styles.chipActive]}
              onPress={() => setAvatar((a: any) => ({ ...a, accessory: acc }))}
            >
              <Text style={[styles.chipText, avatar.accessory === acc && styles.chipTextActive]}>{acc}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <View style={styles.switchRow}>
          <Text style={styles.metaText}>Display my avatar on Global Connect (when location shared)</Text>
          <Switch
            value={Boolean(avatar.show_on_globe)}
            onValueChange={(v) => setAvatar((a: any) => ({ ...a, show_on_globe: v }))}
          />
        </View>

        <TouchableOpacity style={styles.primaryBtn} onPress={handleSaveAvatar}>
          <Text style={styles.primaryBtnText}>Save Avatar</Text>
        </TouchableOpacity>
      </MSGIGlassCard>

      {/* Location Privacy & Consent */}
      <MSGIGlassCard>
        <Text style={styles.title}>Location Sharing Privacy (Opt-In)</Text>
        <Text style={styles.subtitle}>
          Hidden by default. Only shared when you explicitly grant consent.
          {locPrefs.updated_at ? ` Last updated: ${new Date(locPrefs.updated_at).toLocaleString()}` : ''}
        </Text>

        <TextInput
          style={styles.input}
          placeholder="City (e.g. Chennai, Tokyo, London)"
          placeholderTextColor={Colors.textMuted}
          value={locPrefs.city || ''}
          onChangeText={(t) => setLocPrefs((p: any) => ({ ...p, city: t }))}
        />

        <View style={styles.chipRow}>
          <TouchableOpacity
            style={[styles.chip, locPrefs.sharing_mode === 'hidden' && styles.chipActive]}
            onPress={() => handleSaveLocation('hidden', false, false)}
          >
            <Text style={[styles.chipText, locPrefs.sharing_mode === 'hidden' && styles.chipTextActive]}>
              Hidden (Default)
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.chip, locPrefs.sharing_mode === 'city' && styles.chipActive]}
            onPress={() => handleSaveLocation('city', false, true)}
          >
            <Text style={[styles.chipText, locPrefs.sharing_mode === 'city' && styles.chipTextActive]}>
              Approximate City
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.chip, locPrefs.sharing_mode === 'precise' && styles.chipActive]}
            onPress={() => handleSaveLocation('precise', false, true)}
          >
            <Text style={[styles.chipText, locPrefs.sharing_mode === 'precise' && styles.chipTextActive]}>
              Precise (Consent)
            </Text>
          </TouchableOpacity>
        </View>

        {locPrefs.sharing_mode !== 'hidden' && (
          <View style={styles.chipRow}>
            <TouchableOpacity
              style={styles.outlineBtn}
              onPress={() => handleSaveLocation(locPrefs.sharing_mode, !locPrefs.paused, true)}
            >
              <Text style={styles.outlineBtnText}>
                {locPrefs.paused ? 'Resume Sharing' : 'Pause Sharing'}
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={styles.dangerBtn}
              onPress={() => handleSaveLocation('hidden', false, false)}
            >
              <Text style={styles.dangerBtnText}>Stop & Revoke Consent</Text>
            </TouchableOpacity>
          </View>
        )}
      </MSGIGlassCard>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: { backgroundColor: '#EBF2FA', padding: Spacing.sm, borderRadius: BorderRadius.sm },
  bannerText: { fontSize: Typography.fontSize.xs, color: Colors.primary, fontWeight: '700' },
  title: { fontSize: Typography.fontSize.lg, fontWeight: "700", color: Colors.primary, marginBottom: 2 },
  subtitle: { fontSize: Typography.fontSize.xs, color: Colors.textSecondary, marginBottom: Spacing.xs },
  previewStrip: { flexDirection: 'row', alignItems: 'center', gap: Spacing.sm, marginBottom: Spacing.xs },
  avatarBadge: { width: 42, height: 42, borderRadius: 21, alignItems: 'center', justifyContent: 'center' },
  avatarEmoji: { fontSize: 20 },
  metaText: { fontSize: Typography.fontSize.xs, color: Colors.text, flex: 1 },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.xs, marginBottom: Spacing.xs },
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
  switchRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginVertical: Spacing.xs },
  primaryBtn: { backgroundColor: Colors.accent, borderRadius: BorderRadius.md, paddingVertical: 9, alignItems: 'center' },
  primaryBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  input: {
    backgroundColor: Colors.background,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: BorderRadius.md,
    paddingHorizontal: Spacing.sm,
    paddingVertical: 7,
    marginBottom: Spacing.xs,
    fontSize: Typography.fontSize.sm,
  },
  outlineBtn: { borderWidth: 1, borderColor: Colors.primary, borderRadius: BorderRadius.sm, paddingHorizontal: 10, paddingVertical: 6 },
  outlineBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: Colors.primary },
  dangerBtn: { backgroundColor: '#B91C1C', borderRadius: BorderRadius.sm, paddingHorizontal: 10, paddingVertical: 6 },
  dangerBtnText: { fontSize: Typography.fontSize.xs, fontWeight: '700', color: '#FFFFFF' },
});
