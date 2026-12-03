import React from 'react';
import { View, ImageBackground, StyleSheet, Platform } from 'react-native';
import { Colors } from '../../constants/theme';

const MSEC_CAMPUS_IMAGE = require('../../../assets/msec-campus.jpg');

interface CampusBackgroundProps {
  children: React.ReactNode;
}

/**
 * Shared full-screen MSEC campus background with a single continuous dark navy scrim.
 */
export function CampusBackground({ children }: CampusBackgroundProps) {
  const webContinuousGradient =
    Platform.OS === 'web'
      ? ({
          backgroundColor: 'transparent',
          backgroundImage:
            'linear-gradient(180deg, rgba(8,22,48,0.66) 0%, rgba(10,24,50,0.38) 44%, rgba(8,20,44,0.78) 100%)',
        } as any)
      : undefined;

  return (
    <ImageBackground
      source={MSEC_CAMPUS_IMAGE}
      style={styles.backgroundImage}
      resizeMode="cover"
    >
      <View style={[styles.continuousScrim, webContinuousGradient]} />
      {children}
    </ImageBackground>
  );
}

const styles = StyleSheet.create({
  backgroundImage: {
    flex: 1,
    width: '100%',
    height: '100%',
    backgroundColor: Colors.primaryDark,
  },
  continuousScrim: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(8, 22, 48, 0.56)',
  },
});
