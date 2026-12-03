/**
 * MSGI One — Procedural Geographic Earth Texture Generator (Equirectangular)
 * Draws accurate simplified continental polygons, bathymetric ocean shading,
 * polar ice caps, subtle graticule lines, and night-side city light clusters
 * onto HTML5 Canvases for Three.js without external copyrighted tile dependencies.
 */

import * as THREE from 'three';

// Simplified real-world continental & major island polygons in [lon, lat] degrees
const CONTINENTS: [number, number][][] = [
  // North America
  [
    [-168, 65], [-160, 71], [-135, 70], [-115, 73], [-95, 74], [-80, 70], [-65, 62],
    [-55, 52], [-60, 46], [-70, 42], [-75, 35], [-81, 25], [-83, 29], [-90, 29],
    [-97, 26], [-96, 19], [-87, 21], [-83, 10], [-78, 8], [-85, 11], [-92, 15],
    [-105, 20], [-110, 24], [-117, 32], [-124, 40], [-125, 49], [-136, 58], [-152, 60], [-166, 60],
  ],
  // Greenland
  [[-52, 60], [-44, 60], [-22, 70], [-18, 81], [-50, 82], [-70, 77], [-55, 68]],
  // South America
  [
    [-78, 9], [-72, 12], [-62, 10], [-50, 1], [-35, -6], [-38, -14], [-40, -22],
    [-48, -28], [-53, -34], [-62, -41], [-66, -50], [-68, -55], [-74, -52],
    [-73, -42], [-71, -30], [-70, -18], [-77, -12], [-81, -5], [-79, 2],
  ],
  // Europe
  [
    [-9, 37], [-9, 43], [-2, 43], [-5, 48], [2, 51], [8, 54], [8, 58], [5, 61],
    [15, 69], [28, 71], [32, 69], [28, 60], [21, 55], [14, 54], [24, 48],
    [29, 46], [29, 41], [23, 38], [16, 38], [12, 43], [8, 44], [3, 42], [-5, 36],
  ],
  // UK & Ireland
  [[-6, 50], [1, 51], [-1, 55], [-3, 58], [-6, 57], [-5, 53]],
  // Africa
  [
    [-17, 15], [-13, 28], [-6, 36], [10, 37], [12, 33], [25, 32], [33, 31],
    [43, 12], [51, 12], [49, 4], [41, -2], [40, -11], [35, -20], [31, -29],
    [20, -35], [15, -26], [12, -16], [9, -2], [9, 4], [2, 6], [-8, 5], [-15, 11],
  ],
  // Madagascar
  [[44, -25], [47, -25], [50, -15], [49, -12], [44, -18]],
  // Asia + India + SE Asia
  [
    [28, 41], [36, 37], [35, 31], [43, 13], [55, 22], [60, 25], [68, 23],
    [72, 20], [77, 8], [80, 13], [86, 20], [92, 21], [98, 15], [103, 2],
    [104, 10], [109, 13], [108, 21], [116, 23], [122, 31], [120, 38], [127, 35],
    [129, 40], [141, 53], [162, 60], [178, 66], [160, 70], [120, 73], [95, 76],
    [70, 72], [55, 68], [32, 69], [30, 58], [35, 46],
  ],
  // Japan
  [[130, 31], [136, 34], [141, 38], [145, 44], [140, 42], [135, 36], [130, 33]],
  // Indonesia / Borneo / Sumatra
  [[95, 5], [105, -6], [114, -8], [106, -3], [99, 2]],
  [[109, 1], [117, 5], [118, -3], [111, -3]],
  // Australia
  [
    [114, -22], [122, -17], [130, -12], [136, -12], [142, -11], [146, -18],
    [153, -27], [150, -37], [140, -38], [131, -32], [121, -34], [115, -34], [114, -27],
  ],
  // New Zealand
  [[167, -46], [174, -41], [178, -37], [173, -35], [170, -42]],
  // Antarctica
  [[-180, -72], [-120, -73], [-60, -65], [0, -70], [60, -68], [120, -67], [180, -72], [180, -90], [-180, -90]],
];

const MAJOR_CITY_LIGHTS: [number, number][] = [
  [80.27, 13.08], [77.59, 12.97], [72.88, 19.08], [77.21, 28.61], // India
  [139.69, 35.69], [135.50, 34.69], [103.82, 1.35], [114.17, 22.32], [121.47, 31.23], // East/SE Asia
  [-0.13, 51.51], [2.35, 48.86], [13.40, 52.52], [4.90, 52.37], [12.50, 41.90], // Europe
  [-122.42, 37.77], [-74.01, 40.71], [-87.63, 41.88], [-79.38, 43.65], [-118.24, 34.05], // North America
  [-46.63, -23.55], [-58.38, -34.60], [55.27, 25.20], [18.42, -33.92], [151.21, -33.87], // Global hubs
];

function lonToX(lon: number, w: number): number {
  return ((lon + 180) / 360) * w;
}

function latToY(lat: number, h: number): number {
  return ((90 - lat) / 180) * h;
}

export function createEarthDayTexture(): THREE.CanvasTexture {
  const w = 1024;
  const h = 512;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d')!;

  // Bathymetric ocean gradient
  const oceanGrad = ctx.createLinearGradient(0, 0, 0, h);
  oceanGrad.addColorStop(0, '#13315C');
  oceanGrad.addColorStop(0.5, '#0B2545');
  oceanGrad.addColorStop(1, '#13315C');
  ctx.fillStyle = oceanGrad;
  ctx.fillRect(0, 0, w, h);

  // Subtle lat/lon graticule
  ctx.strokeStyle = 'rgba(148, 197, 255, 0.10)';
  ctx.lineWidth = 1;
  for (let lon = -150; lon <= 150; lon += 30) {
    const x = lonToX(lon, w);
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
    ctx.stroke();
  }
  for (let lat = -60; lat <= 60; lat += 30) {
    const y = latToY(lat, h);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }

  // Continents with subtle coastal rim & landmass gradient
  const landGrad = ctx.createLinearGradient(0, 0, 0, h);
  landGrad.addColorStop(0, '#CBD5E1');
  landGrad.addColorStop(0.18, '#3B6E52');
  landGrad.addColorStop(0.5, '#2E5E4E');
  landGrad.addColorStop(0.82, '#3B6E52');
  landGrad.addColorStop(1, '#E2E8F0');

  ctx.fillStyle = landGrad;
  ctx.strokeStyle = 'rgba(186, 230, 253, 0.45)';
  ctx.lineWidth = 1.5;

  for (const poly of CONTINENTS) {
    ctx.beginPath();
    poly.forEach(([lon, lat], idx) => {
      const x = lonToX(lon, w);
      const y = latToY(lat, h);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.needsUpdate = true;
  return tex;
}

export function createEarthNightTexture(): THREE.CanvasTexture {
  const w = 1024;
  const h = 512;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d')!;

  ctx.fillStyle = '#040B1A';
  ctx.fillRect(0, 0, w, h);

  // Subtle dark landmass silhouette on night side
  ctx.fillStyle = '#0A162D';
  for (const poly of CONTINENTS) {
    ctx.beginPath();
    poly.forEach(([lon, lat], idx) => {
      const x = lonToX(lon, w);
      const y = latToY(lat, h);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.closePath();
    ctx.fill();
  }

  // Warm urban city light clusters
  for (const [lon, lat] of MAJOR_CITY_LIGHTS) {
    const cx = lonToX(lon, w);
    const cy = latToY(lat, h);
    const rad = ctx.createRadialGradient(cx, cy, 0, cx, cy, 10);
    rad.addColorStop(0, 'rgba(253, 224, 71, 0.95)');
    rad.addColorStop(0.4, 'rgba(245, 158, 11, 0.45)');
    rad.addColorStop(1, 'rgba(245, 158, 11, 0)');
    ctx.fillStyle = rad;
    ctx.beginPath();
    ctx.arc(cx, cy, 10, 0, Math.PI * 2);
    ctx.fill();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.needsUpdate = true;
  return tex;
}
