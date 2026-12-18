# Link Idea — Architecture and Plan

## 1. Requirements analysis
Platform connecting Algerian project owners with investors. Roles: **guest, investor, owner, admin**. Trilingual (AR default/RTL, FR, EN). Separate React SPA and Flask REST API with PostgreSQL. Scope is limited to the seven agreed modules (homepage, investor accounts, owner accounts, investors listing, projects listing, admin accounts, admin tests) plus the first language.

## 2. Architecture
```
React SPA (Vite)  ──HTTPS/JSON──▶  Flask REST API (/api/v1)  ──SQLAlchemy──▶  PostgreSQL
  i18next, Router                   JWT auth, RBAC, validation                 Alembic migrations
  Axios client                      Uploads on disk (S3-ready abstraction)
```
- Auth: access + refresh JWT (Flask-JWT-Extended). Role and `is_active` are read from the database on every protected request, never trusted from the client.
- RBAC: decorator `@role_required("admin")`; ownership checks on every write (`resource.user_id == current_user.id`).
- Uploads: extension + MIME + size validation, random filenames, stored outside the code tree.
- Admin dashboard is a separate route tree (`/admin/*`) guarded on the frontend for UX and on the backend for security.
- Pagination, search and filters are server-side (`?page=&per_page=&q=&sort=`).

## 3. Database schema (PostgreSQL)
| Table | Key columns |
|---|---|
| users | id, email (unique), phone, password_hash, full_name, role (investor/owner/admin), avatar_path, is_active, created_at |
| investor_profiles | user_id (PK/FK), title, bio, location, budget_min, budget_max, background |
| owner_profiles | user_id (PK/FK), bio, location, background |
| investor_sectors | investor_id FK, category_id FK (preferred sectors, M2M) |
| categories | id, slug, name_ar, name_fr, name_en |
| projects | id, owner_id FK, category_id FK, title, summary, description, stage, amount_required, expected_value, location, business_model, status (pending/approved/rejected/hidden), rejection_reason, created_at |
| project_files | id, project_id FK, kind (image/document), path, original_name |
| saved_projects | user_id FK, project_id FK, created_at (composite PK) |
| contact_requests | id, sender_id FK, recipient_id FK, project_id FK null, message, status, created_at |
| tests | id, title, category_id FK null, description, is_active |
| questions | id, test_id FK, text, type (single/multiple/text), position |
| answers | id, question_id FK, text, is_correct null, score null, position |
| test_results | id, test_id FK, user_id FK, score, responses (JSONB), submitted_at |
| articles | id, title_*, body_*, published_at, is_published |
| faqs | id, question_*, answer_*, position, is_published |
| notifications | id, user_id FK, type, payload (JSONB), read_at, created_at |
| site_settings | key, value (JSONB) — site info, homepage content, platform statistics |

Test content is intentionally generic and fully admin-configured; no test content is invented.

## 4. Backend structure
```
backend/
  app/
    __init__.py        # create_app(), extensions, blueprint registration
    config.py          # Dev/Prod config from environment
    extensions.py      # db, migrate, jwt, cors
    models/            # one module per table group
    schemas/           # input validation + serialization
    api/               # blueprints: auth, users, investors, projects, contacts, tests, admin, content
    services/          # business logic (uploads, notifications)
    utils/             # decorators (role_required), errors, pagination
  migrations/
  tests/
  requirements.txt  .env.example  run.py
```

## 5. Frontend structure (implemented in Phase 1)
```
frontend/src/
  api/client.js            Axios instance + JWT header
  i18n/index.js            language registry (add a language = 1 JSON + 1 line)
  i18n/locales/{ar,fr,en}.json
  components/ui/           Button, Logo, Avatar, SectionHeading
  components/layout/       Navbar, Footer, LanguageSwitcher, MainLayout
  components/cards/        ProjectCard, InvestorCard
  components/home/         Hero, Stats, FeaturedProjects, FeaturedInvestors, HowItWorks,
                           WhyLinkIdea, Benefits, Articles, FAQ, FinalCTA
  data/sample.js           sample data (replaced by API in Phase 5)
  pages/                   Home, PendingPage, NotFound
  utils/format.js          number/date formatting per language
```
Later phases add: `context/AuthContext`, `pages/auth/*`, `pages/projects/*`, `pages/investors/*`, `pages/dashboard/*`, `pages/admin/*`, `components/forms/*`, `components/admin/*` (DataTable, ConfirmDialog, StatCard, Sidebar).

## 6. Design direction
- **Signature motif:** the orbit swoosh from the logo. It links a project and an investor in the hero and returns, quietly, in the final call to action.
- **Palette:** exactly the brief (Primary #0875E8, Secondary #079CEB, Deep #073B91, Navy #071B3A, Mist #EAF5FF, Background #F7FAFF). Gradients only run Deep → Primary → Sky, as in the logo.
- **Type:** Tajawal for Arabic, DM Sans for Latin text and numerals. Sentence case, no all-caps labels.
- **Layout:** start-aligned content using logical properties (`ms-`, `ps-`, `start-`, `end-`), so RTL/LTR mirror without separate styles.
- **Motion:** one orchestrated hero sequence; interaction motion only (menus, accordion). Reduced-motion respected.
- **Reuse:** cards, buttons and headings are shared components that the listing pages and dashboards reuse.

## 7. Implementation plan
1. **Phase 1 (done):** setup, design system, homepage, responsive navigation, layout, i18n.
2. **Phase 2:** Flask app + models + auth API; registration (investor/owner), login, profile, AuthContext, protected routes.
3. **Phase 3:** investors and projects listing APIs and pages (search, filters, sorting, pagination), detail pages, save and contact.
4. **Phase 4:** admin dashboard: overview, accounts, projects review, configurable tests, content settings.
5. **Phase 5:** replace sample data with API, security review, tests, responsive polish.
