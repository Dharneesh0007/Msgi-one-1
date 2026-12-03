/* eslint-disable react/no-unknown-property */
import React, { useRef } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

function NeuralCoreMesh() {
  const coreRef = useRef<THREE.Mesh>(null);
  const ringARef = useRef<THREE.Mesh>(null);
  const ringBRef = useRef<THREE.Mesh>(null);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    if (coreRef.current) {
      coreRef.current.rotation.y += dt * 0.9;
      coreRef.current.rotation.x += dt * 0.45;
    }
    if (ringARef.current) {
      ringARef.current.rotation.z += dt * 1.1;
      ringARef.current.rotation.x += dt * 0.35;
    }
    if (ringBRef.current) {
      ringBRef.current.rotation.y -= dt * 0.85;
      ringBRef.current.rotation.z -= dt * 0.5;
    }
  });

  return (
    <group>
      <ambientLight intensity={0.75} />
      <directionalLight position={[3, 4, 5]} intensity={1.8} color="#FFFFFF" />
      <pointLight position={[-3, -2, 3]} intensity={1.2} color="#D4AF37" />

      <mesh ref={coreRef}>
        <icosahedronGeometry args={[0.85, 1]} />
        <meshStandardMaterial
          color="#1A365D"
          metalness={0.65}
          roughness={0.2}
          emissive="#0F2942"
          emissiveIntensity={0.35}
        />
      </mesh>

      <mesh ref={ringARef} rotation={[Math.PI / 3, 0, 0]}>
        <torusGeometry args={[1.28, 0.055, 16, 48]} />
        <meshStandardMaterial color="#D4AF37" metalness={0.85} roughness={0.18} />
      </mesh>

      <mesh ref={ringBRef} rotation={[-Math.PI / 4, Math.PI / 4, 0]}>
        <torusGeometry args={[1.46, 0.035, 12, 48]} />
        <meshStandardMaterial color="#60A5FA" metalness={0.7} roughness={0.25} />
      </mesh>
    </group>
  );
}

export function AiCore3D({ size = 58 }: { size?: number }) {
  const hasWebGL =
    typeof window !== 'undefined' &&
    Boolean(window.WebGLRenderingContext || (window as any).WebGL2RenderingContext);

  if (!hasWebGL) {
    return (
      <View style={[styles.fallback, { width: size, height: size, borderRadius: size / 2 }]}>
        <Text style={{ fontSize: 26 }}>🤖</Text>
      </View>
    );
  }

  return (
    <View style={[styles.shell, { width: size, height: size, borderRadius: size / 2 }]}>
      <Canvas
        camera={{ position: [0, 0, 4.1], fov: 42 }}
        dpr={[1, 2]}
        gl={{ alpha: true, antialias: true }}
        style={{ width: size, height: size }}
      >
        <NeuralCoreMesh />
      </Canvas>
    </View>
  );
}

const styles = StyleSheet.create({
  shell: {
    backgroundColor: 'rgba(255,255,255,0.92)',
    borderWidth: 1,
    borderColor: 'rgba(212, 175, 55, 0.45)',
    overflow: 'hidden',
    shadowColor: '#1A365D',
    shadowOpacity: 0.18,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
  },
  fallback: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#E2E8F0',
    justifyContent: 'center',
    alignItems: 'center',
  },
});
