/* eslint-disable react/no-unknown-property */
import React, { useRef } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

function CrestMesh() {
  const groupRef = useRef<THREE.Group>(null);
  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += Math.min(delta, 0.05) * 0.75;
    }
  });

  return (
    <group ref={groupRef}>
      <ambientLight intensity={0.8} />
      <directionalLight position={[3, 4, 5]} intensity={1.7} color="#FFFFFF" />
      <pointLight position={[-3, -2, 3]} intensity={1.1} color="#D4AF37" />

      {/* Outer gold institutional ring */}
      <mesh>
        <torusGeometry args={[1.05, 0.1, 16, 48]} />
        <meshStandardMaterial color="#D4AF37" metalness={0.88} roughness={0.18} />
      </mesh>

      {/* Center navy faceted diamond/emblem */}
      <mesh>
        <octahedronGeometry args={[0.72, 0]} />
        <meshStandardMaterial color="#1A365D" metalness={0.7} roughness={0.22} />
      </mesh>
    </group>
  );
}

export function Shield3D({ size = 56 }: { size?: number }) {
  const hasWebGL =
    typeof window !== 'undefined' &&
    Boolean(window.WebGLRenderingContext || (window as any).WebGL2RenderingContext);

  if (!hasWebGL) {
    return (
      <View style={[styles.fallback, { width: size, height: size, borderRadius: size / 2 }]}>
        <Text style={{ fontSize: 22 }}>🏛️</Text>
      </View>
    );
  }

  return (
    <View style={[styles.shell, { width: size, height: size, borderRadius: size / 2 }]}>
      <Canvas
        camera={{ position: [0, 0, 3.4], fov: 42 }}
        dpr={[1, 2]}
        gl={{ alpha: true, antialias: true }}
        style={{ width: size, height: size }}
      >
        <CrestMesh />
      </Canvas>
    </View>
  );
}

const styles = StyleSheet.create({
  shell: {
    backgroundColor: 'rgba(15, 41, 66, 0.08)',
    borderWidth: 1.5,
    borderColor: 'rgba(212, 175, 55, 0.55)',
    overflow: 'hidden',
  },
  fallback: {
    backgroundColor: '#0F2942',
    borderWidth: 1.5,
    borderColor: '#D4AF37',
    alignItems: 'center',
    justifyContent: 'center',
  },
});
