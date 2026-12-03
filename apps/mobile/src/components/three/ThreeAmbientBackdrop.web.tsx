import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';

export function ThreeAmbientBackdrop() {
  const hostRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || typeof window === 'undefined') return;

    let renderer: THREE.WebGLRenderer | null = null;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' });
    } catch {
      return;
    }

    const width = host.clientWidth || window.innerWidth;
    const height = host.clientHeight || window.innerHeight;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(width, height);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';
    host.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / Math.max(height, 1), 0.1, 100);
    camera.position.set(0, 0, 14);

    // Subtle 3D wireframe polyhedra in MSGI Navy & Gold
    const icoGeo = new THREE.IcosahedronGeometry(2.3, 0);
    const icoMat = new THREE.MeshBasicMaterial({
      color: 0x1a365d,
      wireframe: true,
      transparent: true,
      opacity: 0.08,
    });
    const icoMesh = new THREE.Mesh(icoGeo, icoMat);
    icoMesh.position.set(5.4, 2.4, -2);
    scene.add(icoMesh);

    const octGeo = new THREE.OctahedronGeometry(1.7, 0);
    const octMat = new THREE.MeshBasicMaterial({
      color: 0xd4af37,
      wireframe: true,
      transparent: true,
      opacity: 0.12,
    });
    const octMesh = new THREE.Mesh(octGeo, octMat);
    octMesh.position.set(-5.2, -2.1, -1.5);
    scene.add(octMesh);

    // 3D constellation particles
    const count = 48;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      positions[i * 3] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * 18 - 9;
      positions[i * 3 + 1] = (Math.cos(i * 78.233) * 19341.123 % 1) * 11 - 5.5;
      positions[i * 3 + 2] = ((i % 7) - 3) * 1.2;
    }
    const ptsGeo = new THREE.BufferGeometry();
    ptsGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const ptsMat = new THREE.PointsMaterial({
      color: 0x1a365d,
      size: 0.09,
      transparent: true,
      opacity: 0.18,
    });
    const points = new THREE.Points(ptsGeo, ptsMat);
    scene.add(points);

    const reducedMotion =
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let rafId = 0;
    const animate = () => {
      if (!reducedMotion) {
        icoMesh.rotation.y += 0.0022;
        icoMesh.rotation.x += 0.0012;
        octMesh.rotation.y -= 0.0028;
        octMesh.rotation.z += 0.0015;
        points.rotation.y += 0.0006;
      }
      renderer?.render(scene, camera);
      if (!reducedMotion) {
        rafId = window.requestAnimationFrame(animate);
      }
    };
    animate();

    const onResize = () => {
      if (!host || !renderer) return;
      const w = host.clientWidth || window.innerWidth;
      const h = host.clientHeight || window.innerHeight;
      camera.aspect = w / Math.max(h, 1);
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', onResize);

    return () => {
      window.removeEventListener('resize', onResize);
      if (rafId) window.cancelAnimationFrame(rafId);
      icoGeo.dispose();
      icoMat.dispose();
      octGeo.dispose();
      octMat.dispose();
      ptsGeo.dispose();
      ptsMat.dispose();
      renderer?.dispose();
      if (renderer?.domElement && renderer.domElement.parentNode === host) {
        host.removeChild(renderer.domElement);
      }
    };
  }, []);

  return (
    <div
      ref={hostRef}
      aria-hidden="true"
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
        zIndex: 0,
        overflow: 'hidden',
      }}
    />
  );
}
