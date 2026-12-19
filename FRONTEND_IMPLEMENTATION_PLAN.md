# Saboot Netra — Frontend Implementation Plan (Beginner Edition)

**Source documents analysed:** `README.md`, `TECHNICAL_DOCUMENTATION.md`, `TECHNOLOGY_STACK.md`, `Minor Project.pptx`
**Scope:** the React web dashboard only (the `frontend/` folder). The FastAPI backend is treated as an external REST service.
**Status:** every file in this plan exists in `frontend/`, `npm install` + `npm run build` succeed, and the built bundle serves without errors.

---

## 0. What we are building, in one paragraph

Saboot Netra ("Evidence Eye") is a CCTV forensic workstation. The frontend is a single-page React app with a clean, flat sidebar layout and ten screens: a Dashboard, the 4-in-1 Diagnostic Studio, Device Adapters, Evidence Ingestion, Deleted Recovery (sector carver), Hash Integrity (tamper simulator), Master Timeline (clock normalization), Video HUD (canvas bounding boxes), Custody Ledger (blockchain-style chain), and Section 65B Reports. It talks to FastAPI over `fetch`, and when the backend is offline it automatically switches to built-in demo data so a presentation never breaks.

---

## 1. Allowed technology (strictly from the documents)

| Technology | Where the documents name it | How this plan uses it |
| :--- | :--- | :--- |
| **React 19** (`^19.2.8`) | Tech stack table, slide 6 ("React.js") | All UI as function components with hooks (`useState`, `useEffect`, `useRef`, `useMemo`). |
| **Vite 8** (`^8.3.0`) | Tech stack table, `vite.config.js` | Dev server with `/api` proxy, production bundler to `dist/`. |
| **Lucide React** (`^1.44.0`) | Tech stack table, `Sidebar.jsx` | Every icon in the sidebar, panels, badges and buttons. |
| **Vanilla CSS tokens** | "Zero heavy CSS framework overhead", `index.css` | One `index.css` with `:root` variables: a flat light theme, one blue accent, three status colours, responsive grid. |
| **HTML5 Canvas 2D** | `VideoPlayerView.jsx`, `RecoveryView.jsx` | Bounding-box HUD over `<video>`, carved keyframe viewer, ELA heatmap. |
| **HTML5 Video** | "HTML5 Video & Canvas HUD Overlay" | Local playback through a Blob URL. |
| **Web Crypto API** | `crypto.subtle.digest` in `RecoveryView.jsx`, `IntegrityView.jsx` | Client-side SHA-256 of files, chain-of-custody re-verification. |
| **File / FileReader / Blob APIs** | "HTML5 File & Blob APIs", "FileReader API" | Drag-and-drop ingestion, raw byte scanning, `URL.createObjectURL` previews, downloads. |
| **fetch** (browser built-in) | "HTTP/REST (JSON & Binary Streams)" | `services/api.js`; no HTTP library is introduced. |
| **Node 22 + Nginx Alpine** | Frontend Dockerfile description | Multi-stage `Dockerfile` and `nginx.conf` with SPA fallback and `/api/` proxy. |
| **JSON / CSV export** | Slide 6 & 7, "Multi-Format Export" | Built in-browser with `Blob`; PDF comes from the backend (ReportLab). |

**Not used on purpose:** no router library (the docs call `App.jsx` the "Navigation Router", so navigation is React state), no state-management library, no CSS framework, no TypeScript, no HTTP client library.

---

## 2. Gaps flagged separately

These are the only things not literally named in the documents. Each is either a hard requirement of a named tool or an unavoidable assumption.

| Gap | Why it is needed | Decision |
| :--- | :--- | :--- |
| `@vitejs/plugin-react` (dev dependency) | Vite cannot compile JSX without its official React plugin. It is part of Vite's own React template, not a third-party addition. **Critical gap.** | Added to `devDependencies`. |
| `src/main.jsx` | Vite's standard entry file that mounts `<App />`. The docs list `App.jsx` and `index.html` but omit the mount file. | Added (7 lines). |
| `nginx.conf` | The docs describe Nginx behaviour (gzip, SPA fallback, `/api/` proxy) but do not show the file. | Added. |
| `src/utils/` folder | Not in the documented tree. Holds the hashing, custody, signature and format helpers so views stay short. Pure JavaScript, no dependency. | Added; could be merged into `services/` if you prefer the exact documented tree. |
| REST endpoint paths | The docs name only `POST /forensic/universal-diagnose`. All other paths in `services/api.js` are reasonable guesses that follow the module names. | Every path lives in one file; change them there when wiring the real backend. |
| MD5 in the browser | Web Crypto implements SHA-256 but **not MD5**. | The MD5 half of the dual hash is always computed by the backend (`hashlib`). The UI displays it. |

---

## 3. Folder layout

```
frontend/
├── index.html                  HTML shell with <div id="root">
├── package.json                React 19, Vite 8, Lucide React, @vitejs/plugin-react
├── vite.config.js              React plugin + /api proxy to FastAPI :8000
├── .env.example                VITE_API_BASE_URL=/api
├── .gitignore
├── Dockerfile                  Node 22 Alpine build -> Nginx Alpine runtime
├── nginx.conf                  gzip, SPA fallback, /api/ -> forensic_backend:8000
└── src/
    ├── main.jsx                Mounts <App /> (React 19 createRoot)
    ├── App.jsx                 Sidebar + Header + state-based navigation
    ├── index.css               Design system tokens (flat light theme), layout
    ├── components/
    │   ├── Sidebar.jsx         Brand + nav buttons (Lucide icons)
    │   ├── Header.jsx          View title, case selector, backend status pill
    │   ├── Panel.jsx           Card with title/icon/actions
    │   ├── StatCard.jsx        Big-number tile
    │   ├── Badge.jsx           Colour pill + toneFor() label→colour map
    │   ├── FileDropZone.jsx    Drag-and-drop / click file picker
    │   └── HashDisplay.jsx     Monospace hash box with mismatch highlight
    ├── services/
    │   ├── api.js              fetch wrapper, every endpoint, mock fallback
    │   └── mockData.js         Demo cases, evidence, cameras, events, ledger…
    ├── utils/
    │   ├── crypto.js           SHA-256 via crypto.subtle
    │   ├── custody.js          Chain sealing + verification maths
    │   ├── signatures.js       NALU/DHAV/JPEG scanner, vendor magic bytes, hex dump
    │   └── format.js           bytes, clocks, dates, offsets, downloadBlob
    └── views/
        ├── DashboardView.jsx          Accuracy HUD, pipeline, case table
        ├── UniversalScannerView.jsx   4-in-1 Diagnostic Studio + in-browser ELA
        ├── AdaptersView.jsx           Vendor adapters + header hex dump + magic match
        ├── EvidenceView.jsx           Write-blocked ingestion + RTSP intake
        ├── RecoveryView.jsx           Sector carver + Canvas keyframe viewer
        ├── IntegrityView.jsx          Dual-hash verify + bit-flip tamper simulator
        ├── TimelineView.jsx           Clock offsets + master timeline tracks
        ├── VideoPlayerView.jsx        <video> + Canvas bounding-box HUD + dual OSD
        ├── LedgerView.jsx             Blockchain explorer + verify + tamper demo
        └── ReportsView.jsx            Section 65B PDF + JSON/CSV export
```

---

## 4. Ordered build steps

Each step ends with a "check" you can run so you always know the app still works. Build in this order because each layer only depends on the layers above it.

### Step 0 — Prerequisites
- Install Node.js 22 or newer (`node --version`).
- Optional: run the FastAPI backend on port 8000. The UI works without it (demo mode).

### Step 1 — Project scaffold (config files)
Files: `package.json`, `vite.config.js`, `index.html`, `.env.example`, `.gitignore`

**Why it works:** `package.json` pins exactly the libraries from the docs. `vite.config.js` registers the React plugin and proxies `/api` to `127.0.0.1:8000`, so the browser calls `http://localhost:5173/api/...` and Vite forwards it, which avoids CORS entirely. `index.html` is Vite's entry and loads `src/main.jsx` as an ES module.

**Check:**
```bash
cd frontend
npm install
```

### Step 2 — Design system (`src/index.css`) and entry (`src/main.jsx`)
**Why it works:** All colours are CSS custom properties on `:root`. The scheme is deliberately simple: light gray page, white panels, one blue accent (`--cyan`), and three status colours (green `--emerald`, amber `--amber`, red `--crimson`). The remaining names (`--purple`, `--mint`) are kept so components need no changes, but they map onto neutral slate and green. Components only ever write `var(--cyan)`, so the theme is changeable in one place; swapping back to the dark glass look from the spec means editing `:root` only. The layout is a flex shell: fixed sidebar, flexible main column. `main.jsx` is the only file that touches the DOM directly (`createRoot`).

### Step 3 — Pure helpers (`src/utils/`)
Files: `crypto.js`, `custody.js`, `signatures.js`, `format.js`

**Why it works:** These have no React in them, so they are easy to reason about and test in isolation.
- `crypto.js`: `crypto.subtle.digest("SHA-256", bytes)` returns an ArrayBuffer; `toHex` turns it into the familiar 64-character string.
- `custody.js`: implements the spec's formula `CurrentHash = SHA256(PrevHash + Timestamp + Actor + Action + Payload)`. `sealChain` builds a chain, `verifyChain` walks it and reports the first broken block.
- `signatures.js`: byte patterns from the spec (`00 00 00 01 67`, `DHAV`, `FF D8 FF`, vendor magic "HIK", "DAHUA", "CPPLUS"). `scanBuffer` is a simple linear scan over a `Uint8Array`.
- `format.js`: bytes, clock, date and offset formatting plus `downloadBlob`, which creates an `<a download>` and clicks it.

### Step 4 — Data layer (`src/services/`)
Files: `mockData.js`, `api.js`

**Why it works:** Views never call `fetch` directly. `api.js` exposes one function per backend capability. Each is wrapped in `withFallback(call, mock)`: if the request throws (backend down, wrong URL, timeout via `AbortController`), the mock data is returned and a warning is logged. The Header shows "Demo mode" so the audience knows. `mockData.js` mirrors the field names of the SQLAlchemy models in the spec (`hash_sha256`, `clock_offset_seconds`, `bbox_x`, `cluster_offset`, …) so swapping to real data changes nothing in the views.

**Check:** `npm run dev`, open the browser console, confirm `[api] backend unavailable` warnings appear only when FastAPI is off.

### Step 5 — Shared components and the shell
Files: `components/*.jsx`, `App.jsx`

**Why it works:** `App.jsx` holds three pieces of state: which view is active, which case is selected, and whether the backend is online. `NAV_ITEMS` is a plain array pairing an id, label, Lucide icon and view component; the Sidebar renders buttons from it and `App` renders `NAV_ITEMS.find(...).view`. That is the entire "router". The `key` on the rendered view forces a fresh mount when the case changes, so each view's `useEffect` reloads its data.

**Check:** `npm run dev` → sidebar shows ten entries, clicking them swaps the main area, header shows the case dropdown.

### Step 6 — Views, in order of difficulty
Build them in this order; each introduces one new idea.

1. **DashboardView** — only reads data and renders tiles/tables. Teaches `useEffect` + `useState`.
2. **AdaptersView** — first file interaction. `file.slice(0, 256).arrayBuffer()` reads only the header; `identifyVendor` matches magic bytes; `hexDump` prints it. Teaches that the browser can inspect bytes without uploading.
3. **EvidenceView** — hashing before upload (`sha256File`), then `FormData` POST. Teaches the ingestion flow: hash → lock → copy.
4. **IntegrityView** — the tamper demo. Keep the original bytes and a working copy; XOR one byte in the copy; re-hash; the hashes differ → "TAMPER DETECTED". Teaches why a single bit matters.
5. **LedgerView** — seal mock events into a chain on load; "Verify chain" recomputes every hash; "Tamper block #2" edits an actor name without re-hashing so the verification pinpoints block #2 and marks later blocks untrusted.
6. **RecoveryView** — `FileReader.readAsArrayBuffer` → `scanBuffer` → carve JPEGs between `FF D8` and `FF D9` → draw them on a `<canvas>` with prev/next buttons → export fragments with `downloadBlob`. Teaches carving end-to-end.
7. **TimelineView** — `normalized = original + offset` computed with `useMemo`; each camera is a track and events are absolutely positioned dots at `(t − min) / span`. Toggle between original and normalized to show the clocks lining up.
8. **VideoPlayerView** — a `<canvas>` absolutely positioned over `<video>`; a `requestAnimationFrame` loop clears and redraws boxes whose `timestamp_sec` is within 1.5 s of `video.currentTime`. Clicking a detection row seeks the video. The OSD shows the recorded time and the normalized master time side by side.
9. **ReportsView** — PDF from the backend as a Blob (then hashed in-browser to show the self-seal); JSON and CSV built locally.
10. **UniversalScannerView** — combines everything: one drop runs hash + backend diagnose + in-browser Error Level Analysis (draw image → `canvas.toBlob(jpeg, 0.9)` → pixel difference ×10 → heatmap). Shows the YES/NO "has it changed?" verdict.

**Check after each view:** the page renders without red console errors, and the view works in demo mode.

### Step 7 — Production build and Docker
```bash
npm run build          # outputs frontend/dist (served by FastAPI or Nginx)
npm run preview        # serves dist on http://localhost:4173
docker build -t saboot-frontend .   # Node 22 build stage -> Nginx Alpine
```
**Why it works:** the multi-stage Dockerfile keeps Node out of the final image; Nginx serves static files with gzip, falls back to `index.html` for any path, and proxies `/api/` to the `forensic_backend` container named in the spec's `docker-compose.yml`.

---

## 5. Five-minute walkthrough script (for presenting)

1. **Dashboard** — point at the four accuracy tiles and the seven-stage pipeline.
2. **Device Adapters** — drop any `.mp4`; the hex dump shows `ftyp` and the Generic adapter is selected. Drop a file starting with "HIK" bytes and Hikvision is detected.
3. **Hash Integrity** — drop a file, click "Flip one bit", watch the SHA-256 change and the crimson TAMPER DETECTED banner appear. Click "Restore copy".
4. **Custody Ledger** — click "Verify chain" (green), then "Tamper block #2" (chain breaks at #2, all later blocks go red).
5. **Deleted Recovery** — drop a file that contains JPEGs (for example a `.zip` of photos or a raw dump); carved keyframes appear on the canvas with their byte offsets.
6. **Master Timeline** — toggle "Showing original OSD" vs "normalized" and show the dots lining up after the +330 s / −3600 s offsets.
7. **Video HUD** — drop a clip, play it, bounding boxes appear at 2 s, 2.5 s, 3 s …; click a detection to seek.
8. **Diagnostic Studio** — drop a photo; show the ELA heatmap and the YES/NO verdict.
9. **Reports** — export JSON and CSV; with the backend running, generate the PDF and show its self-seal hash.

---

## 6. Verification performed

| Check | Result |
| :--- | :--- |
| `npm install` (React 19.3.1, Vite 8.4.4, Lucide React 1.94.0 resolved from the `^` ranges) | 0 vulnerabilities |
| `npm run build` | 2252 modules, built in under 1 s, bundle 283 kB JS (88 kB gzip) + 8 kB CSS |
| `vite preview` served `dist/` | HTTP 200 |
| Every `lucide-react` icon name imported by the views | all resolve |

A browser click-through could not be run on this machine (no Chrome installed). Run `npm run dev` and follow Section 5 to confirm visually.

---

## 7. Complete source code

Every file below is copied verbatim from `frontend/` after the successful build.


### `frontend/package.json`

```json
{
  "name": "saboot-netra-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "lucide-react": "^1.44.0",
    "react": "^19.2.8",
    "react-dom": "^19.2.8"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^6.0.0",
    "vite": "^8.3.0"
  }
}
```

### `frontend/vite.config.js`

```javascript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite 8 config. The dev server proxies every request that starts with /api
// to the FastAPI backend (port 8000), so the browser never hits CORS issues.
// In production Nginx does the same job (see nginx.conf).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
```

### `frontend/index.html`

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="light" />
    <title>Saboot Netra — CCTV Forensic Workstation</title>
  </head>
  <body>
    <!-- React mounts the whole application inside this single div -->
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

### `frontend/.env.example`

```
# Base URL of the FastAPI backend as seen from the browser.
# Leave as /api to use the Vite dev proxy (development) or Nginx proxy (Docker).
VITE_API_BASE_URL=/api
```

### `frontend/.gitignore`

```
node_modules
dist
.env
```

### `frontend/Dockerfile`

```dockerfile
# ---------- Stage 1: build the React bundle with Node 22 ----------
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# ---------- Stage 2: serve the bundle with Nginx ----------
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### `frontend/nginx.conf`

```nginx
# Nginx config used inside the frontend Docker container.
# 1) Serves the static Vite bundle with gzip.
# 2) Falls back to index.html for any unknown path (SPA routing).
# 3) Forwards /api/ calls to the backend container.
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;

    gzip on;
    gzip_types text/plain text/css application/json application/javascript image/svg+xml;

    location /api/ {
        proxy_pass http://forensic_backend:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        client_max_body_size 4G;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

### `frontend/src/main.jsx`

```jsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

// Entry point: React 19's createRoot API mounts <App /> into #root (see index.html).
createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>
);
```

### `frontend/src/index.css`

```css
/* =====================================================================
   Saboot Netra — Simple Design System (Vanilla CSS Tokens)
   Flat, neutral light theme: one blue accent, three status colours.
   Every colour used by the app lives in :root so the theme is one file.
   ===================================================================== */
:root {
  --bg: #f4f5f7;
  --bg-elev: #ffffff;
  --glass: #ffffff;
  --glass-strong: #ffffff;
  --border: #e2e5ea;
  --border-strong: #c9cfd8;
  --text: #1f2430;
  --muted: #6b7280;

  /* One accent + status colours. The names are kept so components need no changes. */
  --cyan: #2563eb;      /* accent / Person */
  --amber: #d97706;     /* warning / Vehicle */
  --emerald: #16a34a;   /* success / Object */
  --purple: #475569;    /* neutral slate / Motion */
  --mint: #16a34a;      /* Face (same as success) */
  --crimson: #dc2626;   /* danger / tamper */

  --radius: 10px;
  --radius-sm: 6px;
  --sidebar-w: 230px;
  --header-h: 60px;
  --font: "Segoe UI", system-ui, -apple-system, sans-serif;
  --mono: "Cascadia Code", "Consolas", "SFMono-Regular", monospace;
}

* { box-sizing: border-box; }

html, body { margin: 0; height: 100%; }

body { font-family: var(--font); color: var(--text); background: var(--bg); }

button, input, select, textarea { font: inherit; color: inherit; }

a { color: var(--cyan); }

/* ---------- Application shell ---------- */
.app-shell { display: flex; min-height: 100vh; }

.sidebar {
  width: var(--sidebar-w);
  flex-shrink: 0;
  padding: 18px 14px;
  border-right: 1px solid var(--border);
  background: var(--bg-elev);
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.brand { display: flex; align-items: center; gap: 10px; padding: 4px 8px; }
.brand-mark {
  width: 36px; height: 36px; border-radius: 8px;
  display: grid; place-items: center;
  background: var(--cyan);
  color: #ffffff;
}
.brand-title { font-weight: 700; letter-spacing: 0.02em; }
.brand-sub { font-size: 11px; color: var(--muted); }

.nav { display: flex; flex-direction: column; gap: 4px; }
.nav-btn {
  display: flex; align-items: center; gap: 10px;
  width: 100%; padding: 10px 12px;
  border: 1px solid transparent; border-radius: var(--radius-sm);
  background: transparent; text-align: left; cursor: pointer;
  color: var(--muted); transition: all 0.15s ease;
}
.nav-btn:hover { color: var(--text); background: #f0f2f5; }
.nav-btn.active { color: var(--cyan); background: #e8effd; }
.nav-footer { margin-top: auto; font-size: 11px; color: var(--muted); line-height: 1.5; }

.app-main { flex: 1; min-width: 0; display: flex; flex-direction: column; }

.header {
  height: var(--header-h);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 24px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-elev);
  position: sticky; top: 0; z-index: 5;
}
.header h1 { font-size: 18px; margin: 0; font-weight: 600; }
.header-right { display: flex; align-items: center; gap: 14px; }

.app-content { padding: 24px; display: flex; flex-direction: column; gap: 20px; }

/* ---------- Generic building blocks ---------- */
.panel {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px;
}
.panel-head {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; margin-bottom: 14px;
}
.panel-title { display: flex; align-items: center; gap: 8px; font-weight: 600; }
.panel-title svg { color: var(--cyan); }

.grid { display: grid; gap: 16px; }
.grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.grid-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
@media (max-width: 1100px) { .grid-4 { grid-template-columns: repeat(2, 1fr); } .grid-3 { grid-template-columns: 1fr 1fr; } }
@media (max-width: 760px)  { .grid-2, .grid-3, .grid-4 { grid-template-columns: 1fr; } .sidebar { display: none; } }

.stat {
  padding: 16px; border-radius: var(--radius);
  background: var(--bg-elev); border: 1px solid var(--border);
}
.stat-label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; }
.stat-value { font-size: 28px; font-weight: 700; margin: 6px 0 2px; }
.stat-hint { font-size: 12px; color: var(--muted); }

.badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 3px 9px; border-radius: 999px; font-size: 12px; font-weight: 600;
  border: 1px solid currentColor; background: transparent;
}
.badge-cyan { color: var(--cyan); }
.badge-amber { color: var(--amber); }
.badge-emerald { color: var(--emerald); }
.badge-purple { color: var(--purple); }
.badge-mint { color: var(--mint); }
.badge-crimson { color: var(--crimson); }
.badge-muted { color: var(--muted); }

.btn {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 9px 14px; border-radius: var(--radius-sm); cursor: pointer;
  border: 1px solid var(--border-strong); background: var(--bg-elev);
  color: var(--text); transition: all 0.15s ease;
}
.btn:hover:not(:disabled) { background: #f0f2f5; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-primary { background: var(--cyan); border-color: var(--cyan); color: #ffffff; }
.btn-primary:hover:not(:disabled) { background: #1d4ed8; }
.btn-danger { background: var(--bg-elev); border-color: var(--crimson); color: var(--crimson); }
.btn-sm { padding: 6px 10px; font-size: 13px; }

.input {
  width: 100%; padding: 9px 12px; border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong); background: var(--bg-elev); color: var(--text);
}
.input:focus { outline: none; border-color: var(--cyan); }
label.field { display: flex; flex-direction: column; gap: 6px; font-size: 13px; color: var(--muted); }

.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th, .table td { padding: 9px 10px; text-align: left; border-bottom: 1px solid var(--border); }
.table th { color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; }
.table tr:hover td { background: #f7f8fa; }

.mono { font-family: var(--mono); font-size: 12px; word-break: break-all; }
.muted { color: var(--muted); }
.small { font-size: 12px; }
.row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.stack { display: flex; flex-direction: column; gap: 10px; }
.spacer { flex: 1; }

.alert {
  padding: 12px 14px; border-radius: var(--radius-sm); border: 1px solid;
  display: flex; gap: 10px; align-items: flex-start;
}
.alert-ok { border-color: var(--emerald); background: #f0fdf4; color: #166534; }
.alert-danger { border-color: var(--crimson); background: #fef2f2; color: #991b1b; }
.alert-info { border-color: var(--cyan); background: #eff6ff; color: #1e40af; }

/* ---------- Drop zone ---------- */
.dropzone {
  border: 1px dashed var(--border-strong); border-radius: var(--radius);
  padding: 28px; text-align: center; cursor: pointer; color: var(--muted);
  transition: all 0.15s ease; background: #fafbfc;
}
.dropzone:hover, .dropzone.over { border-color: var(--cyan); color: var(--text); background: #eff6ff; }
.dropzone input { display: none; }

/* ---------- Hash display ---------- */
.hash-box { padding: 10px 12px; border-radius: var(--radius-sm); background: #f7f8fa; border: 1px solid var(--border); }
.hash-box .hash-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 4px; }

/* ---------- Pipeline / steps ---------- */
.pipeline { display: flex; flex-direction: column; gap: 8px; }
.pipeline-step { display: flex; gap: 12px; align-items: center; padding: 10px 12px; border-radius: var(--radius-sm); background: #f7f8fa; border: 1px solid var(--border); }
.pipeline-num { width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; font-weight: 700; font-size: 12px; background: var(--cyan); color: #ffffff; }

/* ---------- Video player + canvas HUD ---------- */
.player-wrap { position: relative; width: 100%; background: #000; border-radius: var(--radius); overflow: hidden; border: 1px solid var(--border); }
.player-wrap video { width: 100%; display: block; }
.player-wrap canvas.hud { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
.osd {
  position: absolute; left: 12px; bottom: 12px; display: flex; gap: 12px;
  font-family: var(--mono); font-size: 12px; padding: 6px 10px; color: #ffffff;
  background: rgba(0,0,0,0.65); border-radius: 6px;
}
.osd .muted { color: #cbd5e1; }
.legend { display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; background: currentColor; vertical-align: middle; }

/* ---------- Timeline ---------- */
.track { position: relative; height: 54px; border-radius: var(--radius-sm); background: #f7f8fa; border: 1px solid var(--border); margin-bottom: 8px; }
.track-label { position: absolute; left: 10px; top: 6px; font-size: 11px; color: var(--muted); }
.track-event {
  position: absolute; top: 24px; transform: translateX(-50%);
  width: 14px; height: 14px; border-radius: 50%; cursor: pointer;
  border: 2px solid #ffffff; box-shadow: 0 0 0 1px currentColor;
}
.ruler { position: relative; height: 22px; font-size: 11px; color: var(--muted); }
.ruler span { position: absolute; transform: translateX(-50%); }

/* ---------- Ledger blocks ---------- */
.block-card { padding: 14px; border-radius: var(--radius); background: var(--bg-elev); border: 1px solid var(--border); position: relative; }
.block-card.broken { border-color: var(--crimson); background: #fef2f2; }
.block-card.ok { border-color: var(--emerald); }
.block-link { text-align: center; color: var(--muted); font-size: 18px; line-height: 1; }

/* ---------- Hex dump ---------- */
.hexdump { font-family: var(--mono); font-size: 12px; line-height: 1.6; white-space: pre; overflow-x: auto; padding: 12px; border-radius: var(--radius-sm); background: #f7f8fa; border: 1px solid var(--border); }
.hexdump .hit { color: var(--amber); font-weight: 700; }

.canvas-frame { width: 100%; background: #000; border-radius: var(--radius-sm); border: 1px solid var(--border); display: block; }

.verdict { font-size: 22px; font-weight: 800; letter-spacing: 0.04em; }
```

### `frontend/src/utils/crypto.js`

```javascript
/**
 * Client-side hashing with the native Web Crypto API (crypto.subtle).
 * No library needed: the browser ships SHA-256 in hardware-accelerated C++.
 * NOTE: Web Crypto does not implement MD5, so the MD5 half of the dual hash
 * is always produced by the FastAPI backend (hashlib).
 */

/** Turn an ArrayBuffer into a lowercase hex string ("ab12...") */
export function toHex(buffer) {
  return Array.from(new Uint8Array(buffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

/** SHA-256 of raw bytes (ArrayBuffer / Uint8Array) or a plain string. */
export async function sha256Hex(data) {
  const bytes = typeof data === "string" ? new TextEncoder().encode(data) : data;
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return toHex(digest);
}

/** SHA-256 of a File/Blob selected by the user. The whole file is read into memory. */
export async function sha256File(file) {
  const buffer = await file.arrayBuffer();
  return sha256Hex(buffer);
}
```

### `frontend/src/utils/custody.js`

```javascript
/**
 * Blockchain-style custody ledger maths, mirrored from backend/app/custody/ledger.py:
 *   CurrentHash = SHA256(PreviousHash + Timestamp + Actor + Action + Payload)
 * Running the same formula in the browser lets the UI independently re-verify
 * what the server claims, which is the whole point of a tamper-evident chain.
 */
import { sha256Hex } from "./crypto.js";

export const GENESIS_HASH = "0".repeat(64);

function blockInput(previousHash, block) {
  return `${previousHash}${block.timestamp}${block.actor_name}${block.action}${block.payload}`;
}

/** Build a sealed chain from plain events (used for demo/mock data). */
export async function sealChain(events) {
  const blocks = [];
  let previousHash = GENESIS_HASH;
  for (let i = 0; i < events.length; i++) {
    const block = { block_number: i, previous_hash: previousHash, ...events[i] };
    block.current_hash = await sha256Hex(blockInput(previousHash, block));
    blocks.push(block);
    previousHash = block.current_hash;
  }
  return blocks;
}

/**
 * Walk Genesis -> Tip and recompute every hash.
 * Returns { valid: true } or { valid: false, brokenIndex, reason }.
 */
export async function verifyChain(blocks) {
  let previousHash = GENESIS_HASH;
  for (const block of blocks) {
    if (block.previous_hash !== previousHash) {
      return { valid: false, brokenIndex: block.block_number, reason: "previous_hash does not match prior block" };
    }
    const recomputed = await sha256Hex(blockInput(previousHash, block));
    if (recomputed !== block.current_hash) {
      return { valid: false, brokenIndex: block.block_number, reason: "payload changed: recomputed hash differs" };
    }
    previousHash = block.current_hash;
  }
  return { valid: true };
}
```

### `frontend/src/utils/signatures.js`

```javascript
/**
 * Byte signatures used by the sector carver (backend/app/recovery/carver.py)
 * and the vendor adapters. Scanning them in the browser gives an instant
 * preview before the backend does the heavy, full-disk carve.
 */

export const STREAM_SIGNATURES = [
  { name: "H.264 SPS",       bytes: [0x00, 0x00, 0x00, 0x01, 0x67], kind: "video", color: "cyan" },
  { name: "H.264 PPS",       bytes: [0x00, 0x00, 0x00, 0x01, 0x68], kind: "video", color: "cyan" },
  { name: "H.264 IDR frame", bytes: [0x00, 0x00, 0x00, 0x01, 0x65], kind: "video", color: "cyan" },
  { name: "H.265 VPS",       bytes: [0x00, 0x00, 0x00, 0x01, 0x40], kind: "video", color: "purple" },
  { name: "Dahua DHAV",      bytes: [0x44, 0x48, 0x41, 0x56],       kind: "container", color: "amber" },
  { name: "MP4 ftyp atom",   bytes: [0x66, 0x74, 0x79, 0x70],       kind: "container", color: "amber" },
  { name: "JPEG SOI",        bytes: [0xff, 0xd8, 0xff],             kind: "image", color: "emerald" },
];

export const VENDOR_MAGIC = [
  { vendor: "Hikvision", filesystem: "HIK-FS", bytes: [0x48, 0x49, 0x4b] },                // "HIK"
  { vendor: "Dahua",     filesystem: "DHFS",   bytes: [0x44, 0x41, 0x48, 0x55, 0x41] },    // "DAHUA"
  { vendor: "Dahua",     filesystem: "DHFS",   bytes: [0x44, 0x48, 0x41, 0x56] },          // "DHAV"
  { vendor: "CP Plus",   filesystem: "CPFS",   bytes: [0x43, 0x50, 0x50, 0x4c, 0x55, 0x53] }, // "CPPLUS"
  { vendor: "Matrix",    filesystem: "SafeFS", bytes: [0x4d, 0x41, 0x54, 0x52, 0x49, 0x58] }, // "MATRIX"
  { vendor: "Generic ISO-BMFF", filesystem: "MP4/MOV", bytes: [0x66, 0x74, 0x79, 0x70] },  // "ftyp" (offset 4)
];

/** Does `bytes` occur at position `pos` inside `data`? */
function matchesAt(data, pos, bytes) {
  if (pos + bytes.length > data.length) return false;
  for (let i = 0; i < bytes.length; i++) if (data[pos + i] !== bytes[i]) return false;
  return true;
}

/**
 * Linear scan of a Uint8Array for all signatures.
 * Returns [{ offset, signature }] sorted by offset, capped at maxHits.
 */
export function scanBuffer(data, maxHits = 500) {
  const hits = [];
  for (let pos = 0; pos < data.length && hits.length < maxHits; pos++) {
    for (const sig of STREAM_SIGNATURES) {
      if (matchesAt(data, pos, sig.bytes)) {
        hits.push({ offset: pos, signature: sig });
        break;
      }
    }
  }
  return hits;
}

/** Look at the first bytes of a file and guess the DVR vendor. */
export function identifyVendor(headerBytes) {
  const limit = Math.min(headerBytes.length, 64);
  for (let pos = 0; pos < limit; pos++) {
    for (const magic of VENDOR_MAGIC) {
      if (matchesAt(headerBytes, pos, magic.bytes)) return { ...magic, offset: pos };
    }
  }
  return null;
}

/** Find the JPEG End-Of-Image marker (FF D9) after `start`. */
export function findJpegEnd(data, start, maxLen = 5 * 1024 * 1024) {
  const end = Math.min(data.length - 1, start + maxLen);
  for (let pos = start + 2; pos < end; pos++) {
    if (data[pos] === 0xff && data[pos + 1] === 0xd9) return pos + 2;
  }
  return -1;
}

/** Classic hex-dump text, marking byte ranges listed in `highlights` ([start,end) pairs). */
export function hexDump(bytes, bytesPerRow = 16) {
  const lines = [];
  for (let row = 0; row < bytes.length; row += bytesPerRow) {
    const slice = Array.from(bytes.slice(row, row + bytesPerRow));
    const hex = slice.map((b) => b.toString(16).padStart(2, "0")).join(" ");
    const ascii = slice.map((b) => (b >= 32 && b < 127 ? String.fromCharCode(b) : ".")).join("");
    lines.push(`${row.toString(16).padStart(8, "0")}  ${hex.padEnd(bytesPerRow * 3 - 1)}  ${ascii}`);
  }
  return lines.join("\n");
}
```

### `frontend/src/utils/format.js`

```javascript
/** Small formatting helpers shared by the views. */

export function formatBytes(n) {
  if (n == null) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  let v = n;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

/** Seconds -> "mm:ss.s" for video positions */
export function formatClock(seconds) {
  if (!Number.isFinite(seconds)) return "00:00.0";
  const m = Math.floor(seconds / 60);
  const s = (seconds % 60).toFixed(1).padStart(4, "0");
  return `${String(m).padStart(2, "0")}:${s}`;
}

/** ISO string -> "2026-09-14 10:32:05" (local time) */
export function formatDateTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

/** Normalized Time = Original Time + offset (seconds) — never mutates the original. */
export function addSeconds(iso, seconds) {
  return new Date(new Date(iso).getTime() + seconds * 1000).toISOString();
}

export function formatOffset(seconds) {
  const sign = seconds >= 0 ? "+" : "−";
  const abs = Math.abs(seconds);
  const h = Math.floor(abs / 3600), m = Math.floor((abs % 3600) / 60), s = abs % 60;
  const parts = [];
  if (h) parts.push(`${h}h`);
  if (m) parts.push(`${m}m`);
  parts.push(`${s}s`);
  return sign + parts.join(" ");
}

/** Trigger a browser download of any Blob (used for JSON/CSV/PDF/carved exports). */
export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
```

### `frontend/src/services/mockData.js`

```javascript
/**
 * Demo data used whenever the FastAPI backend is unreachable.
 * Shapes mirror the SQLAlchemy models in TECHNICAL_DOCUMENTATION.md §6
 * (cases, devices, cameras, evidence, chain_of_custody, detections, recovery_records).
 */

export const mockMetrics = {
  recoveryRate: 94.8,
  timestampPrecision: 0.25,
  cvPrecision: 92.4,
  cvRecall: 89.6,
  f1: 91.0,
  hashMatch: 100.0,
};

export const mockCases = [
  { case_id: 1, name: "Warehouse Burglary — Sector 12", case_number: "FIR/2026/0412", investigator_name: "Insp. R. Verma", organization: "State FSL Bhopal", priority: "HIGH", status: "ACTIVE", created_at: "2026-09-14T09:12:00Z" },
  { case_id: 2, name: "Hit-and-Run — NH-46 Toll", case_number: "FIR/2026/0587", investigator_name: "SI A. Khan", organization: "Cyber Cell Indore", priority: "MEDIUM", status: "ACTIVE", created_at: "2026-09-20T15:40:00Z" },
  { case_id: 3, name: "ATM Vandalism — Civil Lines", case_number: "FIR/2026/0331", investigator_name: "Insp. P. Nair", organization: "State FSL Bhopal", priority: "LOW", status: "CLOSED", created_at: "2026-08-02T11:05:00Z" },
];

export const mockDevices = [
  { device_id: 1, case_id: 1, vendor: "Hikvision", model_name: "DS-7216HQHI", firmware_version: "V4.30.085", channels_count: 16, filesystem: "HIK-FS" },
  { device_id: 2, case_id: 1, vendor: "Dahua", model_name: "XVR5108HS", firmware_version: "V4.001", channels_count: 8, filesystem: "DHFS 4.0" },
];

export const mockCameras = [
  { camera_id: 1, device_id: 1, channel_number: 1, name: "CAM-01 Loading Bay", clock_offset_seconds: 0, resolution: "1920x1080", fps: 25 },
  { camera_id: 2, device_id: 1, channel_number: 2, name: "CAM-02 Gate East", clock_offset_seconds: 330, resolution: "1920x1080", fps: 25 },
  { camera_id: 3, device_id: 2, channel_number: 1, name: "CAM-03 Street View", clock_offset_seconds: -3600, resolution: "1280x720", fps: 15 },
  { camera_id: 4, device_id: 2, channel_number: 4, name: "CAM-04 Office Corridor", clock_offset_seconds: 45, resolution: "1280x720", fps: 15 },
];

export const mockEvidence = [
  { evidence_id: 1, case_id: 1, camera_id: 1, filename: "ch01_20260913_2230.dav", evidence_type: "video", size_bytes: 734003200, hash_sha256: "3f8e2a7c9d1b4e6f8a0c2d4e6f8a1b3c5d7e9f0a1b2c3d4e5f6a7b8c9d0e1f2a", hash_md5: "9e107d9d372bb6826bd81d3542a419d6", is_read_only: true, ingested_at: "2026-09-14T09:30:11Z", forensic_copy_path: "storage/evidence/forensic_copies/1/ch01_20260913_2230.dav" },
  { evidence_id: 2, case_id: 1, camera_id: 2, filename: "ch02_20260913_2230.mp4", evidence_type: "video", size_bytes: 512345678, hash_sha256: "a1c3e5f7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a3", hash_md5: "d41d8cd98f00b204e9800998ecf8427e", is_read_only: true, ingested_at: "2026-09-14T09:41:02Z", forensic_copy_path: "storage/evidence/forensic_copies/1/ch02_20260913_2230.mp4" },
  { evidence_id: 3, case_id: 1, camera_id: 3, filename: "dvr_disk_image.img", evidence_type: "disk_image", size_bytes: 2147483648, hash_sha256: "0c2e4a6c8e0a2c4e6a8c0e2a4c6e8a0c2e4a6c8e0a2c4e6a8c0e2a4c6e8a0c2e", hash_md5: "c4ca4238a0b923820dcc509a6f75849b", is_read_only: true, ingested_at: "2026-09-14T10:05:47Z", forensic_copy_path: "storage/evidence/forensic_copies/1/dvr_disk_image.img" },
];

/** Original OSD timestamps burnt into each camera stream (never altered). */
export const mockTimelineEvents = [
  { event_id: 1, camera_id: 1, label: "Vehicle enters loading bay", original_timestamp: "2026-09-13T22:31:10Z", type: "Vehicle" },
  { event_id: 2, camera_id: 2, label: "Person climbs gate", original_timestamp: "2026-09-13T22:27:05Z", type: "Person" },
  { event_id: 3, camera_id: 3, label: "Same vehicle on street", original_timestamp: "2026-09-13T23:29:40Z", type: "Vehicle" },
  { event_id: 4, camera_id: 4, label: "Motion in corridor", original_timestamp: "2026-09-13T22:35:12Z", type: "Motion" },
  { event_id: 5, camera_id: 1, label: "Person carries box", original_timestamp: "2026-09-13T22:38:51Z", type: "Person" },
  { event_id: 6, camera_id: 3, label: "Vehicle leaves", original_timestamp: "2026-09-13T23:42:03Z", type: "Vehicle" },
];

/** AI detections. bbox values are normalized 0..1 so they fit any video size. */
export const mockDetections = [
  { detection_id: 1, evidence_id: 1, label: "Person", confidence: 0.93, bbox_x: 0.12, bbox_y: 0.35, bbox_w: 0.10, bbox_h: 0.40, timestamp_sec: 2.0 },
  { detection_id: 2, evidence_id: 1, label: "Vehicle", confidence: 0.88, bbox_x: 0.55, bbox_y: 0.45, bbox_w: 0.30, bbox_h: 0.30, timestamp_sec: 2.5 },
  { detection_id: 3, evidence_id: 1, label: "Face", confidence: 0.81, bbox_x: 0.15, bbox_y: 0.36, bbox_w: 0.04, bbox_h: 0.06, timestamp_sec: 3.0 },
  { detection_id: 4, evidence_id: 1, label: "Motion", confidence: 0.76, bbox_x: 0.40, bbox_y: 0.20, bbox_w: 0.25, bbox_h: 0.25, timestamp_sec: 6.0 },
  { detection_id: 5, evidence_id: 1, label: "Object", confidence: 0.72, bbox_x: 0.70, bbox_y: 0.70, bbox_w: 0.12, bbox_h: 0.15, timestamp_sec: 9.0 },
  { detection_id: 6, evidence_id: 1, label: "Person", confidence: 0.90, bbox_x: 0.60, bbox_y: 0.30, bbox_w: 0.10, bbox_h: 0.42, timestamp_sec: 12.0 },
];

export const mockRecoveryFragments = [
  { record_id: 1, cluster_offset: 0x0001b420, hex_signature: "00 00 00 01 67", codec: "H.264 SPS", estimated_duration_sec: 14.2, confidence: 0.92, recovery_status: "Recovered" },
  { record_id: 2, cluster_offset: 0x0004c800, hex_signature: "00 00 00 01 65", codec: "H.264 IDR", estimated_duration_sec: 8.7, confidence: 0.81, recovery_status: "Partially Recoverable" },
  { record_id: 3, cluster_offset: 0x0012f000, hex_signature: "44 48 41 56", codec: "DHAV", estimated_duration_sec: 21.5, confidence: 0.95, recovery_status: "Recovered" },
  { record_id: 4, cluster_offset: 0x003a1c00, hex_signature: "ff d8 ff e0", codec: "JPEG snapshot", estimated_duration_sec: 0, confidence: 0.99, recovery_status: "Recovered" },
  { record_id: 5, cluster_offset: 0x00a0e200, hex_signature: "00 00 00 01 40", codec: "H.265 VPS", estimated_duration_sec: 3.1, confidence: 0.41, recovery_status: "Corrupted Block" },
];

/** Plain custody events; LedgerView seals them into a hash chain with utils/custody.js */
export const mockLedgerEvents = [
  { timestamp: "2026-09-14T09:12:00Z", actor_name: "SYSTEM", action: "CASE_CREATED", payload: "FIR/2026/0412" },
  { timestamp: "2026-09-14T09:30:11Z", actor_name: "Insp. R. Verma", action: "EVIDENCE_INGESTED", payload: "ch01_20260913_2230.dav sha256=3f8e2a7c…" },
  { timestamp: "2026-09-14T09:30:12Z", actor_name: "SYSTEM", action: "HASH_BASELINE", payload: "SHA-256 + MD5 sealed" },
  { timestamp: "2026-09-14T10:22:40Z", actor_name: "Insp. R. Verma", action: "CLOCK_OFFSET_SET", payload: "camera=2 offset=+330s" },
  { timestamp: "2026-09-14T11:05:03Z", actor_name: "Analyst S. Rao", action: "VIDEO_CARVED", payload: "5 fragments from dvr_disk_image.img" },
  { timestamp: "2026-09-14T12:48:19Z", actor_name: "Insp. R. Verma", action: "REPORT_EXPORTED", payload: "Section 65B PDF" },
];

export const mockAdapters = [
  { id: "hikvision", vendor: "Hikvision", filesystem: "HIK-FS", magic: "48 49 4B (\"HIK\")", details: "2 MB allocation units, .dav headers, embedded OSD metadata", codecs: "H.264 / H.265" },
  { id: "dahua", vendor: "Dahua", filesystem: "DHFS 4.0", magic: "44 41 48 55 41 (\"DAHUA\") · 44 48 41 56 (\"DHAV\")", details: "Circular ring-buffer, interleaved audio, DHAV packets", codecs: "H.264 / H.265" },
  { id: "cpplus", vendor: "CP Plus", filesystem: "CPFS", magic: "43 50 50 4C 55 53 (\"CPPLUS\")", details: "Orange-series PTS timecodes, FAT32 hybrid layout", codecs: "H.264" },
  { id: "matrix", vendor: "Matrix SATATYA", filesystem: "SafeFS", magic: "4D 41 54 52 49 58 (\"MATRIX\")", details: "Enterprise partition tables, multi-channel streams", codecs: "H.264 / MJPEG" },
  { id: "generic", vendor: "Generic", filesystem: "ISO-BMFF / AVI / MKV", magic: "66 74 79 70 (\"ftyp\") @ offset 4", details: "Universal fallback container parser", codecs: "H.264 / H.265 / MJPEG" },
];

/** Universal Diagnostic Studio fallback result, shaped like POST /forensic/universal-diagnose */
export function mockDiagnosis(file) {
  const isImage = file.type.startsWith("image/");
  const looksEdited = /edit|photoshop|export|copy/i.test(file.name);
  return {
    filename: file.name,
    size_bytes: file.size,
    media_kind: isImage ? "image" : file.type.startsWith("video/") ? "video" : "raw",
    recovery: {
      health: "HEALTHY",
      fragments_found: isImage ? 1 : 5,
      playable_units: isImage ? 1 : 4,
      notes: "Container headers intact; no unallocated carving required.",
    },
    detections: isImage
      ? [{ label: "Person", confidence: 0.91 }, { label: "Object", confidence: 0.77 }]
      : [{ label: "Person", confidence: 0.93 }, { label: "Vehicle", confidence: 0.88 }, { label: "Motion", confidence: 0.76 }],
    timeline: {
      fps: isImage ? null : 25,
      duration_sec: isImage ? 0 : 14.2,
      keyframe_interval: isImage ? null : 25,
      cadence_breaks: looksEdited ? ["T: 00:04.2s – 00:06.5s"] : [],
    },
    tamper: {
      verdict: looksEdited ? "MODIFICATION_DETECTED" : "AUTHENTIC_ORIGINAL",
      changes: looksEdited
        ? ["Adobe Photoshop metadata tag present", isImage ? "ELA shows discontinuous compression near the right edge" : "FFmpeg 'Lavf' transcoder marker in container"]
        : [],
      software_tags: looksEdited ? ["Adobe Photoshop"] : [],
    },
  };
}
```

### `frontend/src/services/api.js`

```javascript
/**
 * Single place that talks to the FastAPI backend with the native fetch API.
 * Every call is wrapped in withFallback() so the UI still works (with demo
 * data) when the backend is down — perfect for presentations.
 *
 * Endpoint names follow the modules in TECHNOLOGY_STACK.md. Adjust the paths
 * here if your backend routes differ; the views never build URLs themselves.
 */
import * as mock from "./mockData.js";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

async function request(path, { method = "GET", body, headers = {}, timeoutMs = 20000, raw = false } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const isJson = body && !(body instanceof FormData);
    const res = await fetch(`${API_BASE}${path}`, {
      method,
      body: isJson ? JSON.stringify(body) : body,
      headers: isJson ? { "Content-Type": "application/json", ...headers } : headers,
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status} on ${path}`);
    return raw ? res : await res.json();
  } finally {
    clearTimeout(timer);
  }
}

async function withFallback(call, fallback) {
  try {
    return await call();
  } catch (err) {
    console.warn("[api] backend unavailable, using demo data:", err.message);
    return typeof fallback === "function" ? fallback() : fallback;
  }
}

function formData(file, extra = {}) {
  const fd = new FormData();
  fd.append("file", file, file.name);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, String(v)));
  return fd;
}

export const api = {
  /** true when FastAPI answers /health, false otherwise */
  async health() {
    try { await request("/health", { timeoutMs: 4000 }); return true; } catch { return false; }
  },

  getMetrics: () => withFallback(() => request("/metrics"), mock.mockMetrics),
  getCases: () => withFallback(() => request("/cases"), mock.mockCases),
  getAdapters: () => withFallback(() => request("/adapters"), mock.mockAdapters),

  getEvidence: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/evidence`), () => mock.mockEvidence.filter((e) => e.case_id === caseId)),

  uploadEvidence: (caseId, file, meta) =>
    withFallback(
      () => request(`/cases/${caseId}/evidence`, { method: "POST", body: formData(file, meta) }),
      () => ({ evidence_id: Date.now(), case_id: caseId, filename: file.name, evidence_type: meta.evidence_type, size_bytes: file.size, hash_sha256: meta.client_sha256, hash_md5: "(computed by backend)", is_read_only: true, ingested_at: new Date().toISOString() })
    ),

  ingestRtsp: (caseId, url) =>
    withFallback(() => request(`/cases/${caseId}/rtsp`, { method: "POST", body: { url } }), { status: "queued", url }),

  verifyIntegrity: (evidenceId) =>
    withFallback(() => request(`/evidence/${evidenceId}/verify`, { method: "POST" }), {
      is_valid: true, tamper_detected: false, checked_at: new Date().toISOString(),
    }),

  simulateTamper: (evidenceId) =>
    withFallback(() => request(`/evidence/${evidenceId}/simulate-tamper`, { method: "POST" }), {
      is_valid: false, tamper_detected: true, first_mutated_offset: "0x0001B420", checked_at: new Date().toISOString(),
    }),

  getTimeline: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/timeline`), { cameras: mock.mockCameras, events: mock.mockTimelineEvents }),

  updateCameraOffset: (cameraId, offsetSeconds) =>
    withFallback(
      () => request(`/cameras/${cameraId}/offset`, { method: "PATCH", body: { clock_offset_seconds: offsetSeconds } }),
      { camera_id: cameraId, clock_offset_seconds: offsetSeconds }
    ),

  getDetections: (evidenceId) =>
    withFallback(() => request(`/evidence/${evidenceId}/detections`), mock.mockDetections),

  carve: (file) =>
    withFallback(() => request("/recovery/carve", { method: "POST", body: formData(file), timeoutMs: 120000 }), { fragments: mock.mockRecoveryFragments }),

  getLedger: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/ledger`), null), // null => LedgerView seals mock events itself

  verifyLedger: (caseId) =>
    withFallback(() => request(`/cases/${caseId}/ledger/verify`, { method: "POST" }), null),

  /** Returns a PDF Blob, or null when the backend is unavailable (PDFs need ReportLab). */
  async generateReport(caseId) {
    try {
      const res = await request(`/cases/${caseId}/report`, { method: "POST", raw: true, timeoutMs: 60000 });
      return await res.blob();
    } catch (err) {
      console.warn("[api] report generation needs the backend:", err.message);
      return null;
    }
  },

  universalDiagnose: (file) =>
    withFallback(() => request("/forensic/universal-diagnose", { method: "POST", body: formData(file), timeoutMs: 180000 }), () => mock.mockDiagnosis(file)),
};
```

### `frontend/src/components/Panel.jsx`

```jsx
/** Card with an optional icon title and right-side actions. */
export default function Panel({ title, icon: Icon, actions, children, className = "" }) {
  return (
    <section className={`panel ${className}`}>
      {(title || actions) && (
        <div className="panel-head">
          <div className="panel-title">
            {Icon && <Icon size={18} />}
            <span>{title}</span>
          </div>
          {actions && <div className="row">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}
```

### `frontend/src/components/StatCard.jsx`

```jsx
/** Big-number tile for the dashboard accuracy HUD. */
export default function StatCard({ label, value, hint, color = "cyan" }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value" style={{ color: `var(--${color})` }}>{value}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  );
}
```

### `frontend/src/components/Badge.jsx`

```jsx
/** Small pill. tone = cyan | amber | emerald | purple | mint | crimson | muted */
export default function Badge({ tone = "muted", children }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

/** Maps AI labels and statuses to the HUD colour legend used across the app. */
export function toneFor(label) {
  switch ((label || "").toLowerCase()) {
    case "person": return "cyan";
    case "vehicle": return "amber";
    case "object": case "weapon": case "recovered": case "active": case "high": return "emerald";
    case "motion": case "medium": return "purple";
    case "face": return "mint";
    case "corrupted block": case "closed": case "tampered": return "crimson";
    case "partially recoverable": return "amber";
    default: return "muted";
  }
}
```

### `frontend/src/components/FileDropZone.jsx`

```jsx
import { useRef, useState } from "react";
import { Upload } from "lucide-react";

/**
 * Drag-and-drop + click-to-browse file picker built on the HTML5 File API.
 * Calls onFile(File) exactly once per selection.
 */
export default function FileDropZone({ onFile, accept, label = "Drop evidence file here or click to browse", hint }) {
  const inputRef = useRef(null);
  const [over, setOver] = useState(false);

  function handleFiles(files) {
    if (files && files[0]) onFile(files[0]);
  }

  return (
    <div
      className={`dropzone ${over ? "over" : ""}`}
      onClick={() => inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); handleFiles(e.dataTransfer.files); }}
    >
      <Upload size={26} />
      <div style={{ marginTop: 8 }}>{label}</div>
      {hint && <div className="small muted" style={{ marginTop: 4 }}>{hint}</div>}
      <input ref={inputRef} type="file" accept={accept} onChange={(e) => { handleFiles(e.target.files); e.target.value = ""; }} />
    </div>
  );
}
```

### `frontend/src/components/HashDisplay.jsx`

```jsx
/** Shows a labelled hash in monospace; highlights mismatch when `compare` differs. */
export default function HashDisplay({ label, value, compare }) {
  const mismatch = compare !== undefined && value && compare && value !== compare;
  return (
    <div className="hash-box" style={mismatch ? { borderColor: "var(--crimson)" } : undefined}>
      <div className="hash-label">{label}</div>
      <div className="mono" style={{ color: mismatch ? "var(--crimson)" : "inherit" }}>{value || "—"}</div>
    </div>
  );
}
```

### `frontend/src/components/Header.jsx`

```jsx
import { Wifi, WifiOff, Briefcase } from "lucide-react";
import Badge from "./Badge.jsx";

/** Top bar: current view title, active case selector and backend status pill. */
export default function Header({ title, cases, activeCaseId, onCaseChange, backendOnline }) {
  return (
    <header className="header">
      <h1>{title}</h1>
      <div className="header-right">
        <div className="row">
          <Briefcase size={16} className="muted" />
          <select className="input" style={{ width: 280 }} value={activeCaseId ?? ""} onChange={(e) => onCaseChange(Number(e.target.value))}>
            {cases.map((c) => (
              <option key={c.case_id} value={c.case_id}>{c.case_number} — {c.name}</option>
            ))}
          </select>
        </div>
        {backendOnline === null ? (
          <Badge tone="muted">Checking backend…</Badge>
        ) : backendOnline ? (
          <Badge tone="emerald"><Wifi size={12} /> FastAPI online</Badge>
        ) : (
          <Badge tone="amber"><WifiOff size={12} /> Demo mode (mock data)</Badge>
        )}
      </div>
    </header>
  );
}
```

### `frontend/src/components/Sidebar.jsx`

```jsx
import { Eye } from "lucide-react";

/** Left navigation. Receives the NAV_ITEMS list from App.jsx. */
export default function Sidebar({ items, activeId, onSelect }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark"><Eye size={20} /></div>
        <div>
          <div className="brand-title">Saboot Netra</div>
          <div className="brand-sub">सबूत नेत्र · Evidence Eye</div>
        </div>
      </div>

      <nav className="nav">
        {items.map(({ id, label, icon: Icon }) => (
          <button key={id} className={`nav-btn ${id === activeId ? "active" : ""}`} onClick={() => onSelect(id)}>
            <Icon size={18} />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="nav-footer">
        ISO/IEC 27037 · Section 65B IEA<br />
        Dual SHA-256 + MD5 · Chained custody
      </div>
    </aside>
  );
}
```

### `frontend/src/App.jsx`

```jsx
import { useEffect, useState } from "react";
import {
  LayoutDashboard, ScanSearch, HardDrive, FolderLock, Recycle,
  ShieldCheck, Clock, Video, Blocks, FileText,
} from "lucide-react";
import Sidebar from "./components/Sidebar.jsx";
import Header from "./components/Header.jsx";
import { api } from "./services/api.js";

import DashboardView from "./views/DashboardView.jsx";
import UniversalScannerView from "./views/UniversalScannerView.jsx";
import AdaptersView from "./views/AdaptersView.jsx";
import EvidenceView from "./views/EvidenceView.jsx";
import RecoveryView from "./views/RecoveryView.jsx";
import IntegrityView from "./views/IntegrityView.jsx";
import TimelineView from "./views/TimelineView.jsx";
import VideoPlayerView from "./views/VideoPlayerView.jsx";
import LedgerView from "./views/LedgerView.jsx";
import ReportsView from "./views/ReportsView.jsx";

/**
 * Navigation is plain React state (no router library is listed in the stack).
 * Each entry pairs an id, a label, a Lucide icon and the view component.
 */
export const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, view: DashboardView },
  { id: "studio", label: "Diagnostic Studio", icon: ScanSearch, view: UniversalScannerView },
  { id: "adapters", label: "Device Adapters", icon: HardDrive, view: AdaptersView },
  { id: "evidence", label: "Evidence Ingestion", icon: FolderLock, view: EvidenceView },
  { id: "recovery", label: "Deleted Recovery", icon: Recycle, view: RecoveryView },
  { id: "integrity", label: "Hash Integrity", icon: ShieldCheck, view: IntegrityView },
  { id: "timeline", label: "Master Timeline", icon: Clock, view: TimelineView },
  { id: "player", label: "Video HUD", icon: Video, view: VideoPlayerView },
  { id: "ledger", label: "Custody Ledger", icon: Blocks, view: LedgerView },
  { id: "reports", label: "Section 65B Reports", icon: FileText, view: ReportsView },
];

export default function App() {
  const [activeView, setActiveView] = useState("dashboard");
  const [backendOnline, setBackendOnline] = useState(null);
  const [cases, setCases] = useState([]);
  const [activeCaseId, setActiveCaseId] = useState(null);

  // Runs once on mount: check backend health and load the case list.
  useEffect(() => {
    api.health().then(setBackendOnline);
    api.getCases().then((list) => {
      setCases(list);
      if (list.length) setActiveCaseId(list[0].case_id);
    });
  }, []);

  const current = NAV_ITEMS.find((n) => n.id === activeView) ?? NAV_ITEMS[0];
  const View = current.view;
  const activeCase = cases.find((c) => c.case_id === activeCaseId) ?? null;

  return (
    <div className="app-shell">
      <Sidebar items={NAV_ITEMS} activeId={activeView} onSelect={setActiveView} />
      <div className="app-main">
        <Header
          title={current.label}
          cases={cases}
          activeCaseId={activeCaseId}
          onCaseChange={setActiveCaseId}
          backendOnline={backendOnline}
        />
        <main className="app-content">
          {activeCaseId == null ? (
            <div className="muted">Loading case list…</div>
          ) : (
            <View key={`${activeView}-${activeCaseId}`} caseId={activeCaseId} activeCase={activeCase} backendOnline={backendOnline} onNavigate={setActiveView} />
          )}
        </main>
      </div>
    </div>
  );
}
```

### `frontend/src/views/DashboardView.jsx`

```jsx
import { useEffect, useState } from "react";
import { Activity, Briefcase, GitBranch } from "lucide-react";
import Panel from "../components/Panel.jsx";
import StatCard from "../components/StatCard.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { formatDateTime } from "../utils/format.js";

const PIPELINE = [
  "Hardware & filesystem identification (HIK-FS, DHFS, CPFS, SafeFS)",
  "Write-blocked ingestion & dual hashes (SHA-256 + MD5 baseline)",
  "Deleted video recovery & raw sector carving (NALU 00 00 00 01)",
  "Multi-camera clock normalization & unified incident timeline",
  "AI spatial correlation & optical feature detection",
  "Immutable blockchain custody ledger & audit trail",
  "Section 65B judicial PDF certification",
];

/** Investigation command dashboard: accuracy HUD, pipeline and case list. */
export default function DashboardView({ onNavigate }) {
  const [metrics, setMetrics] = useState(null);
  const [cases, setCases] = useState([]);

  useEffect(() => {
    api.getMetrics().then(setMetrics);
    api.getCases().then(setCases);
  }, []);

  return (
    <>
      <div className="grid grid-4">
        <StatCard label="Sector recovery rate" value={metrics ? `${metrics.recoveryRate}%` : "…"} hint="NIST CFReDS vectors" color="emerald" />
        <StatCard label="Timestamp precision" value={metrics ? `±${metrics.timestampPrecision}s` : "…"} hint="vs. master NTP anchor" color="cyan" />
        <StatCard label="CV precision (mAP@50)" value={metrics ? `${metrics.cvPrecision}%` : "…"} hint={metrics ? `Recall ${metrics.cvRecall}% · F1 ${metrics.f1}%` : ""} color="purple" />
        <StatCard label="Hash baseline match" value={metrics ? `${metrics.hashMatch}%` : "…"} hint="ISO/IEC 27037" color="amber" />
      </div>

      <div className="grid grid-2">
        <Panel title="Forensic pipeline" icon={GitBranch}>
          <div className="pipeline">
            {PIPELINE.map((step, i) => (
              <div className="pipeline-step" key={step}>
                <div className="pipeline-num">{i + 1}</div>
                <div>{step}</div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Quick actions" icon={Activity}>
          <div className="stack">
            <button className="btn btn-primary" onClick={() => onNavigate("studio")}>Open Universal Diagnostic Studio</button>
            <button className="btn" onClick={() => onNavigate("evidence")}>Ingest new evidence (write-blocked)</button>
            <button className="btn" onClick={() => onNavigate("recovery")}>Carve deleted footage from a disk dump</button>
            <button className="btn" onClick={() => onNavigate("ledger")}>Verify chain-of-custody ledger</button>
            <button className="btn" onClick={() => onNavigate("reports")}>Generate Section 65B certificate</button>
          </div>
        </Panel>
      </div>

      <Panel title="Active investigations" icon={Briefcase}>
        <table className="table">
          <thead>
            <tr><th>Case #</th><th>Name</th><th>Investigator</th><th>Organization</th><th>Priority</th><th>Status</th><th>Opened</th></tr>
          </thead>
          <tbody>
            {cases.map((c) => (
              <tr key={c.case_id}>
                <td className="mono">{c.case_number}</td>
                <td>{c.name}</td>
                <td>{c.investigator_name}</td>
                <td>{c.organization}</td>
                <td><Badge tone={toneFor(c.priority)}>{c.priority}</Badge></td>
                <td><Badge tone={toneFor(c.status)}>{c.status}</Badge></td>
                <td className="muted">{formatDateTime(c.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
    </>
  );
}
```

### `frontend/src/views/AdaptersView.jsx`

```jsx
import { useEffect, useState } from "react";
import { HardDrive, Fingerprint } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import Badge from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { hexDump, identifyVendor } from "../utils/signatures.js";

/**
 * Hardware & proprietary filesystem inspector.
 * Reads only the first 256 bytes of a chosen file (File.slice) and matches
 * magic bytes locally, exactly like backend/app/parsers/device_identifier.py.
 */
export default function AdaptersView() {
  const [adapters, setAdapters] = useState([]);
  const [header, setHeader] = useState(null);
  const [result, setResult] = useState(null);
  const [fileName, setFileName] = useState("");

  useEffect(() => { api.getAdapters().then(setAdapters); }, []);

  async function inspect(file) {
    const bytes = new Uint8Array(await file.slice(0, 256).arrayBuffer());
    setFileName(file.name);
    setHeader(bytes);
    setResult(identifyVendor(bytes));
  }

  return (
    <>
      <Panel title="Registered vendor adapters" icon={HardDrive}>
        <table className="table">
          <thead><tr><th>Vendor</th><th>Filesystem</th><th>Magic bytes</th><th>Codecs</th><th>Notes</th></tr></thead>
          <tbody>
            {adapters.map((a) => (
              <tr key={a.id}>
                <td><strong>{a.vendor}</strong></td>
                <td><Badge tone="cyan">{a.filesystem}</Badge></td>
                <td className="mono">{a.magic}</td>
                <td>{a.codecs}</td>
                <td className="muted">{a.details}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <div className="grid grid-2">
        <Panel title="Identify a disk dump / clip" icon={Fingerprint}>
          <FileDropZone onFile={inspect} label="Drop .img / .raw / .bin / .dav / .mp4 to inspect its header" hint="Only the first 256 bytes are read — the original file is never modified." />
          {header && (
            <div className="stack" style={{ marginTop: 14 }}>
              <div className="row">
                <span className="muted">File:</span> <span className="mono">{fileName}</span>
              </div>
              {result ? (
                <div className="alert alert-ok">
                  <span>
                    <strong>{result.vendor}</strong> detected · filesystem <strong>{result.filesystem}</strong> · magic at offset 0x{result.offset.toString(16).padStart(4, "0")}
                  </span>
                </div>
              ) : (
                <div className="alert alert-info"><span>No proprietary magic bytes found in the header — routed to the Generic ISO-BMFF / AVI / MKV fallback parser.</span></div>
              )}
            </div>
          )}
        </Panel>

        <Panel title="Header hex dump">
          {header ? <pre className="hexdump">{hexDump(header)}</pre> : <div className="muted small">Select a file to view its raw header bytes.</div>}
        </Panel>
      </div>
    </>
  );
}
```

### `frontend/src/views/EvidenceView.jsx`

```jsx
import { useEffect, useState } from "react";
import { FolderLock, Lock, Upload, Radio } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { sha256File } from "../utils/crypto.js";
import { formatBytes, formatDateTime } from "../utils/format.js";

/**
 * Write-blocked evidence ingestion.
 * Flow: pick file -> SHA-256 computed in-browser (Web Crypto) -> upload to
 * backend, which locks the original (chmod 0o444), makes a forensic copy and
 * records the dual hash baseline (SHA-256 + MD5).
 */
export default function EvidenceView({ caseId }) {
  const [evidence, setEvidence] = useState([]);
  const [pending, setPending] = useState(null);     // { file, sha256 }
  const [evidenceType, setEvidenceType] = useState("video");
  const [busy, setBusy] = useState(false);
  const [rtspUrl, setRtspUrl] = useState("rtsp://192.168.1.64:554/Streaming/Channels/101");
  const [rtspStatus, setRtspStatus] = useState(null);

  useEffect(() => { api.getEvidence(caseId).then(setEvidence); }, [caseId]);

  async function choose(file) {
    setBusy(true);
    const sha256 = await sha256File(file);
    setPending({ file, sha256 });
    setBusy(false);
  }

  async function ingest() {
    if (!pending) return;
    setBusy(true);
    const record = await api.uploadEvidence(caseId, pending.file, { evidence_type: evidenceType, client_sha256: pending.sha256 });
    setEvidence((list) => [record, ...list]);
    setPending(null);
    setBusy(false);
  }

  async function startRtsp() {
    setRtspStatus(await api.ingestRtsp(caseId, rtspUrl));
  }

  return (
    <>
      <div className="grid grid-2">
        <Panel title="Ingest evidence file" icon={Upload}>
          <FileDropZone onFile={choose} label="Drop video, image or disk dump" hint="SHA-256 is computed locally before upload so you can compare it with the backend baseline." />
          {busy && !pending && <div className="muted small" style={{ marginTop: 10 }}>Hashing…</div>}
          {pending && (
            <div className="stack" style={{ marginTop: 14 }}>
              <div className="row">
                <strong>{pending.file.name}</strong>
                <span className="muted">{formatBytes(pending.file.size)}</span>
              </div>
              <HashDisplay label="Client SHA-256 (Web Crypto)" value={pending.sha256} />
              <label className="field">
                Evidence type
                <select className="input" value={evidenceType} onChange={(e) => setEvidenceType(e.target.value)}>
                  <option value="video">Video clip</option>
                  <option value="image">Still image / snapshot</option>
                  <option value="disk_image">Raw disk image</option>
                </select>
              </label>
              <button className="btn btn-primary" disabled={busy} onClick={ingest}><Lock size={16} /> Ingest with write-block & dual hash</button>
            </div>
          )}
        </Panel>

        <Panel title="Live RTSP surveillance intake" icon={Radio}>
          <div className="stack">
            <label className="field">
              RTSP stream URL
              <input className="input mono" value={rtspUrl} onChange={(e) => setRtspUrl(e.target.value)} />
            </label>
            <button className="btn" onClick={startRtsp}>Start intake</button>
            {rtspStatus && <div className="alert alert-info"><span>Intake {rtspStatus.status} for <span className="mono">{rtspStatus.url}</span></span></div>}
          </div>
        </Panel>
      </div>

      <Panel title="Case evidence (read-only originals)" icon={FolderLock}>
        <table className="table">
          <thead><tr><th>ID</th><th>File</th><th>Type</th><th>Size</th><th>SHA-256</th><th>MD5</th><th>Lock</th><th>Ingested</th></tr></thead>
          <tbody>
            {evidence.map((e) => (
              <tr key={e.evidence_id}>
                <td className="mono">{e.evidence_id}</td>
                <td>{e.filename}</td>
                <td><Badge tone="cyan">{e.evidence_type}</Badge></td>
                <td>{formatBytes(e.size_bytes)}</td>
                <td className="mono">{String(e.hash_sha256).slice(0, 16)}…</td>
                <td className="mono">{String(e.hash_md5).slice(0, 16)}…</td>
                <td>{e.is_read_only ? <Badge tone="emerald"><Lock size={11} /> 0o444</Badge> : <Badge tone="crimson">writable</Badge>}</td>
                <td className="muted">{formatDateTime(e.ingested_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
    </>
  );
}
```

### `frontend/src/views/IntegrityView.jsx`

```jsx
import { useEffect, useState } from "react";
import { ShieldCheck, ShieldAlert, Bug, RefreshCw } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { sha256Hex } from "../utils/crypto.js";
import { formatDateTime } from "../utils/format.js";

/**
 * Dual-hash integrity + live tamper simulator.
 * Left panel is 100% in-browser: baseline hash -> flip one byte in a copy ->
 * re-hash -> "TAMPER DETECTED". Right panel calls the backend for stored evidence.
 */
export default function IntegrityView({ caseId }) {
  // --- Local simulator state ---
  const [original, setOriginal] = useState(null);   // Uint8Array of the chosen file
  const [working, setWorking] = useState(null);     // forensic working copy
  const [baseline, setBaseline] = useState("");
  const [current, setCurrent] = useState("");
  const [tamperInfo, setTamperInfo] = useState(null);
  const [fileName, setFileName] = useState("");

  // --- Backend verification state ---
  const [evidence, setEvidence] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [result, setResult] = useState(null);

  useEffect(() => {
    api.getEvidence(caseId).then((list) => { setEvidence(list); setSelectedId(list[0]?.evidence_id ?? null); });
  }, [caseId]);

  async function load(file) {
    const bytes = new Uint8Array(await file.arrayBuffer());
    const hash = await sha256Hex(bytes);
    setFileName(file.name);
    setOriginal(bytes);
    setWorking(bytes.slice());  // isolated working copy, like storage/evidence/forensic_copies/
    setBaseline(hash);
    setCurrent(hash);
    setTamperInfo(null);
  }

  async function verify() {
    setCurrent(await sha256Hex(working));
  }

  async function simulateTamper() {
    const copy = working.slice();
    const offset = Math.floor(Math.random() * copy.length);
    const before = copy[offset];
    copy[offset] = before ^ 0x01;              // flip a single bit
    setWorking(copy);
    setTamperInfo({ offset, before, after: copy[offset] });
    setCurrent(await sha256Hex(copy));
  }

  function restore() {
    setWorking(original.slice());
    setCurrent(baseline);
    setTamperInfo(null);
  }

  const tampered = baseline && current && baseline !== current;

  return (
    <div className="grid grid-2">
      <Panel title="Live tamper simulator (in-browser)" icon={Bug}>
        <FileDropZone onFile={load} label="Drop any file to establish a SHA-256 baseline" />
        {original && (
          <div className="stack" style={{ marginTop: 14 }}>
            <div className="row"><strong>{fileName}</strong><span className="muted">{original.length.toLocaleString()} bytes</span></div>
            <HashDisplay label="Baseline SHA-256 (sealed at ingestion)" value={baseline} />
            <HashDisplay label="Live SHA-256 of working copy" value={current} compare={baseline} />
            <div className="row">
              <button className="btn" onClick={verify}><RefreshCw size={16} /> Re-verify</button>
              <button className="btn btn-danger" onClick={simulateTamper}><Bug size={16} /> Flip one bit</button>
              <button className="btn" onClick={restore} disabled={!tamperInfo}>Restore copy</button>
            </div>
            {tampered ? (
              <div className="alert alert-danger">
                <ShieldAlert size={18} />
                <span>
                  <strong>TAMPER DETECTED</strong> — byte at offset 0x{tamperInfo?.offset.toString(16).toUpperCase().padStart(8, "0")} changed
                  from 0x{tamperInfo?.before.toString(16).padStart(2, "0")} to 0x{tamperInfo?.after.toString(16).padStart(2, "0")}. One bit is enough to break the digest.
                </span>
              </div>
            ) : (
              <div className="alert alert-ok"><ShieldCheck size={18} /><span>Integrity verified — working copy matches the sealed baseline bit-for-bit.</span></div>
            )}
          </div>
        )}
      </Panel>

      <Panel title="Backend verification of stored evidence" icon={ShieldCheck}>
        <div className="stack">
          <label className="field">
            Evidence item
            <select className="input" value={selectedId ?? ""} onChange={(e) => setSelectedId(Number(e.target.value))}>
              {evidence.map((e) => <option key={e.evidence_id} value={e.evidence_id}>#{e.evidence_id} · {e.filename}</option>)}
            </select>
          </label>
          {selectedId && (() => {
            const e = evidence.find((x) => x.evidence_id === selectedId);
            return e ? (
              <>
                <HashDisplay label="Baseline SHA-256" value={e.hash_sha256} />
                <HashDisplay label="Baseline MD5" value={e.hash_md5} />
              </>
            ) : null;
          })()}
          <div className="row">
            <button className="btn btn-primary" onClick={async () => setResult(await api.verifyIntegrity(selectedId))}>Recalculate from disk</button>
            <button className="btn btn-danger" onClick={async () => setResult(await api.simulateTamper(selectedId))}>Simulate tamper on server copy</button>
          </div>
          {result && (
            <div className={`alert ${result.tamper_detected ? "alert-danger" : "alert-ok"}`}>
              {result.tamper_detected ? <ShieldAlert size={18} /> : <ShieldCheck size={18} />}
              <span>
                {result.tamper_detected ? <strong>TAMPER DETECTED</strong> : <strong>VERIFIED</strong>}
                {result.first_mutated_offset && <> · first mutated byte at <span className="mono">{result.first_mutated_offset}</span></>}
                <br /><span className="small">Checked {formatDateTime(result.checked_at)} · <Badge tone="muted">SHA-256 ∧ MD5</Badge></span>
              </span>
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}
```

### `frontend/src/views/LedgerView.jsx`

```jsx
import { useEffect, useState } from "react";
import { Blocks, CheckCircle2, AlertTriangle, Bug, Link2 } from "lucide-react";
import Panel from "../components/Panel.jsx";
import Badge from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { mockLedgerEvents } from "../services/mockData.js";
import { sealChain, verifyChain, GENESIS_HASH } from "../utils/custody.js";
import { formatDateTime } from "../utils/format.js";

/**
 * Blockchain-style chain-of-custody explorer.
 * Blocks come from the backend when available, otherwise the mock events are
 * sealed locally. Verification always runs locally too, so the UI can prove
 * the chain by itself: break a block and watch every later block invalidate.
 */
export default function LedgerView({ caseId }) {
  const [blocks, setBlocks] = useState([]);
  const [verdict, setVerdict] = useState(null);

  useEffect(() => {
    (async () => {
      const fromBackend = await api.getLedger(caseId);
      setBlocks(fromBackend?.length ? fromBackend : await sealChain(mockLedgerEvents));
      setVerdict(null);
    })();
  }, [caseId]);

  async function verify() {
    setVerdict(await verifyChain(blocks));
  }

  /** Simulate a rogue edit: change the actor name of block #2 without re-hashing. */
  async function tamperBlock() {
    const copy = blocks.map((b) => ({ ...b }));
    if (copy[2]) copy[2].actor_name = "UNKNOWN ACTOR";
    setBlocks(copy);
    setVerdict(await verifyChain(copy));
  }

  async function reset() {
    const fromBackend = await api.getLedger(caseId);
    setBlocks(fromBackend?.length ? fromBackend : await sealChain(mockLedgerEvents));
    setVerdict(null);
  }

  return (
    <>
      <Panel
        title="Chain-of-custody ledger"
        icon={Blocks}
        actions={
          <>
            <button className="btn btn-primary btn-sm" onClick={verify}><Link2 size={14} /> Verify chain</button>
            <button className="btn btn-danger btn-sm" onClick={tamperBlock}><Bug size={14} /> Tamper block #2</button>
            <button className="btn btn-sm" onClick={reset}>Reset</button>
          </>
        }
      >
        <div className="small muted" style={{ marginBottom: 12 }}>
          CurrentHash = SHA256(PreviousHash + Timestamp + Actor + Action + Payload). Genesis previous hash is 64 zeroes.
        </div>
        {verdict && (
          verdict.valid ? (
            <div className="alert alert-ok"><CheckCircle2 size={18} /><span><strong>CHAIN VALID</strong> — all {blocks.length} blocks re-hashed from Genesis to tip without discrepancy.</span></div>
          ) : (
            <div className="alert alert-danger"><AlertTriangle size={18} /><span><strong>CHAIN BROKEN at block #{verdict.brokenIndex}</strong> — {verdict.reason}. Every block after it is now untrusted.</span></div>
          )
        )}
      </Panel>

      <div className="stack">
        {blocks.map((b, i) => {
          const status = verdict ? (verdict.valid || b.block_number < verdict.brokenIndex ? "ok" : "broken") : "";
          return (
            <div key={b.block_number}>
              {i > 0 && <div className="block-link">↓</div>}
              <div className={`block-card ${status}`}>
                <div className="row" style={{ marginBottom: 8 }}>
                  <Badge tone="cyan">Block #{b.block_number}</Badge>
                  <Badge tone="purple">{b.action}</Badge>
                  <span className="muted small">{formatDateTime(b.timestamp)}</span>
                  <span className="spacer" />
                  <span className="small">Actor: <strong>{b.actor_name}</strong></span>
                </div>
                <div className="small" style={{ marginBottom: 8 }}>{b.payload}</div>
                <div className="grid grid-2">
                  <div className="hash-box"><div className="hash-label">Previous hash</div><div className="mono muted">{b.previous_hash === GENESIS_HASH ? "GENESIS (64 × 0)" : b.previous_hash}</div></div>
                  <div className="hash-box"><div className="hash-label">Current hash</div><div className="mono">{b.current_hash}</div></div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
}
```

### `frontend/src/views/RecoveryView.jsx`

```jsx
import { useEffect, useRef, useState } from "react";
import { Recycle, Download, ChevronLeft, ChevronRight, Search } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { sha256Hex } from "../utils/crypto.js";
import { scanBuffer, findJpegEnd } from "../utils/signatures.js";
import { formatBytes, downloadBlob } from "../utils/format.js";

/**
 * Deleted video recovery & raw sector carver.
 * 1. FileReader loads the dump into memory.
 * 2. scanBuffer() finds NALU / DHAV / JPEG signatures (client-side preview).
 * 3. JPEG hits are sliced out and painted on a Canvas with frame stepping.
 * 4. The same file is posted to the backend carver for confidence scoring.
 */
export default function RecoveryView() {
  const [file, setFile] = useState(null);
  const [bytes, setBytes] = useState(null);
  const [hash, setHash] = useState("");
  const [hits, setHits] = useState([]);
  const [frames, setFrames] = useState([]);       // [{ offset, blob }]
  const [frameIdx, setFrameIdx] = useState(0);
  const [backendFragments, setBackendFragments] = useState([]);
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef(null);

  async function load(f) {
    setBusy(true);
    setFile(f);
    // FileReader API as named in the stack; File.arrayBuffer() would also work.
    const buffer = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsArrayBuffer(f);
    });
    const data = new Uint8Array(buffer);
    setBytes(data);
    setHash(await sha256Hex(data));

    const found = scanBuffer(data);
    setHits(found);

    // Carve JPEG keyframes: from each SOI (FF D8 FF) to the next EOI (FF D9).
    const jpegs = [];
    for (const h of found) {
      if (h.signature.kind !== "image" || jpegs.length >= 24) continue;
      const end = findJpegEnd(data, h.offset);
      if (end > 0) jpegs.push({ offset: h.offset, blob: new Blob([data.slice(h.offset, end)], { type: "image/jpeg" }) });
    }
    setFrames(jpegs);
    setFrameIdx(0);

    const res = await api.carve(f);
    setBackendFragments(res.fragments ?? []);
    setBusy(false);
  }

  // Paint the current carved frame on the canvas whenever it changes.
  useEffect(() => {
    const frame = frames[frameIdx];
    const canvas = canvasRef.current;
    if (!frame || !canvas) return;
    const url = URL.createObjectURL(frame.blob);
    const img = new Image();
    img.onload = () => {
      canvas.width = img.width;
      canvas.height = img.height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0);
      ctx.fillStyle = "rgba(0,0,0,0.6)";
      ctx.fillRect(0, 0, 260, 24);
      ctx.fillStyle = "#ffffff";
      ctx.font = "13px monospace";
      ctx.fillText(`CARVED @ 0x${frame.offset.toString(16).toUpperCase().padStart(8, "0")}`, 8, 16);
      URL.revokeObjectURL(url);
    };
    img.src = url;
  }, [frames, frameIdx]);

  function exportFragment(offset, length, ext) {
    const slice = bytes.slice(offset, Math.min(bytes.length, offset + length));
    downloadBlob(new Blob([slice]), `carved_0x${offset.toString(16)}.${ext}`);
  }

  const summary = hits.reduce((acc, h) => { acc[h.signature.name] = (acc[h.signature.name] || 0) + 1; return acc; }, {});

  return (
    <>
      <Panel title="Raw sector carver" icon={Recycle}>
        <FileDropZone onFile={load} label="Drop a disk dump (.img/.raw/.bin), corrupted clip or .dav file" hint="Scans for H.264/H.265 NALU start codes (00 00 00 01), DHAV packets and JPEG keyframes." />
        {file && (
          <div className="stack" style={{ marginTop: 14 }}>
            <div className="row"><strong>{file.name}</strong><span className="muted">{formatBytes(file.size)}</span>{busy && <Badge tone="amber">scanning…</Badge>}</div>
            <HashDisplay label="SHA-256 of source (unchanged by carving)" value={hash} />
            <div className="row">
              {Object.entries(summary).map(([name, n]) => <Badge key={name} tone="cyan">{name}: {n}</Badge>)}
              {!busy && hits.length === 0 && <span className="muted small">No elementary stream signatures found in this file.</span>}
            </div>
          </div>
        )}
      </Panel>

      {file && (
        <div className="grid grid-2">
          <Panel title="Reconstructed keyframes (Canvas)" icon={Search}
            actions={frames.length > 0 && (
              <>
                <button className="btn btn-sm" onClick={() => setFrameIdx((i) => Math.max(0, i - 1))}><ChevronLeft size={14} /></button>
                <span className="small muted">{frameIdx + 1} / {frames.length}</span>
                <button className="btn btn-sm" onClick={() => setFrameIdx((i) => Math.min(frames.length - 1, i + 1))}><ChevronRight size={14} /></button>
                <button className="btn btn-sm" onClick={() => downloadBlob(frames[frameIdx].blob, `keyframe_0x${frames[frameIdx].offset.toString(16)}.jpg`)}><Download size={14} /> .jpg</button>
              </>
            )}>
            {frames.length ? <canvas ref={canvasRef} className="canvas-frame" /> : <div className="muted small">No JPEG keyframes carved from this file. H.264/H.265 fragments need the backend decoder (OpenCV) for playback.</div>}
          </Panel>

          <Panel title="Signature hits (first 500)">
            <div style={{ maxHeight: 360, overflow: "auto" }}>
              <table className="table">
                <thead><tr><th>Offset</th><th>Signature</th><th>Kind</th><th></th></tr></thead>
                <tbody>
                  {hits.map((h, i) => (
                    <tr key={i}>
                      <td className="mono">0x{h.offset.toString(16).toUpperCase().padStart(8, "0")}</td>
                      <td><Badge tone={h.signature.color}>{h.signature.name}</Badge></td>
                      <td className="muted">{h.signature.kind}</td>
                      <td><button className="btn btn-sm" onClick={() => exportFragment(h.offset, 2 * 1024 * 1024, h.signature.kind === "image" ? "jpg" : "h264")}><Download size={12} /></button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {backendFragments.length > 0 && (
        <Panel title="Carver confidence report">
          <table className="table">
            <thead><tr><th>Cluster offset</th><th>Signature</th><th>Codec</th><th>Est. duration</th><th>Confidence</th><th>Status</th></tr></thead>
            <tbody>
              {backendFragments.map((f) => (
                <tr key={f.record_id}>
                  <td className="mono">0x{Number(f.cluster_offset).toString(16).toUpperCase().padStart(8, "0")}</td>
                  <td className="mono">{f.hex_signature}</td>
                  <td>{f.codec}</td>
                  <td>{f.estimated_duration_sec ? `${f.estimated_duration_sec}s` : "—"}</td>
                  <td>{Math.round(f.confidence * 100)}%</td>
                  <td><Badge tone={toneFor(f.recovery_status)}>{f.recovery_status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      )}
    </>
  );
}
```

### `frontend/src/views/TimelineView.jsx`

```jsx
import { useEffect, useMemo, useState } from "react";
import { Clock, Camera } from "lucide-react";
import Panel from "../components/Panel.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { addSeconds, formatDateTime, formatOffset } from "../utils/format.js";

/**
 * Multi-camera clock normalization.
 * Normalized Time = Original Time + clock_offset_seconds (original never changes).
 * Each camera is a horizontal track; events are dots positioned by time.
 */
export default function TimelineView({ caseId }) {
  const [cameras, setCameras] = useState([]);
  const [events, setEvents] = useState([]);
  const [normalized, setNormalized] = useState(true);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.getTimeline(caseId).then(({ cameras, events }) => { setCameras(cameras); setEvents(events); });
  }, [caseId]);

  async function setOffset(cameraId, value) {
    const seconds = Number(value) || 0;
    setCameras((list) => list.map((c) => (c.camera_id === cameraId ? { ...c, clock_offset_seconds: seconds } : c)));
    await api.updateCameraOffset(cameraId, seconds);
  }

  // Compute the displayed time for each event (original or normalized).
  const placed = useMemo(() => {
    return events.map((ev) => {
      const cam = cameras.find((c) => c.camera_id === ev.camera_id);
      const offset = cam?.clock_offset_seconds ?? 0;
      const normalized_timestamp = addSeconds(ev.original_timestamp, offset);
      return { ...ev, normalized_timestamp, shown: normalized ? normalized_timestamp : ev.original_timestamp };
    });
  }, [events, cameras, normalized]);

  const times = placed.map((e) => new Date(e.shown).getTime());
  const min = times.length ? Math.min(...times) : Date.now();
  const max = times.length ? Math.max(...times) : min;
  const span = Math.max(max - min, 60_000);
  const pct = (iso) => `${((new Date(iso).getTime() - min) / span) * 90 + 5}%`;

  return (
    <>
      <div className="grid grid-2">
        <Panel title="Camera clock offsets" icon={Camera}>
          <table className="table">
            <thead><tr><th>Camera</th><th>Res / FPS</th><th>Δt offset (s)</th><th>Applied</th></tr></thead>
            <tbody>
              {cameras.map((c) => (
                <tr key={c.camera_id}>
                  <td><strong>{c.name}</strong><div className="muted small">ch {c.channel_number}</div></td>
                  <td className="muted">{c.resolution} · {c.fps} fps</td>
                  <td><input className="input" type="number" style={{ width: 110 }} value={c.clock_offset_seconds} onChange={(e) => setOffset(c.camera_id, e.target.value)} /></td>
                  <td><Badge tone={c.clock_offset_seconds === 0 ? "muted" : "amber"}>{formatOffset(c.clock_offset_seconds)}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="small muted" style={{ marginTop: 10 }}>Δt = True incident time (NTP anchor) − CCTV OSD time. Edits are logged to the custody ledger by the backend.</div>
        </Panel>

        <Panel title="Selected event">
          {selected ? (
            <div className="stack">
              <div><Badge tone={toneFor(selected.type)}>{selected.type}</Badge> <strong>{selected.label}</strong></div>
              <div className="hash-box"><div className="hash-label">Original OSD timestamp (untouched)</div><div className="mono">{formatDateTime(selected.original_timestamp)}</div></div>
              <div className="hash-box"><div className="hash-label">Normalized master timestamp</div><div className="mono" style={{ color: "var(--cyan)" }}>{formatDateTime(selected.normalized_timestamp)}</div></div>
            </div>
          ) : <div className="muted small">Click a dot on the timeline to compare its original and normalized timestamps.</div>}
        </Panel>
      </div>

      <Panel title="Master incident timeline" icon={Clock}
        actions={<button className={`btn btn-sm ${normalized ? "btn-primary" : ""}`} onClick={() => setNormalized((v) => !v)}>{normalized ? "Showing normalized" : "Showing original OSD"}</button>}>
        <div className="ruler">
          {[0, 0.25, 0.5, 0.75, 1].map((f) => (
            <span key={f} style={{ left: `${f * 90 + 5}%` }}>{new Date(min + f * span).toISOString().slice(11, 19)}</span>
          ))}
        </div>
        {cameras.map((cam) => (
          <div className="track" key={cam.camera_id}>
            <div className="track-label">{cam.name}</div>
            {placed.filter((e) => e.camera_id === cam.camera_id).map((e) => (
              <div
                key={e.event_id}
                className="track-event"
                title={`${e.label} @ ${formatDateTime(e.shown)}`}
                style={{ left: pct(e.shown), background: `var(--${toneFor(e.type)})`, color: `var(--${toneFor(e.type)})` }}
                onClick={() => setSelected(e)}
              />
            ))}
          </div>
        ))}
        <div className="legend" style={{ marginTop: 8 }}>
          <span style={{ color: "var(--cyan)" }}>Person</span>
          <span style={{ color: "var(--amber)" }}>Vehicle</span>
          <span style={{ color: "var(--purple)" }}>Motion</span>
        </div>
      </Panel>
    </>
  );
}
```

### `frontend/src/views/VideoPlayerView.jsx`

```jsx
import { useEffect, useRef, useState } from "react";
import { Video, Eye } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { formatClock, formatDateTime, addSeconds } from "../utils/format.js";

const HUD_COLORS = { Person: "#3b82f6", Vehicle: "#f59e0b", Object: "#22c55e", Motion: "#94a3b8", Face: "#4ade80" };
const WINDOW_SEC = 1.5;  // a detection is drawn while |video time − detection time| < window
const RECORDED_START = "2026-09-13T22:30:00Z";   // OSD start time burnt into the demo stream

/**
 * Forensic video player with an HTML5 Canvas HUD overlay.
 * A <canvas> is absolutely positioned over the <video>; on every animation
 * frame we clear it and draw the bounding boxes near the current time.
 */
export default function VideoPlayerView({ caseId }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [src, setSrc] = useState(null);
  const [evidence, setEvidence] = useState([]);
  const [evidenceId, setEvidenceId] = useState(null);
  const [detections, setDetections] = useState([]);
  const [time, setTime] = useState(0);
  const [offset, setOffset] = useState(330);

  useEffect(() => {
    api.getEvidence(caseId).then((list) => { setEvidence(list); setEvidenceId(list[0]?.evidence_id ?? null); });
  }, [caseId]);

  useEffect(() => {
    if (evidenceId != null) api.getDetections(evidenceId).then(setDetections);
  }, [evidenceId]);

  function loadFile(file) {
    if (src) URL.revokeObjectURL(src);
    setSrc(URL.createObjectURL(file));  // Blob URL: the browser streams the local file, nothing is uploaded
  }

  // Draw loop: runs via requestAnimationFrame while the component is mounted.
  useEffect(() => {
    let raf;
    const draw = () => {
      const video = videoRef.current, canvas = canvasRef.current;
      if (video && canvas) {
        if (canvas.width !== video.clientWidth || canvas.height !== video.clientHeight) {
          canvas.width = video.clientWidth; canvas.height = video.clientHeight;
        }
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const t = video.currentTime;
        for (const d of detections) {
          if (Math.abs(d.timestamp_sec - t) > WINDOW_SEC) continue;
          const color = HUD_COLORS[d.label] ?? "#ffffff";
          const x = d.bbox_x * canvas.width, y = d.bbox_y * canvas.height, w = d.bbox_w * canvas.width, h = d.bbox_h * canvas.height;
          ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.strokeRect(x, y, w, h);
          ctx.fillStyle = color; ctx.font = "bold 12px monospace";
          const tag = `${d.label} ${(d.confidence * 100).toFixed(0)}%`;
          ctx.fillRect(x, y - 16, ctx.measureText(tag).width + 8, 16);
          ctx.fillStyle = "#000000"; ctx.fillText(tag, x + 4, y - 4);
        }
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [detections]);

  const seek = (sec) => { if (videoRef.current) { videoRef.current.currentTime = sec; videoRef.current.pause(); } };

  return (
    <div className="grid grid-2" style={{ gridTemplateColumns: "2fr 1fr" }}>
      <Panel title="Forensic player + Canvas HUD" icon={Video}>
        {!src && <FileDropZone accept="video/*" onFile={loadFile} label="Drop a CCTV clip (.mp4 / .webm) to play locally" hint="Playback uses a Blob URL — the file never leaves your machine." />}
        {src && (
          <div className="player-wrap">
            <video ref={videoRef} src={src} controls onTimeUpdate={(e) => setTime(e.target.currentTime)} />
            <canvas ref={canvasRef} className="hud" />
            <div className="osd">
              <span>REC {formatDateTime(addSeconds(RECORDED_START, time))}</span>
              <span style={{ color: "var(--cyan)" }}>MASTER {formatDateTime(addSeconds(RECORDED_START, time + offset))}</span>
              <span className="muted">{formatClock(time)}</span>
            </div>
          </div>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          <label className="field">Camera Δt offset (s)<input className="input" type="number" style={{ width: 120 }} value={offset} onChange={(e) => setOffset(Number(e.target.value) || 0)} /></label>
          <div className="legend">
            {Object.entries(HUD_COLORS).map(([label, color]) => <span key={label} style={{ color }}>{label}</span>)}
          </div>
          {src && <button className="btn btn-sm" onClick={() => { URL.revokeObjectURL(src); setSrc(null); }}>Change clip</button>}
        </div>
      </Panel>

      <Panel title="AI detections (investigative leads)" icon={Eye}>
        <label className="field" style={{ marginBottom: 10 }}>
          Evidence item
          <select className="input" value={evidenceId ?? ""} onChange={(e) => setEvidenceId(Number(e.target.value))}>
            {evidence.map((e) => <option key={e.evidence_id} value={e.evidence_id}>#{e.evidence_id} · {e.filename}</option>)}
          </select>
        </label>
        <table className="table">
          <thead><tr><th>Time</th><th>Label</th><th>Conf.</th></tr></thead>
          <tbody>
            {detections.map((d) => (
              <tr key={d.detection_id} style={{ cursor: "pointer" }} onClick={() => seek(d.timestamp_sec)}>
                <td className="mono">{formatClock(d.timestamp_sec)}</td>
                <td><Badge tone={toneFor(d.label)}>{d.label}</Badge></td>
                <td>{(d.confidence * 100).toFixed(0)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="small muted" style={{ marginTop: 10 }}>Face boxes are geometric boundaries only — no biometric matching (ISO/IEC 27037 impartiality).</div>
      </Panel>
    </div>
  );
}
```

### `frontend/src/views/ReportsView.jsx`

```jsx
import { useEffect, useState } from "react";
import { FileText, Download, FileJson, Table2 } from "lucide-react";
import Panel from "../components/Panel.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import { api } from "../services/api.js";
import { sha256Hex } from "../utils/crypto.js";
import { downloadBlob } from "../utils/format.js";

/**
 * Section 65B reporting & multi-format export.
 * PDF is produced by ReportLab on the backend; JSON and CSV are assembled here
 * from the same case data and downloaded with the Blob API.
 */
export default function ReportsView({ caseId, activeCase }) {
  const [evidence, setEvidence] = useState([]);
  const [status, setStatus] = useState(null);
  const [pdfHash, setPdfHash] = useState("");

  useEffect(() => { api.getEvidence(caseId).then(setEvidence); }, [caseId]);

  const caseNo = activeCase?.case_number ?? "case";

  async function makePdf() {
    setStatus("Generating PDF on backend…");
    const blob = await api.generateReport(caseId);
    if (!blob) { setStatus("PDF generation requires the FastAPI backend (ReportLab). Start it and retry."); return; }
    setPdfHash(await sha256Hex(await blob.arrayBuffer()));  // document self-seal, verified client-side
    downloadBlob(blob, `${caseNo}_Section65B.pdf`);
    setStatus("PDF downloaded.");
  }

  function exportJson() {
    const payload = { standard: ["ISO/IEC 27037", "Section 65B IEA"], case: activeCase, evidence, generated_at: new Date().toISOString() };
    downloadBlob(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }), `${caseNo}_judicial.json`);
  }

  function exportCsv() {
    const header = ["evidence_id", "filename", "evidence_type", "size_bytes", "hash_sha256", "hash_md5", "is_read_only", "ingested_at"];
    const rows = evidence.map((e) => header.map((k) => `"${String(e[k] ?? "").replaceAll('"', '""')}"`).join(","));
    downloadBlob(new Blob([[header.join(","), ...rows].join("\n")], { type: "text/csv" }), `${caseNo}_evidence.csv`);
  }

  return (
    <div className="grid grid-2">
      <Panel title="Section 65B examination certificate" icon={FileText}>
        <div className="stack">
          <div className="small muted">
            Includes: device provenance, dual hash seals, clock normalization matrix, carved segment offsets, full custody chain and examiner credentials. The PDF is itself SHA-256 sealed on generation.
          </div>
          <table className="table">
            <tbody>
              <tr><th>Case</th><td>{activeCase?.case_number} — {activeCase?.name}</td></tr>
              <tr><th>Examiner</th><td>{activeCase?.investigator_name}</td></tr>
              <tr><th>Authority</th><td>{activeCase?.organization}</td></tr>
              <tr><th>Evidence items</th><td>{evidence.length}</td></tr>
            </tbody>
          </table>
          <button className="btn btn-primary" onClick={makePdf}><Download size={16} /> Generate & download PDF</button>
          {status && <div className="alert alert-info"><span>{status}</span></div>}
          {pdfHash && <HashDisplay label="PDF self-seal SHA-256 (verified in browser)" value={pdfHash} />}
        </div>
      </Panel>

      <Panel title="Other export formats">
        <div className="stack">
          <button className="btn" onClick={exportJson}><FileJson size={16} /> Judicial JSON</button>
          <button className="btn" onClick={exportCsv}><Table2 size={16} /> Evidence CSV summary</button>
          <div className="small muted">Both are built entirely in the browser with the Blob API, so they work even in demo mode.</div>
        </div>
      </Panel>
    </div>
  );
}
```

### `frontend/src/views/UniversalScannerView.jsx`

```jsx
import { useRef, useState } from "react";
import { ScanSearch, Recycle, Eye, Clock, ShieldCheck, ShieldAlert } from "lucide-react";
import Panel from "../components/Panel.jsx";
import FileDropZone from "../components/FileDropZone.jsx";
import HashDisplay from "../components/HashDisplay.jsx";
import Badge, { toneFor } from "../components/Badge.jsx";
import { api } from "../services/api.js";
import { sha256File } from "../utils/crypto.js";
import { formatBytes } from "../utils/format.js";

/**
 * Error Level Analysis in the browser:
 * draw image -> re-encode as JPEG at 90% via canvas.toBlob -> pixel diff ×10.
 * Regions that were pasted/edited compress differently and glow brighter.
 */
async function runEla(file, outCanvas, quality = 0.9) {
  const bitmap = await createImageBitmap(file);
  const w = Math.min(bitmap.width, 720), h = Math.round(bitmap.height * (w / bitmap.width));
  const base = document.createElement("canvas"); base.width = w; base.height = h;
  const bctx = base.getContext("2d"); bctx.drawImage(bitmap, 0, 0, w, h);

  const jpeg = await new Promise((r) => base.toBlob(r, "image/jpeg", quality));
  const re = await createImageBitmap(jpeg);
  const rc = document.createElement("canvas"); rc.width = w; rc.height = h;
  const rctx = rc.getContext("2d"); rctx.drawImage(re, 0, 0, w, h);

  const a = bctx.getImageData(0, 0, w, h).data, b = rctx.getImageData(0, 0, w, h).data;
  const out = bctx.createImageData(w, h);
  let total = 0;
  for (let i = 0; i < a.length; i += 4) {
    const d = (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2])) / 3;
    const v = Math.min(255, d * 10);
    out.data[i] = v; out.data[i + 1] = v * 0.4; out.data[i + 2] = 255 - v; out.data[i + 3] = 255;
    total += d;
  }
  outCanvas.width = w; outCanvas.height = h;
  outCanvas.getContext("2d").putImageData(out, 0, 0);
  return { meanError: total / (a.length / 4) };
}

/** Universal Forensic Diagnostic Studio: one drop, four pillars. */
export default function UniversalScannerView() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [hash, setHash] = useState("");
  const [report, setReport] = useState(null);
  const [ela, setEla] = useState(null);
  const [busy, setBusy] = useState(false);
  const elaRef = useRef(null);

  async function diagnose(f) {
    setBusy(true); setReport(null); setEla(null);
    setFile(f);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(f.type.startsWith("image/") || f.type.startsWith("video/") ? URL.createObjectURL(f) : null);
    setHash(await sha256File(f));
    const [result] = await Promise.all([
      api.universalDiagnose(f),
      f.type.startsWith("image/") && elaRef.current ? runEla(f, elaRef.current).then(setEla).catch(() => null) : Promise.resolve(),
    ]);
    setReport(result);
    setBusy(false);
  }

  const modified = report?.tamper?.verdict === "MODIFICATION_DETECTED";

  return (
    <>
      <Panel title="Universal Forensic Diagnostic Studio — 4-in-1 pipeline" icon={ScanSearch}>
        <FileDropZone onFile={diagnose} label="Drop any video, photo, or corrupted/raw disk file" hint="Runs Recovery · AI Detection · Timeline · Tamper Audit in one pass." />
        {file && (
          <div className="stack" style={{ marginTop: 14 }}>
            <div className="row"><strong>{file.name}</strong><span className="muted">{formatBytes(file.size)} · {file.type || "application/octet-stream"}</span>{busy && <Badge tone="amber">analysing…</Badge>}</div>
            <HashDisplay label="SHA-256 baseline" value={hash} />
          </div>
        )}
      </Panel>

      {report && (
        <>
          <div className={`alert ${modified ? "alert-danger" : "alert-ok"}`}>
            {modified ? <ShieldAlert size={22} /> : <ShieldCheck size={22} />}
            <div>
              <div className="verdict">{modified ? "HAS IT CHANGED? YES" : "HAS IT CHANGED? NO"}</div>
              <div className="small">Verdict: <strong>{report.tamper.verdict}</strong>{report.tamper.changes.length > 0 && <> — {report.tamper.changes.join("; ")}</>}</div>
            </div>
          </div>

          <div className="grid grid-4">
            <Panel title="1 · Recovery" icon={Recycle}>
              <div className="stack small">
                <div>Health: <Badge tone={report.recovery.health === "HEALTHY" ? "emerald" : "crimson"}>{report.recovery.health}</Badge></div>
                <div>Fragments found: <strong>{report.recovery.fragments_found}</strong></div>
                <div>Playable units: <strong>{report.recovery.playable_units}</strong></div>
                <div className="muted">{report.recovery.notes}</div>
              </div>
            </Panel>
            <Panel title="2 · AI detection" icon={Eye}>
              <div className="stack small">
                {report.detections.map((d, i) => <div key={i}><Badge tone={toneFor(d.label)}>{d.label}</Badge> {(d.confidence * 100).toFixed(0)}%</div>)}
                {report.detections.length === 0 && <div className="muted">No objects localized.</div>}
              </div>
            </Panel>
            <Panel title="3 · Timeline" icon={Clock}>
              <div className="stack small">
                <div>FPS: <strong>{report.timeline.fps ?? "n/a"}</strong></div>
                <div>Duration: <strong>{report.timeline.duration_sec}s</strong></div>
                <div>Keyframe interval: <strong>{report.timeline.keyframe_interval ?? "n/a"}</strong></div>
                <div>Cadence breaks: {report.timeline.cadence_breaks.length ? report.timeline.cadence_breaks.map((c) => <Badge key={c} tone="crimson">{c}</Badge>) : <Badge tone="emerald">none</Badge>}</div>
              </div>
            </Panel>
            <Panel title="4 · Tamper audit" icon={ShieldCheck}>
              <div className="stack small">
                <div>Software tags: {report.tamper.software_tags.length ? report.tamper.software_tags.join(", ") : <span className="muted">none</span>}</div>
                {report.tamper.changes.map((c) => <div key={c}>• {c}</div>)}
                {ela && <div>ELA mean error: <strong>{ela.meanError.toFixed(2)}</strong> {ela.meanError > 6 ? <Badge tone="amber">elevated</Badge> : <Badge tone="emerald">uniform</Badge>}</div>}
              </div>
            </Panel>
          </div>
        </>
      )}

      <div className="grid grid-2">
        <Panel title="Preview">
          {preview && file?.type.startsWith("image/") && <img src={preview} alt="evidence preview" style={{ width: "100%", borderRadius: 8 }} />}
          {preview && file?.type.startsWith("video/") && <video src={preview} controls style={{ width: "100%", borderRadius: 8 }} />}
          {file && !preview && <div className="muted small">Raw/binary file — no visual preview. Use the Deleted Recovery module to carve keyframes.</div>}
          {!file && <div className="muted small">Preview appears here after you drop a file.</div>}
        </Panel>
        <Panel title="Error Level Analysis heatmap (images)">
          <canvas ref={elaRef} className="canvas-frame" style={{ display: ela ? "block" : "none" }} />
          {!ela && <div className="muted small">Drop a JPEG/PNG photo. Bright regions compress differently from their surroundings, which typically indicates splicing or local edits.</div>}
        </Panel>
      </div>
    </>
  );
}
```

