# FaceLink Frontend

React 19 + TypeScript + Vite frontend for public sighting reports and the officer workspace.

## Setup

```powershell
cd frontend
npm install
```

Create `.env.local` if the backend is not using its default URL:

```env
VITE_API_URL=http://localhost:8000/api/v1
```

## Run

```powershell
npm run dev -- --host localhost
```

Open [http://localhost:3000](http://localhost:3000).

## Routes

- `/` — public landing page.
- `/report` — public sighting report.
- `/report/image` and `/report/video` — upload flows.
- `/officer/login` — officer presentation login.
- `/officer/dashboard` — officer overview.
- `/officer/cases` — cases and case details.
- `/officer/matches` — AI matches and match details.
- `/officer/register` — missing-person registration.
- `/officer/cctv` — CCTV upload.
- `/officer/surveillance` — surveillance placeholder/status view.
- `/officer/analytics`, `/officer/notifications`, `/officer/profile` — workspace tools.

Officer routes are intentionally available for demos. Authentication is connected for login, while local fallback data keeps presentation flows usable when APIs are offline.

## Validation

```powershell
npm run build
npm run lint
```

The frontend uses Axios for API calls, React Hook Form/Zod for form validation, and Framer Motion for restrained transitions. No binary media is bundled with the frontend.

