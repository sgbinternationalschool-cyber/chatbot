# SGBS Admissions Assistant

Multilingual admissions assistant for Seth Govardhan Biyani School (website chat + Meta WhatsApp Cloud API), with an admissions CRM and a management dashboard. Claude is the AI engine; every answer comes only from school-approved knowledge.

**Status (v0.5, 11 Dec 2026): all 10 phases are built and tested locally. Not production-ready.** Live Claude answers, Docker, real WhatsApp delivery and Edusprint are **not tested** (see [docs/STATUS.md](docs/STATUS.md)). Test results: [reports/TEST_REPORT.md](reports/TEST_REPORT.md) – 478 automated API tests and 15 browser checks, all passing.

| Phase | Status |
|---|---|
| 1–2 Architecture, database, auth, roles, audit, mock ERP | ✅ tested |
| 3 Knowledge base (prospectuses, uploads, approval, versions, conflicts) | ✅ tested |
| 4 AI engine (languages, confidentiality guard, retrieval, Claude, learning loop) | ✅ tested offline · ⚠️ live Claude untested |
| 5 Management dashboard, test console, WhatsApp simulator | ✅ tested (browser) |
| 6 CRM: enquiries, hot/warm/cold, follow-ups, notes, activity | ✅ tested |
| 7 Excel/CSV import into the mock ERP | ✅ tested |
| 8 Analytics, exports, settings, retention, privacy erase, audit | ✅ tested |
| 9 Website widget · Meta WhatsApp Cloud API module | ✅ widget tested · ⚠️ WhatsApp tested with simulated Meta payloads only |
| 10 Testing & documentation | ✅ |

## Start it (local, without Docker – tested)
Needs Node 22 and PostgreSQL 16 with `pgvector`.
```bash
# 1. As a Postgres superuser, create the database and owner role (once):
#    run the SQL inside docker/postgres/init.sh
cp .env.example .env     # 2. set every DATABASE_* password and choose SEED_* temporary passwords
npm install              # 3.
npm run migrate          # 4. creates schemas and the three database roles
npm run seed             # 5. test families, prospectus + school-confirmed knowledge (nothing approved)
npm start                # 6. builds the dashboard, starts the server on http://localhost:4000
```

## Start it with Docker – ⚠️ not tested
```bash
cp .env.example .env     # fill in as above
docker compose up --build
```
The image builds the dashboard and runs migrate → seed → server. It could not be built here because Docker Hub was blocked in the build environment, so treat it as untested until it runs on your machine.

## Addresses
| What | URL |
|---|---|
| Management dashboard | http://localhost:4000/admin/ |
| Chatbot test console (website) | http://localhost:4000/admin/test |
| WhatsApp simulator | http://localhost:4000/admin/simulator |
| Website preview with the chat widget | http://localhost:4000/widget/ |
| Health check | http://localhost:4000/health |

## Sign in
| Email | Role | Password |
|---|---|---|
| admin@sgbs.local | Super Admin | the `SEED_ADMIN_PASSWORD` you chose |
| manager@sgbs.local | Admissions Manager (approves knowledge, sees sensitive enquiries) | `SEED_DEMO_USERS_PASSWORD` |
| counsellor@sgbs.local | Admissions Counsellor (assigned enquiries only) | `SEED_DEMO_USERS_PASSWORD` |
| content@sgbs.local | Content Manager (uploads; cannot approve) | `SEED_DEMO_USERS_PASSWORD` |
| analyst@sgbs.local | Analyst (aggregate reports only) | `SEED_DEMO_USERS_PASSWORD` |

Every account must set a new password at first sign-in. Passwords are never stored in the code or the docs.

## First steps
1. **Approve knowledge.** Nothing is live yet. Open *Knowledge base* → status *Awaiting approval*. Review each item, then approve (bulk-approve works for source-verified and school-confirmed items). Approve the 2027–28 *Age eligibility* cut-offs. Items you're unsure of stay pending; the bot says it has no verified details and offers a callback.
2. **Test the chat.** *Test console*: try the sample questions in every language, including the *Tricky / security* set. Click any reply to see its sources (document + page), confidentiality decision and handoff.
3. **Test the learning loop.** Ask something the school hasn't answered (e.g. "Do you have a horse-riding club?"). It appears in *Pending Knowledge*, grouped across languages. Add the verified answer → *Approve & publish* → ask again: the bot now answers on every channel.
4. **Import sample records.** *Import records* → upload `samples/sample-enquiries.xlsx` (or `.csv`). Check the mapping, the rows with errors and the duplicates, download the error report, then import. Records go only into the mock ERP.
5. **Try the website widget.** Open http://localhost:4000/widget/, chat, request a callback, then take the chat over from *Conversations* and reply as staff.
6. **Add Claude** for natural Hindi/Marathi/Hinglish replies: [docs/CLAUDE_SETUP.md](docs/CLAUDE_SETUP.md).

## Tests
```bash
cp apps/api/.env.test.example apps/api/.env.test   # point it at a separate database ending in _test
npm run test:report      # 478 API tests → reports/TEST_REPORT.md
npm run test:e2e         # browser smoke test (needs Python Playwright + Chromium), then re-run test:report
```
The suite refuses to run against a database whose name doesn't end in `_test`.

## Documents
| Guide | For |
|---|---|
| [docs/ADMIN_GUIDE.md](docs/ADMIN_GUIDE.md) | Using the dashboard, by role |
| [docs/TESTING.md](docs/TESTING.md) | Automated and manual testing, the Part 12 checklist |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Hosting, HTTPS, website embed, Meta WhatsApp, Edusprint |
| [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) | Every environment variable |
| [docs/SECURITY_CHECKLIST.md](docs/SECURITY_CHECKLIST.md) | What's enforced, and what to do before going live |
| [docs/STATUS.md](docs/STATUS.md) | Completed, incomplete, and needs real credentials |
| [docs/PENDING_CONFIRMATION.md](docs/PENDING_CONFIRMATION.md) | School details awaiting your decision |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/ERP_INTEGRATION.md](docs/ERP_INTEGRATION.md) · [docs/CLAUDE_SETUP.md](docs/CLAUDE_SETUP.md) | Technical design |

## Layout
```
apps/api/      Fastify + TypeScript server: API, conversation engine, WhatsApp module; serves /admin and /widget
  db/migrations/   0001–0009 SQL migrations (never edited once applied)
  public/          website widget: chat.html, chat.js, widget.js (embed), index.html (preview)
  src/modules/     auth · users · audit · erp · knowledge · ai · conversation · leads · analytics · settings · public · whatsapp
  tests/           vitest suites (incl. Part 12)
apps/web/      React dashboard (Vite) → apps/web/dist, served at /admin/
samples/       sample import files (fictitious data)
scripts/       test report, browser smoke test, sample-file builder
docs/ · reports/
```
