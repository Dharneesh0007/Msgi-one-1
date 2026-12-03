# MSGI One — React Three Fiber 3D Implementation

**Date**: 2026-11-29  
**Packages**: `three@0.170.0`, `@react-three/fiber@8.18.0` (React 18.3.1 compatible), `@types/three@0.170.0`

---

## 1. Platform Compatibility & Fallbacks
- **Web ([NetworkScene3D.web.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/components/three/NetworkScene3D.web.tsx))**: Uses `@react-three/fiber` `Canvas` (`dpr={[1, 1.5]}`) + `THREE.InstancedMesh` (`32` instanced alumni nodes in MSGI Deep Navy & Gold + orbital torus ring), wrapped in `Suspense` and a `WebGLBoundary` error boundary.
- **Native / Reduced-Motion Fallback ([NetworkScene3D.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/components/three/NetworkScene3D.tsx))**: Renders a clean non-WebGL institutional card on iOS/Android and pauses rotation when `prefers-reduced-motion: reduce` is enabled.
- **Selective Placement**: Rendered on the Home Dashboard ([index.tsx](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/src/app/%28tabs%29/index.tsx)) without blocking navigation or form interactions.
- **Bundle Impact**: Web bundle exported cleanly (`705` modules, `2.19 MB`).
