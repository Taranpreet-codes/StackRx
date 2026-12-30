# StackRx MVP: Product Requirements and Build Plan

## 1. Goal
A working **demo** for investors and doctors. A patient searches a medicine, compares prices and shows a clean card or slip at the pharmacy counter.

**Priorities:** (1) fastest path from search to card, (2) rich price comparison.

**All data is mock.** No real prices, pharmacies or card codes. Every screen shows a "DEMO" label.

## 2. Scope
**In:** medicine search (brand or generic), strength, form, quantity, price comparison by country and postal code, quantity and generic suggestions, card or slip with QR share link, pickup feedback, funnel events.

**Out:** clinical risk checks, polypharmacy, EHR, medical alerts, login, payments, real partner APIs, AI features, patient assistance, prior authorisation, reminders, reconciliation.

## 3. Worldwide design
The code is country-aware. The demo ships two countries to prove it.

| Country | Currency | Redemption type |
|---|---|---|
| US | USD | `discount_card`: BIN, PCN, Group, Member ID |
| IN | INR | `price_slip`: medicine, pharmacy, listed price, reference code |

Adding a country means adding seed data and settings, not new screens. Real launch in any country needs its own price source and legal review.

## 4. User flow
1. **Home:** country (preselected, changeable), postal code, one search box.
2. **Pick:** strength, form and quantity, prefilled with the most common choice.
3. **Results:** cheapest offer on top with a large **Get card** button. All other offers below, sorted by price, with filters for pharmacy and program. Suggestions appear as a single banner.
4. **Card:** high contrast, large text, no ads, QR code.
5. **Feedback:** "Did it work?" Yes or No, plus optional amount paid.

Target: search to card in 4 taps or fewer after typing.

## 5. Business rules
- Sort by total price, lowest first. Ties: higher success rate, then pharmacy name.
- **Quantity suggestion:** compare 3 x the 30-count price with the 90-count price at any pharmacy in the results. Show if it saves at least 5%. Add: "90 tablets may cost less than buying 30 three times. Needs a prescription for this quantity. Ask your doctor." (or "capsules" for capsules).
- **Generic suggestion:** only for the same ingredient, strength and form. Add: "Ask your doctor or pharmacist whether you can switch."
- **Badge:** fewer than 5 reports shows "Not enough reports". Otherwise success rate = successful / all reports.
- Sample reports seeded for the demo are labelled "Sample data" and stored with `is_sample = true`.
- US card script: "Please run this discount card instead of my insurance."
- IN slip script: "Please confirm the price for this medicine."
- US demo codes: BIN `000000`, PCN `DEMO`, Group `DEMO`, Member ID `DEMO-XXXXXX`, with "Not valid at pharmacies".
- Money is stored as integers in minor units (cents, paise).

## 6. Architecture
```
Phone browser (Next.js PWA) -> FastAPI -> PostgreSQL
                                  |
                         PriceProvider interface
                           -> MockProvider (v1)
                           -> real partners (later)
```
Redis is left out of v1. Partners may restrict storing or mixing their prices, so each provider must be checked before it is added.

```
stackrx/
  docker-compose.yml
  .env.example
  README.md
  PRD.md
  backend/
    Dockerfile
    requirements.txt
    alembic/
    app/
      main.py  config.py  db.py  models.py  schemas.py
      routers/    drugs.py  quotes.py  cards.py  feedback.py  events.py
      services/   pricing.py  optimizer.py  confidence.py
      providers/  base.py  mock.py
      seed/       seed.py  data/
    tests/
  frontend/
    Dockerfile
    package.json
    public/     manifest.json  icons/
    app/        page.tsx  results/page.tsx  c/[id]/page.tsx  admin/page.tsx
    components/ SearchBox  DrugOptions  OfferList  SavingsBanner  PharmacyCard  FeedbackForm
    lib/        api.ts  session.ts
```

## 7. Database schema
```sql
CREATE TABLE countries (
  code CHAR(2) PRIMARY KEY,
  currency CHAR(3) NOT NULL,
  redemption_type TEXT NOT NULL CHECK (redemption_type IN ('discount_card','price_slip'))
);
CREATE TABLE ingredients (id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE products (
  id SERIAL PRIMARY KEY,
  ingredient_id INT NOT NULL REFERENCES ingredients(id),
  country_code CHAR(2) NOT NULL REFERENCES countries(code),
  name TEXT NOT NULL,
  is_generic BOOLEAN NOT NULL,
  strength TEXT NOT NULL,
  form TEXT NOT NULL CHECK (form IN ('tablet','capsule'))
);
CREATE TABLE pharmacies (
  id SERIAL PRIMARY KEY,
  country_code CHAR(2) NOT NULL REFERENCES countries(code),
  name TEXT NOT NULL, address TEXT NOT NULL, postal_code TEXT NOT NULL
);
CREATE TABLE programs (
  id SERIAL PRIMARY KEY,
  country_code CHAR(2) NOT NULL REFERENCES countries(code),
  name TEXT NOT NULL,
  bin TEXT, pcn TEXT, group_code TEXT
);
CREATE TABLE prices (
  id SERIAL PRIMARY KEY,
  product_id INT NOT NULL REFERENCES products(id),
  pharmacy_id INT NOT NULL REFERENCES pharmacies(id),
  program_id INT NOT NULL REFERENCES programs(id),
  quantity INT NOT NULL CHECK (quantity > 0),
  amount_minor INT NOT NULL CHECK (amount_minor > 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (product_id, pharmacy_id, program_id, quantity)
);
CREATE TABLE cards (
  id UUID PRIMARY KEY,
  price_id INT NOT NULL REFERENCES prices(id),
  quoted_amount_minor INT NOT NULL,
  member_code TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE feedback (
  id SERIAL PRIMARY KEY,
  card_id UUID REFERENCES cards(id),
  price_id INT NOT NULL REFERENCES prices(id),
  worked BOOLEAN NOT NULL,
  paid_minor INT CHECK (paid_minor >= 0),
  is_sample BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (card_id)
);
CREATE TABLE events (
  id BIGSERIAL PRIMARY KEY,
  session_id UUID NOT NULL,
  name TEXT NOT NULL CHECK (name IN ('search','price_found','card_view','pickup_confirm')),
  country_code CHAR(2),
  card_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```
Store no names, phone numbers or other personal details.

## 8. API contracts
Base path `/api/v1`. Errors use `{"error": {"code": "...", "message": "..."}}` with 404 or 422. The browser sends `X-Session-Id`.

**GET `/drugs?country=US&q=lipi`**
```json
{"results":[{"ingredient_id":1,"ingredient":"atorvastatin","matched_name":"Lipitor",
  "options":[{"product_id":11,"name":"Lipitor","is_generic":false,"strength":"20 mg","form":"tablet","quantities":[30,90]}]}]}
```

**GET `/quotes?product_id=11&quantity=30&postal_code=10001`**
```json
{"currency":"USD",
 "offers":[{"price_id":501,"pharmacy":"Demo Pharmacy A","program":"StackRx Direct (demo)",
   "amount_minor":1240,"confidence":{"reports":3,"success_rate":null,"is_sample":true}}],
 "suggestions":[{"type":"generic","product_id":12,"quantity":30,"savings_minor":900,
   "message":"Generic atorvastatin may cost less. Ask your doctor or pharmacist."}]}
```
No offers returns `200` with an empty list.

**POST `/cards`** with `{"price_id":501}` returns `201 {"card_id":"<uuid>"}`

**GET `/cards/{card_id}`**
```json
{"type":"discount_card","medicine":"Lipitor 20 mg tablet","quantity":30,"pharmacy":"Demo Pharmacy A",
 "amount_minor":1240,"currency":"USD","bin":"000000","pcn":"DEMO","group":"DEMO",
 "member_id":"DEMO-4F7K2Q","script":"Please run this discount card instead of my insurance.","demo":true}
```
For `price_slip`, the BIN, PCN, group and member fields are replaced by `reference_code`.

**POST `/cards/{card_id}/feedback`** with `{"worked":true,"paid_minor":1250}` returns `201`. A second submission returns `409`.

**POST `/events`** with `{"name":"card_view","card_id":"<uuid>"}` returns `202`.

**GET `/analytics/funnel`** returns unique sessions per step.

The server records `search` (on quote request) and `price_found` (when offers exist). `pickup_confirm` is recorded when feedback has `worked = true`. The browser sends only `card_view`.

## 9. Seed data
- 20 common generic medicines, each with one brand name per country.
- 5 fictional pharmacies per country, 2 or 3 fictional programs per country.
- Prices for quantities 30 and 90, generated with a fixed random seed.
- Demo postal codes: US `10001`, IN `144001`. Other codes show "No demo data for this area yet".

## 10. Build steps
Finish and test each step before starting the next.

| Step | Build | Done when |
|---|---|---|
| 1 | Docker Compose, FastAPI and Next.js skeletons | `docker compose up` shows a home page and `/health` returns OK |
| 2 | Models, migrations, seed | Seed runs twice without duplicates |
| 3 | Search and quotes APIs, MockProvider | Tests pass for brand search, generic search, sorting, empty result |
| 4 | Suggestions and badge logic | Tests cover the 5% and 5-report limits |
| 5 | Home and results screens | Works on a 360 px wide screen for US and IN |
| 6 | Card and slip screen with QR | Link opens on a second phone |
| 7 | Feedback, events, funnel page | One full journey adds 1 to each funnel step |
| 8 | PWA manifest, accessibility, README | Installable, strong contrast, README steps work from a clean copy |

To test the QR link on a second phone, set the app's base URL to the computer's local network address, not `localhost`.

## 11. Demo script (3 minutes)
1. Search a brand name in the US and show the generic suggestion.
2. Change to 90 tablets and show the comparison.
3. Open the card and scan the QR with another phone.
4. Submit feedback and show the funnel.
5. Switch to India and repeat the search.
