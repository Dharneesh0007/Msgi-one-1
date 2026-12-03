/* eslint-disable react/no-unknown-property */
/**
 * MSGI One — Signature 3D Geospatial Globe
 * Features real continental geography (equirectangular canvas textures),
 * UTC-accurate day/night terminator + night city lights, Fresnel atmosphere,
 * MSEC Chennai hub beacon, curved 3D great-circle connection arcs,
 * city-clustered alumni markers, wheel/drag/button controls, and resource disposal.
 */

import React, { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import * as THREE from 'three';
import { Canvas, useFrame } from '@react-three/fiber';
import { Colors, Typography, Spacing, BorderRadius } from '../../constants/theme';
import { MapAlumniPin } from './AlumniMap';
import { createEarthDayTexture, createEarthNightTexture } from './earthTextures';

const GLOBE_RADIUS = 1.82;
const MSEC_CHENNAI: [number, number] = [13.0827, 80.2707];

function latLonToVec3(lat: number, lon: number, radius: number): THREE.Vector3 {
  const phi = (90 - lat) * (Math.PI / 180);
  const theta = (lon + 180) * (Math.PI / 180);
  const x = -(radius * Math.sin(phi) * Math.cos(theta));
  const z = radius * Math.sin(phi) * Math.sin(theta);
  const y = radius * Math.cos(phi);
  return new THREE.Vector3(x, y, z);
}

function getSunDirection(): THREE.Vector3 {
  const now = new Date();
  const utcHours = now.getUTCHours() + now.getUTCMinutes() / 60;
  const sunLon = (12 - utcHours) * 15;
  return latLonToVec3(15, sunLon, 10).normalize();
}

const EARTH_VERTEX_SHADER = `
  varying vec2 vUv;
  varying vec3 vNormalWorld;
  void main() {
    vUv = uv;
    vNormalWorld = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const EARTH_FRAGMENT_SHADER = `
  uniform sampler2D uDayTex;
  uniform sampler2D uNightTex;
  uniform vec3 uSunDir;
  varying vec2 vUv;
  varying vec3 vNormalWorld;

  void main() {
    vec3 n = normalize(vNormalWorld);
    float ndotl = dot(n, normalize(uSunDir));
    float dayFactor = smoothstep(-0.15, 0.24, ndotl);

    vec3 dayCol = texture2D(uDayTex, vUv).rgb * (0.55 + 0.55 * max(ndotl, 0.0));
    vec3 nightCol = texture2D(uNightTex, vUv).rgb;

    // Warm golden atmospheric scattering along the twilight terminator
    float twilight = exp(-abs(ndotl) * 14.0) * 0.28;
    vec3 twilightTint = vec3(0.92, 0.52, 0.18) * twilight;

    vec3 finalColor = mix(nightCol, dayCol, dayFactor) + twilightTint;
    gl_FragColor = vec4(finalColor, 1.0);
  }
`;

interface CityCluster {
  city: string;
  country: string;
  lat: number;
  lon: number;
  pins: MapAlumniPin[];
  isSyntheticOnly: boolean;
}

function GlobeScene({
  clusters,
  selectedCity,
  rotY,
  rotX,
  zoom,
  autoRotate,
  onSelectCluster,
}: {
  clusters: CityCluster[];
  selectedCity: string | null;
  rotY: number;
  rotX: number;
  zoom: number;
  autoRotate: boolean;
  onSelectCluster: (cluster: CityCluster) => void;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const sunDir = useMemo(() => getSunDirection(), []);

  const dayTex = useMemo(() => createEarthDayTexture(), []);
  const nightTex = useMemo(() => createEarthNightTexture(), []);

  const shaderMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: EARTH_VERTEX_SHADER,
        fragmentShader: EARTH_FRAGMENT_SHADER,
        uniforms: {
          uDayTex: { value: dayTex },
          uNightTex: { value: nightTex },
          uSunDir: { value: sunDir },
        },
      }),
    [dayTex, nightTex, sunDir]
  );

  // Dispose GPU textures & shader material cleanly on unmount
  useEffect(() => {
    return () => {
      dayTex.dispose();
      nightTex.dispose();
      shaderMat.dispose();
    };
  }, [dayTex, nightTex, shaderMat]);

  const msecPos = useMemo(
    () => latLonToVec3(MSEC_CHENNAI[0], MSEC_CHENNAI[1], GLOBE_RADIUS + 0.02),
    []
  );

  // Build curved 3D great-circle TubeGeometry arcs from MSEC Chennai to global alumni hubs
  const arcGeometries = useMemo(() => {
    const geos: { key: string; geo: THREE.TubeGeometry; active: boolean }[] = [];
    for (const c of clusters) {
      if (c.city.toLowerCase() === 'chennai') continue;
      const dest = latLonToVec3(c.lat, c.lon, GLOBE_RADIUS + 0.02);
      const mid = msecPos.clone().add(dest).multiplyScalar(0.5);
      const dist = msecPos.distanceTo(dest);
      mid.normalize().multiplyScalar(GLOBE_RADIUS + 0.14 + dist * 0.22);
      const curve = new THREE.QuadraticBezierCurve3(msecPos, mid, dest);
      const geo = new THREE.TubeGeometry(curve, 32, 0.009, 6, false);
      geos.push({
        key: `arc-${c.city}`,
        geo,
        active: selectedCity?.toLowerCase() === c.city.toLowerCase(),
      });
    }
    return geos;
  }, [clusters, msecPos, selectedCity]);

  useEffect(() => {
    return () => {
      arcGeometries.forEach((a) => a.geo.dispose());
    };
  }, [arcGeometries]);

  const spinOffset = useRef(0);
  useFrame((_, delta) => {
    if (!groupRef.current) return;
    if (autoRotate) {
      spinOffset.current += delta * 0.045;
    }
    groupRef.current.rotation.y = THREE.MathUtils.lerp(
      groupRef.current.rotation.y,
      rotY + spinOffset.current,
      0.14
    );
    groupRef.current.rotation.x = THREE.MathUtils.lerp(groupRef.current.rotation.x, rotX, 0.14);
  });

  return (
    <group ref={groupRef} scale={zoom}>
      {/* Geographic Earth Sphere */}
      <mesh material={shaderMat}>
        <sphereGeometry args={[GLOBE_RADIUS, 64, 64]} />
      </mesh>

      {/* Atmospheric Rim Halo */}
      <mesh>
        <sphereGeometry args={[GLOBE_RADIUS + 0.06, 48, 48]} />
        <meshBasicMaterial color="#38BDF8" transparent opacity={0.11} side={THREE.BackSide} />
      </mesh>

      {/* MSEC Institutional Hub Beacon */}
      <mesh position={msecPos.toArray()}>
        <sphereGeometry args={[0.052, 16, 16]} />
        <meshStandardMaterial color="#FFFFFF" emissive="#D4AF37" emissiveIntensity={0.85} />
      </mesh>

      {/* Great-Circle Connection Arcs */}
      {arcGeometries.map(({ key, geo, active }) => (
        <mesh key={key} geometry={geo}>
          <meshBasicMaterial
            color={active ? '#FDE047' : '#60A5FA'}
            transparent
            opacity={active ? 0.92 : 0.45}
          />
        </mesh>
      ))}

      {/* City-Clustered Alumni Markers */}
      {clusters.map((cluster) => {
        const pos = latLonToVec3(cluster.lat, cluster.lon, GLOBE_RADIUS + 0.03);
        const isSelected = selectedCity?.toLowerCase() === cluster.city.toLowerCase();
        const pinColor = isSelected
          ? '#FDE047'
          : cluster.isSyntheticOnly
          ? '#D4AF37'
          : '#22C55E';
        const radius = isSelected ? 0.068 : Math.min(0.062, 0.038 + cluster.pins.length * 0.006);

        return (
          <group key={`${cluster.city}-${cluster.country}`} position={pos.toArray()}>
            <mesh
              onClick={(e) => {
                e.stopPropagation();
                onSelectCluster(cluster);
              }}
            >
              <sphereGeometry args={[radius, 16, 16]} />
              <meshStandardMaterial
                color={pinColor}
                emissive={pinColor}
                emissiveIntensity={isSelected ? 0.85 : 0.4}
              />
            </mesh>
          </group>
        );
      })}
    </group>
  );
}

export function Globe3D({
  pins,
  selectedCity,
  onSelectPin,
  onSelectCity,
}: {
  pins: MapAlumniPin[];
  selectedCity?: string | null;
  onSelectPin: (pin: MapAlumniPin) => void;
  onSelectCity?: (city: string | null) => void;
}) {
  // Default view oriented toward India / Eurasia / Global Network
  const [rotY, setRotY] = useState(-2.85);
  const [rotX, setRotX] = useState(0.24);
  const [zoom, setZoom] = useState(1.0);
  const [autoRotate, setAutoRotate] = useState(() => {
    if (typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      return false;
    }
    return true;
  });
  const [dragging, setDragging] = useState(false);
  const lastX = useRef(0);
  const lastY = useRef(0);
  const [webglError, setWebglError] = useState(false);

  // Cluster pins by city for clean geospatial visualization
  const clusters = useMemo<CityCluster[]>(() => {
    const map = new Map<string, CityCluster>();
    for (const p of pins) {
      if (!Number.isFinite(p.latitude) || !Number.isFinite(p.longitude)) continue;
      const key = `${p.city}__${p.country_name}`.toLowerCase();
      const existing = map.get(key);
      const isSyn = Boolean((p as any).is_synthetic);
      if (existing) {
        existing.pins.push(p);
        if (!isSyn) existing.isSyntheticOnly = false;
      } else {
        map.set(key, {
          city: p.city,
          country: p.country_name,
          lat: p.latitude,
          lon: p.longitude,
          pins: [p],
          isSyntheticOnly: isSyn,
        });
      }
    }
    return Array.from(map.values());
  }, [pins]);

  const handleResetView = () => {
    setRotY(-2.85);
    setRotX(0.24);
    setZoom(1.0);
    setAutoRotate(true);
    onSelectCity?.(null);
  };

  if (webglError) {
    return (
      <View style={styles.fallbackBox}>
        <Text style={styles.fallbackText}>
          3D WebGL context is unavailable on this device. Switch to 2D Map Fallback above.
        </Text>
      </View>
    );
  }

  return (
    <View
      style={styles.container}
      onPointerDown={(e: any) => {
        setDragging(true);
        setAutoRotate(false);
        lastX.current = e.nativeEvent?.pageX ?? 0;
        lastY.current = e.nativeEvent?.pageY ?? 0;
      }}
      onPointerMove={(e: any) => {
        if (!dragging) return;
        const x = e.nativeEvent?.pageX ?? 0;
        const y = e.nativeEvent?.pageY ?? 0;
        setRotY((r) => r + (x - lastX.current) * 0.008);
        setRotX((r) => Math.max(-1.1, Math.min(1.1, r + (y - lastY.current) * 0.006)));
        lastX.current = x;
        lastY.current = y;
      }}
      onPointerUp={() => setDragging(false)}
    >
      <div
        style={{ width: '100%', height: '100%' }}
        onWheel={(e) => {
          if (e.deltaY !== 0) {
            setZoom((z) => Math.max(0.75, Math.min(1.85, z - e.deltaY * 0.0008)));
          }
        }}
      >
        <Suspense
          fallback={
            <View style={styles.fallbackBox}>
              <Text style={styles.fallbackText}>Initializing MSGI Global Connect...</Text>
            </View>
          }
        >
          <Canvas
            dpr={[1, 2]}
            camera={{ position: [0, 0, 5.1], fov: 40 }}
            onCreated={({ gl }) => {
              if (!gl) setWebglError(true);
            }}
          >
            <ambientLight intensity={0.4} />
            <directionalLight position={[6, 3, 5]} intensity={1.1} />
            <GlobeScene
              clusters={clusters}
              selectedCity={selectedCity ?? null}
              rotY={rotY}
              rotX={rotX}
              zoom={zoom}
              autoRotate={autoRotate}
              onSelectCluster={(cluster) => {
                setAutoRotate(false);
                onSelectCity?.(cluster.city);
                if (cluster.pins[0]) onSelectPin(cluster.pins[0]);
              }}
            />
          </Canvas>
        </Suspense>
      </div>

      {/* Top-Right Geospatial Controls */}
      <View style={styles.overlayControls}>
        <TouchableOpacity
          style={styles.ctrlBtn}
          onPress={() => setZoom((z) => Math.min(1.85, z + 0.16))}
          accessibilityLabel="Zoom in globe"
        >
          <Text style={styles.ctrlText}>+</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.ctrlBtn}
          onPress={() => setZoom((z) => Math.max(0.75, z - 0.16))}
          accessibilityLabel="Zoom out globe"
        >
          <Text style={styles.ctrlText}>−</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.ctrlBtn}
          onPress={() => setAutoRotate((r) => !r)}
          accessibilityLabel="Toggle globe rotation"
        >
          <Text style={styles.ctrlSmallText}>{autoRotate ? '⏸' : '▶'}</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.ctrlBtn}
          onPress={handleResetView}
          accessibilityLabel="Reset global view"
        >
          <Text style={styles.ctrlSmallText}>⟲</Text>
        </TouchableOpacity>
      </View>

      {/* Compact Bottom Legend */}
      <View style={styles.legendBar}>
        <Text style={styles.legendText} numberOfLines={1}>
          ⚪ MSEC Hub • 🟡 Demo • 🟢 Consented • Drag & Zoom
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    height: 460,
    borderRadius: BorderRadius.lg,
    overflow: 'hidden',
    backgroundColor: '#040B1A',
    position: 'relative',
    borderWidth: 1,
    borderColor: '#1E3A5F',
  },
  overlayControls: {
    position: 'absolute',
    right: 12,
    top: 12,
    gap: 6,
  },
  ctrlBtn: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: 'rgba(255,255,255,0.92)',
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: Colors.border,
  },
  ctrlText: { fontSize: 18, fontWeight: '700', color: Colors.primary },
  ctrlSmallText: { fontSize: 14, fontWeight: '700', color: Colors.primary },
  legendBar: {
    position: 'absolute',
    bottom: 10,
    left: 12,
    right: 12,
    backgroundColor: 'rgba(11, 30, 61, 0.84)',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 6,
    borderRadius: BorderRadius.sm,
  },
  legendText: { fontSize: Typography.fontSize.xs, color: '#FFFFFF', textAlign: 'center' },
  fallbackBox: {
    height: 260,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#EBF2FA',
    borderRadius: BorderRadius.lg,
    padding: Spacing.md,
  },
  fallbackText: { fontSize: Typography.fontSize.sm, color: Colors.primary, textAlign: 'center' },
});
