import React from 'react';
import { View, Text, StyleSheet, Platform } from 'react-native';
import { Spacing } from '../../constants/theme';

const displaySerifFont = Platform.select({
  ios: 'Georgia',
  android: 'serif',
  web: 'Georgia, "Times New Roman", Times, serif',
  default: 'serif',
});

const scriptGoldFont = Platform.select({
  ios: 'Snell Roundhand',
  android: 'cursive',
  web: '"Brush Script MT", "Segoe Script", "Lucida Handwriting", "Apple Chancery", cursive',
  default: 'serif',
});

const formalSansFont = Platform.select({
  ios: 'System',
  android: 'sans-serif',
  web: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
  default: 'System',
});

interface MSGIOneWordmarkProps {
  compact?: boolean;
  showInstitutionLine?: boolean;
  showTagline?: boolean;
}

export function MSGIOneWordmark({
  compact = false,
  showInstitutionLine = true,
  showTagline = true,
}: MSGIOneWordmarkProps) {
  const webGoldGradientStyle =
    Platform.OS === 'web'
      ? ({
          backgroundImage:
            'linear-gradient(180deg, #FFF5C0 0%, #FFE27A 26%, #F2CA58 55%, #C9971E 86%, #F2CA58 100%)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          textShadow: 'none',
          filter: 'drop-shadow(0 1px 1.5px rgba(0, 0, 0, 0.45))',
        } as any)
      : undefined;

  const webFlourishStyle =
    Platform.OS === 'web'
      ? ({
          backgroundImage:
            'linear-gradient(90deg, rgba(212,166,42,0.15) 0%, #FFE9A0 45%, #F2CA58 75%, rgba(167,122,20,0.2) 100%)',
        } as any)
      : undefined;

  return (
    <View style={styles.container}>
      {showInstitutionLine && (
        <View style={styles.institutionWrap}>
          <Text style={styles.institutionText}>MEENAKSHI SUNDARARAJAN</Text>
          <Text style={styles.institutionSubText}>GROUP OF INSTITUTIONS • CHENNAI</Text>
        </View>
      )}

      <View style={styles.wordmarkRow}>
        <Text style={[styles.msgiText, compact && styles.msgiTextCompact]}>MSGI</Text>
        <View style={styles.oneWrap}>
          <Text
            style={[
              styles.oneText,
              compact && styles.oneTextCompact,
              webGoldGradientStyle,
            ]}
          >
            One
          </Text>
          <View
            style={[
              styles.goldFlourish,
              compact && styles.goldFlourishCompact,
              webFlourishStyle,
            ]}
          />
        </View>
      </View>

      {showTagline && (
        <Text style={[styles.tagline, compact && styles.taglineCompact]}>
          The Intelligent{'\n'}Alumni Ecosystem
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  institutionWrap: {
    alignItems: 'center',
    marginBottom: Spacing.xs,
  },
  institutionText: {
    fontFamily: formalSansFont,
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 2.4,
    color: 'rgba(248, 250, 252, 0.94)',
    textAlign: 'center',
  },
  institutionSubText: {
    fontFamily: formalSansFont,
    fontSize: 10,
    fontWeight: '600',
    letterSpacing: 1.8,
    color: '#FFE9A0',
    marginTop: 2,
    textAlign: 'center',
  },
  wordmarkRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'center',
    paddingHorizontal: 14,
  },
  msgiText: {
    fontFamily: displaySerifFont,
    fontWeight: '700',
    fontStyle: 'italic',
    fontSize: 42,
    lineHeight: 52,
    color: '#FFFFFF',
    letterSpacing: 2,
    paddingRight: 4,
    textShadowColor: 'rgba(0, 0, 0, 0.55)',
    textShadowOffset: { width: 0, height: 2 },
    textShadowRadius: 8,
  },
  msgiTextCompact: {
    fontSize: 34,
    lineHeight: 42,
  },
  oneWrap: {
    alignItems: 'center',
    marginLeft: 2,
    paddingRight: 6,
  },
  oneText: {
    fontFamily: scriptGoldFont,
    fontWeight: '700',
    fontStyle: 'italic',
    fontSize: 60,
    lineHeight: 70,
    color: '#F2CA58',
    paddingHorizontal: 8,
    textShadowColor: 'rgba(0, 0, 0, 0.45)',
    textShadowOffset: { width: 0, height: 1 },
    textShadowRadius: 2,
  },
  oneTextCompact: {
    fontSize: 48,
    lineHeight: 56,
  },
  goldFlourish: {
    width: '90%',
    height: 3,
    borderRadius: 999,
    backgroundColor: '#D4A62A',
    marginTop: -6,
  },
  goldFlourishCompact: {
    height: 2.5,
    marginTop: -4,
  },
  tagline: {
    fontFamily: displaySerifFont,
    fontStyle: 'italic',
    fontWeight: '400',
    fontSize: 18,
    lineHeight: 25,
    color: '#F8FAFC',
    textAlign: 'center',
    marginTop: Spacing.xs,
    paddingHorizontal: 12,
    textShadowColor: 'rgba(0, 0, 0, 0.5)',
    textShadowOffset: { width: 0, height: 1 },
    textShadowRadius: 4,
  },
  taglineCompact: {
    fontSize: 15,
    lineHeight: 21,
  },
});
