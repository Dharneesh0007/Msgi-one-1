/* eslint-disable react/no-unknown-property */
import React, { useRef, useState } from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import type { Avatar3DConfig } from './Avatar3DPreview';

export type { Avatar3DConfig };

function AvatarBustMesh({
  config,
  dragRotY,
}: {
  config: Avatar3DConfig;
  dragRotY: number;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const skin = config.skin_tone || '#D9A077';
  const outfit = config.outfit_color || '#1A365D';
  const accessory = config.accessory || 'glasses';

  useFrame((state) => {
    if (!groupRef.current) return;
    groupRef.current.rotation.y = dragRotY + Math.sin(state.clock.elapsedTime * 0.9) * 0.22;
    groupRef.current.position.y = Math.sin(state.clock.elapsedTime * 1.5) * 0.04;
  });

  return (
    <group ref={groupRef} position={[0, -0.15, 0]}>
      <ambientLight intensity={0.85} />
      <directionalLight position={[3, 5, 4]} intensity={1.5} color="#FFFFFF" />
      <pointLight position={[-3, 1, 2]} intensity={0.9} color="#D4AF37" />

      {/* Shoulders / Blazer */}
      <mesh position={[0, -0.65, 0]}>
        <cylinderGeometry args={[0.55, 0.72, 0.85, 24]} />
        <meshStandardMaterial color={outfit} roughness={0.45} metalness={0.15} />
      </mesh>

      {/* Collar accent */}
      <mesh position={[0, -0.25, 0.26]} rotation={[0.3, 0, 0]}>
        <boxGeometry args={[0.34, 0.16, 0.2]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.4} />
      </mesh>

      {/* Head */}
      <mesh position={[0, 0.28, 0]}>
        <sphereGeometry args={[0.46, 28, 28]} />
        <meshStandardMaterial color={skin} roughness={0.5} />
      </mesh>

      {/* Hair cap */}
      <mesh position={[0, 0.42, -0.04]}>
        <sphereGeometry args={[0.47, 24, 18, 0, Math.PI * 2, 0, Math.PI * 0.52]} />
        <meshStandardMaterial color="#1E293B" roughness={0.6} />
      </mesh>

      {/* Eyes */}
      <mesh position={[-0.15, 0.3, 0.41]}>
        <sphereGeometry args={[0.045, 12, 12]} />
        <meshStandardMaterial color="#0F172A" />
      </mesh>
      <mesh position={[0.15, 0.3, 0.41]}>
        <sphereGeometry args={[0.045, 12, 12]} />
        <meshStandardMaterial color="#0F172A" />
      </mesh>

      {/* Accessory: Glasses */}
      {accessory === 'glasses' && (
        <group position={[0, 0.3, 0.45]}>
          <mesh position={[-0.16, 0, 0]}>
            <torusGeometry args={[0.095, 0.018, 10, 24]} />
            <meshStandardMaterial color="#1E293B" metalness={0.7} roughness={0.2} />
          </mesh>
          <mesh position={[0.16, 0, 0]}>
            <torusGeometry args={[0.095, 0.018, 10, 24]} />
            <meshStandardMaterial color="#1E293B" metalness={0.7} roughness={0.2} />
          </mesh>
          <mesh>
            <boxGeometry args={[0.12, 0.02, 0.02]} />
            <meshStandardMaterial color="#1E293B" metalness={0.7} />
          </mesh>
        </group>
      )}

      {/* Accessory: Graduation Cap */}
      {accessory === 'grad_cap' && (
        <group position={[0, 0.78, 0]} rotation={[0.08, 0.35, 0]}>
          <mesh>
            <boxGeometry args={[0.88, 0.06, 0.88]} />
            <meshStandardMaterial color="#0F2942" roughness={0.35} />
          </mesh>
          <mesh position={[0.38, -0.14, 0.38]}>
            <cylinderGeometry args={[0.02, 0.02, 0.26, 8]} />
            <meshStandardMaterial color="#D4AF37" metalness={0.85} roughness={0.2} />
          </mesh>
        </group>
      )}

      {/* Accessory: Headset */}
      {accessory === 'headset' && (
        <group>
          <mesh position={[0, 0.36, 0]}>
            <torusGeometry args={[0.5, 0.035, 10, 28, Math.PI]} />
            <meshStandardMaterial color="#1A365D" metalness={0.7} />
          </mesh>
          <mesh position={[-0.49, 0.28, 0]}>
            <cylinderGeometry args={[0.09, 0.09, 0.08, 16]} />
            <meshStandardMaterial color="#D4AF37" metalness={0.8} />
          </mesh>
          <mesh position={[0.49, 0.28, 0]}>
            <cylinderGeometry args={[0.09, 0.09, 0.08, 16]} />
            <meshStandardMaterial color="#D4AF37" metalness={0.8} />
          </mesh>
        </group>
      )}
    </group>
  );
}

export function Avatar3DPreview({ config }: { config: Avatar3DConfig }) {
  const [rotY, setRotY] = useState(0);
  const dragging = useRef(false);
  const lastX = useRef(0);

  const hasWebGL =
    typeof window !== 'undefined' &&
    Boolean(window.WebGLRenderingContext || (window as any).WebGL2RenderingContext);

  if (!hasWebGL) {
    return (
      <View style={[styles.fallback, { backgroundColor: config.outfit_color || '#1A365D' }]}>
        <Text style={{ fontSize: 28 }}>🧑‍🎓</Text>
      </View>
    );
  }

  return (
    <View
      style={styles.canvasWrap}
      onStartShouldSetResponder={() => true}
      onResponderGrant={(e) => {
        dragging.current = true;
        lastX.current = e.nativeEvent.pageX;
      }}
      onResponderMove={(e) => {
        if (!dragging.current) return;
        const dx = e.nativeEvent.pageX - lastX.current;
        lastX.current = e.nativeEvent.pageX;
        setRotY((r) => r + dx * 0.018);
      }}
      onResponderRelease={() => {
        dragging.current = false;
      }}
    >
      <Canvas
        camera={{ position: [0, 0.25, 2.7], fov: 40 }}
        dpr={[1, 2]}
        gl={{ alpha: true, antialias: true }}
        style={{ width: 76, height: 76 }}
      >
        <AvatarBustMesh config={config} dragRotY={rotY} />
      </Canvas>
    </View>
  );
}

const styles = StyleSheet.create({
  canvasWrap: {
    width: 76,
    height: 76,
    borderRadius: 38,
    overflow: 'hidden',
    backgroundColor: '#EBF2FA',
    borderWidth: 2,
    borderColor: '#D4AF37',
  },
  fallback: {
    width: 76,
    height: 76,
    borderRadius: 38,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
