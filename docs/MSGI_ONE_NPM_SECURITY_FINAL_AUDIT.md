# MSGI One — NPM Security & Dependency Final Audit

**Audit Date**: 2026-11-29  
**Target**: [apps/mobile/package.json](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/package.json) & [apps/mobile/package-lock.json](file:///c:/Users/kalyaanasundar.a/Downloads/Msgi-one-1-deploy-staging-hosted%20(1)/Msgi-one-1-deploy-staging-hosted/apps/mobile/package-lock.json)  
**Expo / React Native Baseline**: `expo@~52.0.0` (`52.0.49`), `expo-router@~4.0.0`, `react-native@0.76.5`, `react@18.3.1`

---

## 1. Summary (Before vs. After Remediation)

| Metric | Initial Baseline | After Overrides + `decode-uri-component` Fix |
| :--- | :---: | :---: |
| **Total Vulnerabilities** | `25` | **`19`** |
| **Critical** | `1` (`tar`) | **`0`** |
| **High** | `7` | **`1`** |
| **Moderate** | `17` | **`18`** |
| **Low / Info** | `0` | **`0`** |
| **`npm ls --depth=0` Peer/Invalid Errors** | — | **`0`** |

Both `npm audit --json` (full) and `npm audit --omit=dev --json` (production dependencies) report identical counts: `{"info":0,"low":0,"moderate":18,"high":1,"critical":0,"total":19}` (because `expo` is listed in `dependencies` and pulls `@expo/cli` and `metro`).

---

## 2. Remediations Applied & Verified

1. **`tar` (`>=7.5.21` override)** — Eliminated `1` Critical and `4` High vulnerabilities.
2. **`@xmldom/xmldom` (`>=0.8.15` override)** & **`postcss` (`>=8.5.23` override)** — Resolved safe transitive patches without breaking Expo 52.
3. **`decode-uri-component` (`>=0.5.1` override)** — Upgraded `0.2.2` → `0.5.1`, eliminating `2` High advisories (`GHSA-vcc3-ghjq-m6fr`, `GHSA-qr28-fpjm-wq7f`) while preserving `query-string@7.1.3` (which we verified via `expo export --platform web` is required at runtime by `expo-router/build/fork/getPathFromState.js`).

---

## 3. Remaining Residual Risks (`ACCEPTED RISK` — 1 High, 18 Moderate)

### A. Remaining High Vulnerability (1)
- **Package**: `image-size` (`1.2.1` installed; vulnerable `0.6.3 - 2.0.2`)
- **Advisories**: `GHSA-5p2g-fcmc-qvqq` (JXL/HEIF DoS), `GHSA-w3rx-r6r6-pgpr` (ICNS DoS)
- **Dependency Path**: `expo@52.0.49` → `@expo/metro-config` / `metro` → `node_modules/metro/node_modules/image-size`
- **Scope & Reachability**: **Build-time only**. Metro invokes `image-size` solely when bundling local static image assets (`expo export` / `metro`). It is not bundled into the client runtime and never parses untrusted user uploads.
- **Why Not Patched Now**: Overriding `image-size` to `>=2.0.3` (latest `2.2.0`) broke Metro 0.81 (`TypeError: getImageSize is not a function` in `metro/src/Assets.js`).
- **Compensating Controls & Future Remediation**: Only trusted local repository assets are bundled; remediated when upgrading Expo SDK 52 → Expo 58.

### B. Remaining Moderate Vulnerabilities (18)
1. **`glob` (`10.5.0`, vulnerable `9.0.0 - 14.0.1`, `GHSA-3g3m-2fjr-6pw4`) & `minimatch` (`9.0.9`, vulnerable `7.0.0 - 11.0.0`, `GHSA-g3hv-75wg-m249`)**
   - **Dependency Paths**: `node_modules/glob` and `node_modules/glob/node_modules/minimatch` via `@expo/cli`, `@expo/config`, `@expo/config-plugins`, `@expo/metro-config`, `@expo/prebuild-config`, `expo`, `expo-constants`, `expo-asset`, `expo-linking`, `expo-router`, `cacache`, `sucrase`.
   - **Scope & Reachability**: **Build/CLI-time only** (`AbortSignal` cancellation bypass / globparts ReDoS). Neither `glob` nor `minimatch` is exposed to untrusted user input in the React Native/Web runtime.
   - **Why Not Patched Now**: `glob@14.0.6` and `minimatch@11.0.9` are major-version jumps incompatible with Expo 52 CLI internals; `npm audit` flags them as requiring `expo@58.1.0` (`isSemVerMajor: true`).
2. **`uuid` (`8.3.2` and `7.0.3`, vulnerable `<11.1.1`, `GHSA-w5hq-g745-h8pq`)**
   - **Dependency Paths**: `node_modules/uuid` (`@expo/cli` → `@expo/rudder-sdk-node` → `@expo/bunyan`) and `node_modules/xcode/node_modules/uuid` (`@expo/config-plugins` → `xcode`).
   - **Scope & Reachability**: **Build/CLI-time only** (missing buffer bounds check in `v3`/`v5`/`v6` when optional `buf` is passed).
   - **Why Not Patched Now**: Upgrading `uuid` across 4–7 major versions (`7.x`/`8.x` → `11.1.1+`) breaks CommonJS consumers (`xcode`, `@expo/bunyan`).

---

## 4. Verification Evidence
- `npm audit --json`: `{"info":0,"low":0,"moderate":18,"high":1,"critical":0,"total":19}`
- `npm audit --omit=dev --json`: `{"info":0,"low":0,"moderate":18,"high":1,"critical":0,"total":19}`
- `npm ls --depth=0`: `0` peer/invalid errors
- `npx tsc --noEmit` (`0`), `npm run lint` (`0`), `npx expo-doctor` (`18/18`), `npx expo export --platform web` (`691` modules, `1.33 MB`, exit `0`), Playwright E2E (`2 passed`, exit `0`).
