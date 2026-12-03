import React, { useCallback, useEffect, useRef, useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import L from 'leaflet';
import { Colors, Typography } from '../../constants/theme';
import type { MapAlumniPin, MapFocusTarget } from './AlumniMap';

export type { MapAlumniPin, MapFocusTarget };

const MSEC_CHENNAI: [number, number] = [13.0524, 80.2298];

const SKIN_PALETTE = ['#F4C7A1', '#E2A97E', '#C98A5B', '#9D623B', '#F0C2A4'];
const HAIR_PALETTE = ['#1E293B', '#3E2723', '#5D4037', '#0F172A', '#78350F'];
const OUTFIT_PALETTE = ['#1A365D', '#0F4C81', '#1E3A8A', '#7C2D12', '#14532D', '#4C1D95'];
const BG_PALETTE = ['#EBF4FF', '#FEF3C7', '#E0F2FE', '#EDE9FE', '#DCFCE7', '#FFE4E6'];

function hashStr(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h);
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function buildAvatarSvgDataUri(pin: MapAlumniPin): string {
  const seed = hashStr(pin.id || pin.full_name || 'msgi');
  const skin = pin.avatar?.skin_tone || SKIN_PALETTE[seed % SKIN_PALETTE.length];
  const hair = HAIR_PALETTE[(seed >> 3) % HAIR_PALETTE.length];
  const outfit = pin.avatar?.outfit_color || OUTFIT_PALETTE[(seed >> 5) % OUTFIT_PALETTE.length];
  const bg = BG_PALETTE[(seed >> 7) % BG_PALETTE.length];
  const accessory = pin.avatar?.accessory || (seed % 4 === 0 ? 'glasses' : 'none');

  const glassesSvg =
    accessory === 'glasses'
      ? `<rect x="33" y="38" width="13" height="9" rx="3" fill="none" stroke="#1E293B" stroke-width="2"/>
         <rect x="54" y="38" width="13" height="9" rx="3" fill="none" stroke="#1E293B" stroke-width="2"/>
         <line x1="46" y1="42" x2="54" y2="42" stroke="#1E293B" stroke-width="2"/>`
      : '';

  const gradCapSvg =
    accessory === 'grad_cap'
      ? `<polygon points="50,10 22,20 50,28 78,20" fill="#1A365D"/>
         <rect x="36" y="22" width="28" height="6" rx="2" fill="#0F2942"/>
         <line x1="74" y1="21" x2="74" y2="33" stroke="#D4AF37" stroke-width="2.2"/>
         <circle cx="74" cy="34" r="2.5" fill="#D4AF37"/>`
      : '';

  const headsetSvg =
    accessory === 'headset'
      ? `<path d="M26 42 C26 24, 74 24, 74 42" fill="none" stroke="#1A365D" stroke-width="3.5"/>
         <rect x="22" y="38" width="6" height="12" rx="3" fill="#D4AF37"/>
         <rect x="72" y="38" width="6" height="12" rx="3" fill="#D4AF37"/>`
      : '';

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
    <rect width="100" height="100" rx="50" fill="${bg}"/>
    <path d="M18 98 C18 70, 82 70, 82 98 Z" fill="${outfit}"/>
    <path d="M40 69 L50 82 L60 69 Z" fill="#FFFFFF" opacity="0.9"/>
    <rect x="43" y="56" width="14" height="14" rx="5" fill="${skin}"/>
    <ellipse cx="50" cy="42" rx="19" ry="21" fill="${skin}"/>
    <path d="M30 40 C30 20, 70 20, 70 40 C67 29, 33 29, 30 40 Z" fill="${hair}"/>
    <circle cx="42" cy="42" r="2.4" fill="#1E293B"/>
    <circle cx="58" cy="42" r="2.4" fill="#1E293B"/>
    <path d="M44 51 Q50 56 56 51" fill="none" stroke="#7C2D12" stroke-width="2.2" stroke-linecap="round"/>
    ${glassesSvg}
    ${headsetSvg}
    ${gradCapSvg}
  </svg>`;

  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

function getAvatarSrc(pin: MapAlumniPin): string {
  if (pin.avatar_url && /^https?:|^data:image\//.test(pin.avatar_url)) {
    return pin.avatar_url;
  }
  return buildAvatarSvgDataUri(pin);
}

interface ScreenCluster {
  id: string;
  lat: number;
  lng: number;
  city: string;
  members: MapAlumniPin[];
}

export function AlumniMap({
  pins,
  selectedCity,
  selectedPin,
  focusTarget,
  height = 560,
  onSelectCity,
  onSelectPin,
}: {
  pins: MapAlumniPin[];
  selectedCity: string | null;
  selectedPin?: MapAlumniPin | null;
  focusTarget?: MapFocusTarget | null;
  height?: number;
  onSelectCity: (city: string | null) => void;
  onSelectPin?: (pin: MapAlumniPin | null) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const [zoomLevel, setZoomLevel] = useState<number>(3);
  const [myLocation, setMyLocation] = useState<[number, number] | null>(null);
  const [locError, setLocError] = useState<string | null>(null);

  // Ensure Leaflet CSS is loaded once on web
  useEffect(() => {
    if (typeof document === 'undefined') return;
    if (!document.getElementById('leaflet-css-msgi')) {
      const link = document.createElement('link');
      link.id = 'leaflet-css-msgi';
      link.rel = 'stylesheet';
      link.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
      document.head.appendChild(link);
    }
  }, []);

  // Initialize real geographic street/terrain map (CartoDB Voyager + OSM fallback)
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: [22, 15],
      zoom: 2,
      minZoom: 2,
      maxZoom: 18,
      zoomControl: false,
      worldCopyJump: true,
    });

    const streetLayer = L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
      {
        attribution: 'Tiles &copy; Esri &mdash; OpenStreetMap contributors',
        maxZoom: 18,
      }
    );

    let fallbackAdded = false;
    streetLayer.on('tileerror', () => {
      if (!fallbackAdded) {
        fallbackAdded = true;
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          attribution: '&copy; OpenStreetMap contributors',
          maxZoom: 18,
        }).addTo(map);
      }
    });

    streetLayer.addTo(map);

    const group = L.layerGroup().addTo(map);
    mapRef.current = map;
    layerGroupRef.current = group;

    const handleZoom = () => setZoomLevel(map.getZoom());
    map.on('zoomend', handleZoom);

    return () => {
      map.off('zoomend', handleZoom);
      map.remove();
      mapRef.current = null;
      layerGroupRef.current = null;
    };
  }, []);

  // Smooth flyTo when parent requests focus (search match, city chip, or Focus Selected)
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !focusTarget) return;
    map.flyTo([focusTarget.lat, focusTarget.lng], focusTarget.zoom ?? 12, {
      duration: 0.75,
    });
  }, [focusTarget]);

  // Render zoom-aware avatar markers & Snap-style avatar clusters
  const renderMarkers = useCallback(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;
    group.clearLayers();

    // 1. MSEC Institutional Home Hub marker
    const msecIcon = L.divIcon({
      className: 'msgi-msec-hub',
      html: `
        <div style="display:flex;flex-direction:column;align-items:center;transform:translate(-50%,-100%);pointer-events:auto;cursor:pointer;">
          <div style="background:#1A365D;color:#D4AF37;border:2px solid #FFFFFF;border-radius:999px;padding:3px 9px;font-size:10px;font-weight:800;letter-spacing:0.4px;box-shadow:0 4px 12px rgba(15,23,42,0.28);white-space:nowrap;">
            🎓 MSEC Chennai
          </div>
          <div style="width:2px;height:6px;background:#1A365D;"></div>
        </div>
      `,
      iconSize: [0, 0],
    });
    const msecMarker = L.marker(MSEC_CHENNAI, { icon: msecIcon, zIndexOffset: 100 });
    msecMarker.on('click', () => {
      onSelectCity('Chennai');
      map.flyTo(MSEC_CHENNAI, 12, { duration: 0.7 });
    });
    msecMarker.addTo(group);

    // 2. Optional user's own local-only GPS dot (only when user clicked My Location)
    if (myLocation) {
      const meIcon = L.divIcon({
        className: 'msgi-my-loc',
        html: `
          <div style="transform:translate(-50%,-50%);width:18px;height:18px;border-radius:9px;background:#2563EB;border:3px solid #FFFFFF;box-shadow:0 0 0 6px rgba(37,99,235,0.22);"></div>
        `,
        iconSize: [0, 0],
      });
      L.marker(myLocation, { icon: meIcon, zIndexOffset: 900 }).addTo(group);
    }

    // 3. Screen-space clustering based on current zoom level
    const currentZoom = map.getZoom();
    const clusterRadiusPx = currentZoom >= 12 ? 0 : currentZoom >= 8 ? 44 : 58;
    const clusters: ScreenCluster[] = [];

    if (clusterRadiusPx === 0) {
      // High zoom: fan out exact same-coord pins slightly so every avatar is distinct
      const coordBuckets = new Map<string, number>();
      for (const pin of pins) {
        const key = `${pin.latitude.toFixed(3)},${pin.longitude.toFixed(3)}`;
        const idx = coordBuckets.get(key) || 0;
        coordBuckets.set(key, idx + 1);
        const angle = idx * 2.39996; // golden angle
        const offset = idx === 0 ? 0 : 0.008 * Math.sqrt(idx);
        clusters.push({
          id: pin.id,
          lat: pin.latitude + offset * Math.sin(angle),
          lng: pin.longitude + offset * Math.cos(angle),
          city: pin.city,
          members: [pin],
        });
      }
    } else {
      const clusterPoints: { cluster: ScreenCluster; pt: L.Point }[] = [];
      for (const pin of pins) {
        const pt = map.latLngToLayerPoint([pin.latitude, pin.longitude]);
        let matched = false;
        for (const item of clusterPoints) {
          if (item.pt.distanceTo(pt) <= clusterRadiusPx) {
            item.cluster.members.push(pin);
            const n = item.cluster.members.length;
            item.cluster.lat = item.cluster.lat + (pin.latitude - item.cluster.lat) / n;
            item.cluster.lng = item.cluster.lng + (pin.longitude - item.cluster.lng) / n;
            matched = true;
            break;
          }
        }
        if (!matched) {
          clusterPoints.push({
            pt,
            cluster: {
              id: `cl-${pin.id}`,
              lat: pin.latitude,
              lng: pin.longitude,
              city: pin.city,
              members: [pin],
            },
          });
        }
      }
      for (const item of clusterPoints) clusters.push(item.cluster);
    }

    // 4. Draw single avatar markers or overlapping Snap-style cluster pills
    for (const cluster of clusters) {
      if (cluster.members.length === 1) {
        const pin = cluster.members[0];
        const isSelected = selectedPin?.id === pin.id;
        const avatarSrc = getAvatarSrc(pin);
        const shortName = escapeHtml((pin.full_name || 'Alumni').replace(' (Demo)', '').split(' ')[0]);
        const ringColor = isSelected ? '#D4AF37' : '#1A365D';
        const scale = isSelected ? 'scale(1.14)' : 'scale(1)';
        const presenceDot =
          pin.has_live_presence && !pin.is_synthetic
            ? `<span title="Live Consented" style="position:absolute;bottom:1px;right:1px;width:11px;height:11px;border-radius:6px;background:#22C55E;border:2px solid #FFFFFF;"></span>`
            : '';

        const icon = L.divIcon({
          className: 'msgi-avatar-pin',
          html: `
            <div style="display:flex;flex-direction:column;align-items:center;width:72px;transform:${scale};transition:transform 0.18s ease;cursor:pointer;">
              <div style="position:relative;width:46px;height:46px;border-radius:23px;background:#FFFFFF;padding:2.5px;border:2.5px solid ${ringColor};box-shadow:0 6px 16px rgba(15,23,42,0.28);">
                <img src="${avatarSrc}" alt="${escapeHtml(pin.full_name)}" style="width:100%;height:100%;border-radius:50%;object-fit:cover;display:block;" />
                ${presenceDot}
              </div>
              <div style="width:0;height:0;border-left:5px solid transparent;border-right:5px solid transparent;border-top:6px solid ${ringColor};margin-top:-1px;"></div>
              <div style="margin-top:2px;background:${isSelected ? '#1A365D' : 'rgba(255,255,255,0.96)'};color:${isSelected ? '#FFFFFF' : '#0F172A'};padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;box-shadow:0 2px 8px rgba(15,23,42,0.16);border:1px solid ${isSelected ? '#D4AF37' : 'rgba(26,54,93,0.12)'};white-space:nowrap;">
                ${shortName}
              </div>
            </div>
          `,
          iconSize: [72, 74],
          iconAnchor: [36, 54],
        });

        const marker = L.marker([cluster.lat, cluster.lng], {
          icon,
          zIndexOffset: isSelected ? 800 : 300,
        });
        marker.on('click', () => {
          onSelectCity(pin.city);
          onSelectPin?.(pin);
          map.panTo([cluster.lat, cluster.lng], { animate: true });
        });
        marker.addTo(group);
      } else {
        // Overlapping multi-avatar cluster pill (like the social map reference)
        const topMembers = cluster.members.slice(0, 3);
        const isSelectedCluster = selectedCity === cluster.city;
        const avatarsHtml = topMembers
          .map((m, i) => {
            const src = getAvatarSrc(m);
            const ml = i === 0 ? '0px' : '-11px';
            return `<img src="${src}" alt="${escapeHtml(m.full_name)}" style="width:32px;height:32px;border-radius:16px;border:2.5px solid #FFFFFF;object-fit:cover;margin-left:${ml};background:#F8FAFC;position:relative;z-index:${3 - i};" />`;
          })
          .join('');

        const cityLabel = escapeHtml(cluster.city);
        const icon = L.divIcon({
          className: 'msgi-cluster-pill',
          html: `
            <div style="display:flex;flex-direction:column;align-items:center;width:130px;cursor:pointer;">
              <div style="display:flex;align-items:center;background:#FFFFFF;border:2px solid ${isSelectedCluster ? '#D4AF37' : '#1A365D'};border-radius:999px;padding:3px 8px 3px 4px;box-shadow:0 6px 18px rgba(15,23,42,0.24);gap:5px;">
                <div style="display:flex;align-items:center;">
                  ${avatarsHtml}
                </div>
                <span style="background:#1A365D;color:#D4AF37;border-radius:999px;padding:2px 7px;font-size:11px;font-weight:800;line-height:1.2;">
                  ${cluster.members.length}
                </span>
              </div>
              <div style="margin-top:3px;background:rgba(255,255,255,0.95);color:#1A365D;padding:2px 8px;border-radius:999px;font-size:10.5px;font-weight:700;box-shadow:0 2px 6px rgba(15,23,42,0.14);white-space:nowrap;">
                ${cityLabel}
              </div>
            </div>
          `,
          iconSize: [130, 62],
          iconAnchor: [65, 31],
        });

        const marker = L.marker([cluster.lat, cluster.lng], {
          icon,
          zIndexOffset: isSelectedCluster ? 600 : 400,
        });
        marker.on('click', () => {
          onSelectCity(cluster.city);
          const bounds = L.latLngBounds(cluster.members.map((m) => [m.latitude, m.longitude] as [number, number]));
          if (currentZoom < 12) {
            map.flyToBounds(bounds.pad(0.35), { maxZoom: 13, duration: 0.7 });
          } else {
            onSelectPin?.(cluster.members[0]);
          }
        });
        marker.addTo(group);
      }
    }
  }, [pins, selectedCity, selectedPin, myLocation, onSelectCity, onSelectPin]);

  useEffect(() => {
    renderMarkers();
  }, [renderMarkers, zoomLevel]);

  const handleZoomIn = () => mapRef.current?.zoomIn();
  const handleZoomOut = () => mapRef.current?.zoomOut();
  const handleResetWorld = () => {
    onSelectCity(null);
    onSelectPin?.(null);
    mapRef.current?.flyTo([22, 15], 2, { duration: 0.7 });
  };
  const handleFocusSelected = () => {
    if (!selectedPin || !mapRef.current) return;
    mapRef.current.flyTo([selectedPin.latitude, selectedPin.longitude], 13, { duration: 0.7 });
  };
  const handleMyLocation = () => {
    setLocError(null);
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setLocError('Geolocation unavailable in this browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coords: [number, number] = [pos.coords.latitude, pos.coords.longitude];
        setMyLocation(coords);
        mapRef.current?.flyTo(coords, 12, { duration: 0.8 });
      },
      () => {
        setLocError('Location permission denied.');
      },
      { enableHighAccuracy: false, timeout: 8000 }
    );
  };

  return (
    <View style={[styles.mapShell, { height }]}>
      <div
        ref={containerRef}
        aria-label="Global Connect Interactive Alumni Map"
        style={{ width: '100%', height: '100%' }}
      />

      {/* Floating Map Controls (Bottom Right, inspired by reference) */}
      <View style={styles.controlsRail}>
        <TouchableOpacity
          style={styles.controlCircleBtn}
          onPress={handleMyLocation}
          accessibilityLabel="Center on my location"
        >
          <Text style={styles.controlIcon}>⌖</Text>
        </TouchableOpacity>
        {selectedPin ? (
          <TouchableOpacity
            style={[styles.controlCircleBtn, styles.controlGoldBtn]}
            onPress={handleFocusSelected}
            accessibilityLabel="Focus selected alumni"
          >
            <Text style={styles.controlIcon}>📍</Text>
          </TouchableOpacity>
        ) : null}
        <View style={styles.zoomPill}>
          <TouchableOpacity style={styles.zoomHalfBtn} onPress={handleZoomIn} accessibilityLabel="Zoom in">
            <Text style={styles.zoomText}>+</Text>
          </TouchableOpacity>
          <View style={styles.zoomDivider} />
          <TouchableOpacity style={styles.zoomHalfBtn} onPress={handleZoomOut} accessibilityLabel="Zoom out">
            <Text style={styles.zoomText}>−</Text>
          </TouchableOpacity>
        </View>
        <TouchableOpacity
          style={styles.controlCircleBtn}
          onPress={handleResetWorld}
          accessibilityLabel="Reset global map view"
        >
          <Text style={styles.controlIcon}>🌐</Text>
        </TouchableOpacity>
      </View>

      {locError ? (
        <View style={styles.locToast}>
          <Text style={styles.locToastText}>{locError}</Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  mapShell: {
    width: '100%',
    borderRadius: 18,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: Colors.border,
    backgroundColor: '#E6EFF8',
    position: 'relative',
  },
  controlsRail: {
    position: 'absolute',
    right: 14,
    bottom: 24,
    gap: 8,
    alignItems: 'center',
    zIndex: 500,
  },
  controlCircleBtn: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: 'rgba(255,255,255,0.96)',
    borderWidth: 1,
    borderColor: 'rgba(26,54,93,0.16)',
    alignItems: 'center',
    justifyContent: 'center',
    shadowColor: '#0F172A',
    shadowOpacity: 0.16,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 3 },
  },
  controlGoldBtn: {
    borderColor: Colors.accent,
    backgroundColor: '#FFFBEB',
  },
  controlIcon: {
    fontSize: 18,
    color: Colors.primary,
    fontWeight: '700',
  },
  zoomPill: {
    backgroundColor: 'rgba(255,255,255,0.96)',
    borderRadius: 21,
    borderWidth: 1,
    borderColor: 'rgba(26,54,93,0.16)',
    overflow: 'hidden',
    shadowColor: '#0F172A',
    shadowOpacity: 0.16,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 3 },
  },
  zoomHalfBtn: {
    width: 42,
    height: 36,
    alignItems: 'center',
    justifyContent: 'center',
  },
  zoomDivider: {
    height: 1,
    backgroundColor: Colors.border,
    marginHorizontal: 8,
  },
  zoomText: {
    fontSize: 18,
    fontWeight: '700',
    color: Colors.primary,
  },
  locToast: {
    position: 'absolute',
    bottom: 16,
    left: 16,
    backgroundColor: 'rgba(15,23,42,0.88)',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
    zIndex: 500,
  },
  locToastText: {
    color: '#FFFFFF',
    fontSize: Typography.fontSize.xs,
    fontWeight: '600',
  },
});
