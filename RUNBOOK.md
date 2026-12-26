# StackRx Runbook: Build the MVP in Phases

Use this with `PRD.md`. `PRD.md` says **what** to build. This file says **how and in what order**. If the two differ, **this file wins**.

## Part A. Before you start (you do this)
1. Install **Docker Desktop** and start it.
2. Install **Git**.
3. Install **Antigravity** and sign in.
4. Make an empty folder named `stackrx`.
5. Put `PRD.md` and `RUNBOOK.md` in it.
6. Open the folder in Antigravity.

## Part B. Master prompt (paste once, at the start)
```
You are building StackRx. Read PRD.md and RUNBOOK.md completely before doing anything.

Rules:
1. Build one phase at a time, in order. Never start the next phase until I reply "APPROVED".
2. Build only what the two files describe. No extra features.
3. If something is missing or unclear, ask me. Do not guess.
4. Mock data only. No real drug prices, pharmacy names, card codes or partner APIs.
5. Never delete or weaken a test to make it pass.
6. Never commit secrets. Keep .env out of Git.
7. At the end of each phase: run all tests, then report (a) what you built,
   (b) test results, (c) how I can check it, (d) anything not working.
8. After I approve, make a Git commit named "phase N: <title>".

Reply with a short summary of the project and any questions. Do not write code yet.
```

## Part C. Fixed decisions
**Versions:** Python 3.13, Node.js 24, PostgreSQL 17. Use current stable FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, pytest, Next.js (App Router), TypeScript and Tailwind CSS. Pin exact versions.

**Ports:** frontend 3000, backend 8000, database 5432.

**Environment variables (`.env.example`):**
```
POSTGRES_USER=stackrx
POSTGRES_PASSWORD=change_me
POSTGRES_DB=stackrx
DATABASE_URL=postgresql+psycopg://stackrx:change_me@db:5432/stackrx
API_INTERNAL_URL=http://backend:8000
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

**Networking:** the browser calls only `/api/v1/...` on port 3000. Next.js forwards these requests to the backend.

**Session ID:** a random UUID kept in browser storage and sent as `X-Session-Id`. Use a UUID library that also works over plain HTTP.

**Additions to the PRD:**
- `GET /api/v1/countries` returns code, currency, redemption type and demo postal code.
- `GET /health` returns `{"status":"ok"}`.
- Unique constraints, so seeding can run twice: products (country, name, strength, form), pharmacies (country, name), programs (country, name).

**Exact business rules:**
- Offers match country, product, quantity and exact postal code.
- Quantity suggestion: only when 30 is selected. `S30` and `S90` are the cheapest 30 and 90 prices. `savings = 3 × S30 − S90`. Show if `savings ≥ 5% of 3 × S30`.
- Generic suggestion: only when a brand is selected. Same ingredient, strength, form, country, quantity and postal code. Show if the cheapest generic price is lower than the cheapest brand price.
- Badge: counts all feedback for that price, including sample rows. Fewer than 5 gives `success_rate: null`. `is_sample` is true if any counted row is sample data.
- Feedback takes `price_id` from the card. One response per card.
- A card keeps the price shown when it was created.
- Funnel: count unique sessions for each event.

## Part D. Phases

### Phase 1: Foundation
**Build:** folder structure from PRD section 6, Dockerfiles, `docker-compose.yml` with `db`, `backend` and `frontend`, database health check, `.env.example`, `.gitignore`, `/health`, placeholder home page, request forwarding.

**Done when:** `docker compose up --build` starts all three services without errors.

**You check:** open `http://localhost:3000` and `http://localhost:8000/health`.

### Phase 2: Database and sample data
**Build:** models and first migration from PRD section 7 plus the additions above; seed script for PRD section 9. Migration and seed run automatically at startup.

Sample data must include: at least one brand where the generic is cheaper, at least one product where 90 saves 5% or more, one offer with 0 reports and one with 5 or more.

**Tests:** seeding twice gives the same row counts.

**You check:** restart the app. It starts cleanly again.

### Phase 3: Search and price comparison APIs
**Build:** `/countries`, `/drugs`, `/quotes`, `PriceProvider` interface, `MockProvider`. Search needs 2 or more characters, ignores letter case and returns up to 10 results. Record `search` and `price_found`.

**Tests:** brand search, generic search, unknown name, sort order and ties, unknown postal code, invalid quantity.

**You check:** open `http://localhost:8000/docs` and try a search for `lipi` in US.

### Phase 4: Savings suggestions and trust badge
**Build:** `optimizer.py` and `confidence.py` using the exact rules above.

**Tests:** savings just below, at and above 5%; 4 reports and 5 reports; generic never suggested for a different strength or form.

**You check:** ask Antigravity to show one example of each suggestion.

### Phase 5: Search and results screens
**Build:** home, medicine options and results screens (PRD section 4), with loading, empty and error states, and a visible "DEMO" label. Default country is US, with its demo postal code filled in.

**Done when:** works at 360 px width; search to card takes 4 taps or fewer after typing. The **Get card** button may be inactive until Phase 6.

**You check:** search in US and India on a narrow browser window.

### Phase 6: Pharmacy card and price slip
**Build:** `POST /cards`, `GET /cards/{id}`, the `/c/[id]` page and QR code using `NEXT_PUBLIC_APP_URL`. Record `card_view` once per session and card.

**Tests:** both redemption types, unknown card ID, and India responses contain no BIN or PCN.

**You check:** to scan with a phone, connect phone and computer to the same Wi-Fi, set `NEXT_PUBLIC_APP_URL` to `http://<computer IP>:3000`, restart, make a card and scan it.

### Phase 7: Feedback and funnel
**Build:** feedback API and form, events API, funnel API and `/admin` page. The admin page has no login and is for the local demo only.

**Tests:** success, failure, second submission returns 409, negative amount rejected. `pickup_confirm` is recorded only when `worked` is true.

**You check:** complete one journey. Each funnel step goes up by 1.

### Phase 8: Polish and handover
**Build:** web app manifest and icons, keyboard and screen reader labels, strong contrast, friendly errors, `README.md` with start, stop, reset and test commands.

**Done when:** all tests pass and the app starts from a fresh copy using only the README. Check installability on `localhost`; installing on a phone needs HTTPS hosting.

**You check:** run the demo script in PRD section 11 twice without errors.

## Part E. Prompts to reuse
**Start a phase:**
```
Start Phase N from RUNBOOK.md. First list the files you will create or change, then build.
```
**Approve:**
```
APPROVED. Commit Phase N and wait.
```
**Fix an error:**
```
This failed in Phase N.
What I did: <steps>
What I expected: <result>
What happened: <full error message or screenshot>
Find the cause, explain it in simple words, fix only that, and run all tests again.
```
**New chat or lost context:**
```
Read PRD.md, RUNBOOK.md, README.md and the Git log. Tell me which phase we are in
and what is left. Do not change anything yet.
```

## Part F. Common problems
| Problem | What to try |
|---|---|
| Docker command fails | Check Docker Desktop is running |
| Port already in use | Close the other program using that port |
| Database password error after editing `.env` | Run `docker compose down -v`, then start again. This erases local data |
| Phone cannot open the link | Same Wi-Fi, use the computer's IP, allow port 3000 in the firewall |

## Part G. Before showing anyone
- [ ] All tests pass
- [ ] "DEMO" is visible on every screen
- [ ] No real pharmacy names or card codes
- [ ] Demo works for US and India
- [ ] You can say clearly that prices are samples

**Not ready for real patients.** That needs real price partners, legal and privacy review, secure hosting and admin login.
