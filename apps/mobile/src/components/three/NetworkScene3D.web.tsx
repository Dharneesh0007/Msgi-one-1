/* eslint-disable react/no-unknown-property */
import React, { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import * as THREE from 'three';
import { Canvas, useFrame } from '@react-three/fiber';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';

const NODE_COUNT = 32;

function AlumniNodes({ reducedMotion }: { reducedMotion: boolean }) {
  const meshRef = useRef<THREE.InstancedMesh>(null);
  const groupRef = useRef<THREE.Group>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  const positions = useMemo(() => {
    const pts: [number, number, number, number][] = [];
    for (let i = 0; i < NODE_COUNT; i++) {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / NODE_COUNT);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      const r = 1.65 + (i % 3) * 0.25;
      pts.push([
        r * Math.sin(phi) * Math.cos(theta),
        r * Math.cos(phi) * 0.65,
        r * Math.sin(phi) * Math.sin(theta),
        i % 4 === 0 ? 0.11 : 0.07,
      ]);
    }
    return pts;
  }, []);

  useEffect(() => {
    if (!meshRef.current) return;
    const navy = new THREE.Color('#60A5FA');
    const gold = new THREE.Color('#D4AF37');
    positions.forEach(([x, y, z, scale], i) => {
      dummy.position.set(x, y, z);
      dummy.scale.setScalar(scale);
      dummy.updateMatrix();
      meshRef.current!.setMatrixAt(i, dummy.matrix);
      meshRef.current!.setColorAt(i, i % 4 === 0 ? gold : navy);
    });
    meshRef.current.instanceMatrix.needsUpdate = true;
    if (meshRef.current.instanceColor) {
      meshRef.current.instanceColor.needsUpdate = true;
    }
  }, [dummy, positions]);

  useFrame((_, delta) => {
    if (reducedMotion || !groupRef.current) return;
    groupRef.current.rotation.y += delta * 0.22;
  });

  return (
    <group ref={groupRef}>
      <instancedMesh ref={meshRef} args={[undefined, undefined, NODE_COUNT]}>
        <sphereGeometry args={[1, 14, 14]} />
        <meshStandardMaterial roughness={0.3} metalness={0.5} />
      </instancedMesh>
      <mesh rotation={[Math.PI / 2.6, 0.2, 0]}>
        <torusGeometry args={[1.85, 0.015, 12, 64]} />
        <meshBasicMaterial color="#D4AF37" transparent opacity={0.45} />
      </mesh>
    </group>
  );
}

class WebGLBoundary extends React.Component<
  { fallback: React.ReactNode; children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { fallback: React.ReactNode; children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) return this.props.fallback;
    return this.props.children;
  }
}

export function NetworkScene3D({
  title = 'MSGI Global Alumni Constellation',
  subtitle = 'Interactive 3D institutional network (React Three Fiber)',
  height = 170,
}: {
  title?: string;
  subtitle?: string;
  height?: number;
}) {
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    if (typeof window !== 'undefined' && window.matchMedia) {
      const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
      setReducedMotion(mq.matches);
    }
  }, []);

  const staticFallback = (
    <View style={[styles.container, { minHeight: height }]}>
      <View style={styles.overlay}>
        <Text style={styles.title}>{title}</Text>
        <Text style={styles.subtitle}>{subtitle}</Text>
      </View>
    </View>
  );

  return (
    <WebGLBoundary fallback={staticFallback}>
      <View style={[styles.container, { height }]}>
        <View style={styles.canvasWrap}>
          <Suspense fallback={null}>
            <Canvas camera={{ position: [0, 0.4, 4.4], fov: 45 }} dpr={[1, 1.5]}>
              <ambientLight intensity={0.75} />
              <pointLight position={[4, 4, 4]} intensity={1.2} color="#FFFFFF" />
              <AlumniNodes reducedMotion={reducedMotion} />
            </Canvas>
          </Suspense>
        </View>
        <View style={styles.overlay} pointerEvents="none">
          <Text style={styles.title}>{title}</Text>
          <Text style={styles.subtitle}>{subtitle}</Text>
        </View>
      </View>
    </WebGLBoundary>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: Colors.primaryDark,
    borderRadius: BorderRadius.lg,
    overflow: 'hidden',
    marginBottom: Spacing.md,
    borderWidth: 1,
    borderColor: Colors.primaryLight,
    position: 'relative',
  },
  canvasWrap: {
    position: 'absolute',
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
  },
  overlay: {
    position: 'absolute',
    bottom: 12,
    left: 16,
    right: 16,
  },
  title: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.md,
    fontWeight: '700',
  },
  subtitle: {
    color: Colors.accentLight,
    fontSize: Typography.fontSize.xs,
    marginTop: 2,
  },
});
