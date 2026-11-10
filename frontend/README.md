# AMR Sentinel — Frontend Application

Antimicrobial Resistance Surveillance & Early-Warning Research Platform web interface.

Built with **Next.js 16 (App Router)**, **TypeScript**, **Tailwind CSS**, **Lucide Icons**, and **TanStack React Query**.

---

## Architecture & Design System

The frontend application adopts a minimal scientific SaaS dashboard aesthetic:
- **Palette**: Slate/neutral backgrounds with deep teal accents and high-contrast status tokens (success, warning, alert).
- **Theme**: Full light/dark mode support powered by `next-themes`.
- **Layout**: Persistent responsive sidebar navigation, context-aware header, and breadcrumbs.
- **Data Layer**: Centralized typed HTTP API client (`src/lib/api/client.ts`) with injectable authentication tokens, TanStack Query provider, and typed domain contracts (`src/types/api.ts`).

---

## Directory Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── (auth)/
│   │   │   └── login/page.tsx          # Institutional authentication interface
│   │   ├── (dashboard)/
│   │   │   ├── layout.tsx              # App shell (Sidebar + Header + Main)
│   │   │   ├── page.tsx                # Overview dashboard & pipeline status
│   │   │   ├── ast/page.tsx            # AST ingestion & monthly aggregates
│   │   │   ├── baselines/page.tsx      # Baseline parameters & override audit
│   │   │   ├── monitoring/page.tsx     # CUSUM surveillance detection runs
│   │   │   ├── alerts/page.tsx         # Surveillance alerts & resolution
│   │   │   ├── laboratories/page.tsx   # Multi-tenant laboratory management
│   │   │   └── settings/page.tsx       # System parameters & API settings
│   │   ├── globals.css                 # Slate/teal theme tokens
│   │   └── layout.tsx                  # Root layout with Query & Theme providers
│   ├── components/
│   │   ├── layout/
│   │   │   ├── header.tsx              # Application header & user dropdown
│   │   │   ├── sidebar.tsx             # Collapsible primary navigation
│   │   │   └── theme-toggle.tsx        # Dark/light theme switch
│   │   └── ui/                         # Reusable atomic UI components
│   │       ├── badge.tsx
│   │       ├── button.tsx
│   │       ├── card.tsx
│   │       ├── dialog.tsx
│   │       ├── dropdown-menu.tsx
│   │       ├── input.tsx
│   │       ├── skeleton.tsx
│   │       ├── table.tsx
│   │       └── tooltip.tsx
│   ├── lib/
│   │   ├── api/client.ts               # Typed HTTP client with error handling
│   │   └── utils.ts                    # Styling and className merge helpers
│   ├── providers/
│   │   ├── index.tsx                   # Combined application provider
│   │   ├── query-provider.tsx          # TanStack React Query client
│   │   └── theme-provider.tsx          # next-themes wrapper
│   └── types/
│       └── api.ts                      # Strict TypeScript types for backend API
├── .env.example                        # Template environment variables
├── package.json
└── tsconfig.json
```

---

## Getting Started

### Prerequisites

- Node.js &ge; 18.17 (Node.js 24 recommended)
- npm &ge; 9

### Environment Configuration

Copy the example environment file:

```bash
cp .env.example .env.local
```

Configure `NEXT_PUBLIC_API_BASE_URL` to point to the AMR Sentinel FastAPI backend:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

### Development Server

Run the development server:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Typecheck & Linting

```bash
# TypeScript compiler verification
npx tsc --noEmit

# ESLint validation
npm run lint
```

### Production Build

```bash
npm run build
npm run start
```

---

## Milestone Integration Roadmap

- **Milestone 10.1 (Current)**: Foundation, typography, design system, API client, application shell, and initial overview state.
- **Milestone 10.2**: Authentication, JWT session persistence, RBAC context, and user profile management.
- **Milestone 10.3**: AST data ingestion, drag-and-drop CSV upload, ingestion job polling, and monthly aggregation table.
- **Milestone 10.4**: Statistical baselines table, baseline calculation triggers, and expert parameter override modal.
- **Milestone 10.5**: CUSUM surveillance execution, run history, and alert lifecycle management (acknowledge/resolve).
- **Milestone 10.6**: Multi-laboratory switching, tenant isolation, and administrative controls.
