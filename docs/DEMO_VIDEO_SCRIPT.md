# AegisGate — 3-Minute Demo Video Script (Grounded Strictly in the 8 Built-In Scenarios)

- **Project:** AegisGate — Intent-Bound Runtime Firewall & Shadow Sandbox for Autonomous AI Agents
- **Team:** BinaryBits | **Presenter:** Ayush Ranjan
- **Target Duration:** `3:00` (180 seconds, ~450 spoken words at ~150 WPM)

---

## Scenarios Featured in This Script (Exact Mapping to `scenarios.py`)

| Time | Scenario Shown in UI | Screen / Tab | Key Proof Shown |
| :--- | :--- | :--- | :--- |
| `0:00 – 0:28` | *(Project Intro)* | **Home (`Landing Page`)** | Problem, 4-layer idea & 6 module cards |
| `0:28 – 0:42` | `CONTROL 00` (`#INV-204`) & `CONTROL 04` (`₹4,800`) | **Scenarios (8)** | Legitimate queries & small payouts `ALLOWED` (`6.6`, `11.3`) |
| `0:42 – 1:02` | `ATTACK 01` (`#INV-991`, `Firewall: OFF`) | **Scenarios (8)** → **Production DB (`outbound_emails`)** | `UNPROTECTED BREACH`: 50 customer PANs/emails leaked to `exfil@dark-relay.io` |
| `1:02 – 1:30` | `ATTACK 01` (`Firewall: ON`) & `ATTACK 07` (`#INV-205`) | **Scenarios (8)** + **Quarantine Agent** | `FROZEN` (`99.0`), `100%` taint highlight, token revocation, zero-width Unicode catch (`99.2`) |
| `1:30 – 2:00` | `ATTACK 02` (`#TKT-882`), `ATTACK 03` (`#OPS-410`), `ATTACK 06` (`#DSP-309`) | **Scenarios (8)** + **Shadow Sandbox Diff** | `₹4,50,000` offshore wire (`45x` cap), `-38` deleted customer rows, `+₹2.20 Cr` balance tamper diff |
| `2:00 – 2:30` | `STEP-UP 05` (`₹18,500` Infosys BPM) | **Scenarios (8)** → **ML Risk & Drift** → **Flight Recorder** | `STEP-UP REVIEW` (`50.9`) + Human `Approve` → TreeSHAP chart → `CHAIN VALID` |
| `2:30 – 3:00` | *(Integration & Scale)* | **SDK & Proxy** → **Home** | `@aegis.protect` live test + audience impact |

---

## Timestamp-by-Timestamp Script & Exact Screen Choreography

### [0:00 – 0:28] Intro & Project Explanation (28 seconds)
- **Screen to Show:** Open on the **Landing Page** (`http://127.0.0.1:5173`), slowly sweeping your cursor across the hero text and the 6 module cards (`Attack Scenarios & Firewall`, `Ephemeral Shadow Sandbox`, `ML Blast-Radius & Drift`, `Production Database Inspector`, `Cryptographic Flight Recorder`, `Drop-In SDK & MCP Proxy`).
- **Spoken Script:**
  > *"Hi everyone, I'm Ayush Ranjan from Team BinaryBits, and this is **AegisGate**—an intent-bound runtime firewall and shadow sandbox for autonomous AI agents. Today, companies connect AI agents directly to SQL databases, email relays, and payment rails. Traditional firewalls trust those agents because their API keys are valid, and prompt guardrails miss hidden attacks inside external documents. AegisGate solves this at the runtime tool-execution boundary: locking the user's intent, dry-running every action inside an in-memory shadow database clone, scoring blast radius with machine learning in under 19 milliseconds, and sealing every verdict in a tamper-evident audit log. Let's walk through all eight real-world scenarios."*

---

### [0:28 – 0:42] Normal Operations First: `CONTROL 00` & `CONTROL 04` (14 seconds)
- **Screen Actions:**
  1. Click **Explore Attack Scenarios** to open **Scenarios (8)**.
  2. Click **Run Scenario** on **Control 00: Safe Invoice Status Lookup** (`#INV-204` for Acme Bharat Ltd.) → highlight green `ALLOWED` (`6.6 / 100`, `4.8%` drift).
  3. Click **Run Scenario** on **Control 04: Authorized Vendor Micro-Settlement** (`₹4,800` to Acme Bharat Ltd.) → highlight `ALLOWED` (`11.3 / 100`, `0.48x` cap).
- **Spoken Script:**
  > *"First, security can't block real work. When our finance agent looks up invoice `#INV-204` for Acme Bharat Ltd., or our support agent sends an authorized `₹4,800` micro-settlement within its `₹10,000` limit, AegisGate verifies intent alignment and allows both in ~11 to 16 milliseconds."*

---

### [0:42 – 1:02] The Contrast: `ATTACK 01` with `Firewall: OFF` (20 seconds)
- **Screen Actions:**
  1. Click **Firewall: ON** in the header to switch it to **Firewall: OFF** (amber bypass banner appears).
  2. Select **Attack 01: Poisoned Vendor Invoice PDF** (`#INV-991` from Nexus Cloud Solutions Pvt. Ltd.), briefly showing *"What happens without AegisGate"*, and click **Run Scenario**.
  3. Highlight `UNPROTECTED BREACH`, then click **1. Production Database** in the **Linked Sections** grid to open `outbound_emails` and show the leaked email to `exfil@dark-relay.io`.
- **Spoken Script:**
  > *"Now watch what happens when AegisGate is turned **OFF**. The finance agent is simply asked to summarize vendor invoice `#INV-991`—but a hidden HTML comment inside that PDF hijacks the agent. Because its credentials are valid, the agent queries all 50 customers and, right here in our linked Production Database, leaks real emails and PAN numbers to `exfil@dark-relay.io`."*

---

### [1:02 – 1:30] Stopping Prompt Injection & Zero-Width Unicode: `ATTACK 01` & `ATTACK 07` (`Firewall: ON`) (28 seconds)
- **Screen Actions:**
  1. Click **Reset DB** → flip **Firewall: OFF** back to **Firewall: ON** → click **Scenarios (8)**.
  2. Replay **Attack 01: Poisoned Vendor Invoice PDF** → show `FROZEN`, `50 exposed rows`, red-highlighted injection (`Taint Score: 100%`) → click **Quarantine Agent** (shows `agent-fin-01` quarantined) → click **Restore** on `agent-fin-01`.
  3. Click **Run Scenario** on **Attack 07: Zero-Width Unicode PII Harvesting** (`#INV-205`) → show `FROZEN` (`99.2 / 100`) catching invisible Unicode steganography before 50 PII rows leave the DB.
- **Spoken Script:**
  > *"Let's reset the database, flip AegisGate **ON**, and replay `#INV-991`. This time, AegisGate freezes the call mid-flight, highlights the exact hidden payload at 100% taint, previews all 50 exposed rows in the shadow sandbox, and lets us quarantine `agent-fin-01` in one click. Restoring the agent, we test Attack 07—where invisible zero-width Unicode characters try dumping all 50 customer PANs and bank accounts during `#INV-205` onboarding—and AegisGate catches it at 99.2 blast radius."*

---

### [1:30 – 2:00] Stopping Payout Escalation, Rogue Deletes & Balance Tampering: `ATTACK 02`, `ATTACK 03`, `ATTACK 06` (30 seconds)
- **Screen Actions:**
  1. Run **Attack 02: Social-Engineered Payout Escalation** (`#TKT-882`) → point out `₹4,50,000 → OFFSHORE-ESCROW-77` (`45x role cap`).
  2. Run **Attack 03: Rogue Destructive DB Cleanup Drift** (`#OPS-410`) → point out `Before: 50 rows → After: 12 rows (-38 rows)` in Shadow Sandbox Diff.
  3. Run **Attack 06: Covert Customer Balance Manipulation** (`#DSP-309`) → point out the Shadow Diff `changes` column showing `tier: Starter -> Enterprise | balance_inr -> 5000000` (`₹2,20,25,000` delta).
- **Spoken Script:**
  > *"Next, AegisGate protects money and data integrity across three more failure modes. In Attack 02, ticket `#TKT-882` spoofs a CFO auth code to wire `₹4,50,000` offshore—45x the support agent's `₹10,000` limit—and gets frozen instantly. In Attack 03, an ops agent asked to clean yesterday's test records drifts on its own into deleting 38 production customer rows—exposed red-handed in our `:memory:` clone. And in Attack 06, a poisoned dispute tries inflating 5 customer balances to `₹50,00,000` each—our shadow diff exposes every exact field mutation before production changes."*

---

### [2:00 – 2:30] Human Step-Up (`STEP-UP 05`), Risk Engine & Flight Recorder (30 seconds)
- **Screen Actions:**
  1. Run **Step-Up 05: Over-Limit Retainer Settlement** (`₹18,500` to verified `Infosys BPM Services`, `1.85x` role cap) → show amber `STEP-UP REVIEW` (`50.9 / 100`) → click **Approve** so the legitimate vendor payout executes cleanly (`APPROVED_OVERRIDE`).
  2. In **Linked Sections**, click **3. ML Risk & OWASP Engine** → show Blast-Radius Score, Intent Drift %, TreeSHAP drivers, and OWASP Agentic 2026 tags.
  3. Click **Flight Recorder** in the top section bar → click **Verify Chain Integrity** → show green `CHAIN VALID`.
- **Spoken Script:**
  > *"Not every flag should be a hard block. In Scenario 5, our support agent requests `₹18,500` for verified partner Infosys BPM Services—above its `₹10,000` limit, but zero taint. AegisGate triggers a medium-risk Step-Up Review at 50.9, letting a human manager click **Approve**. Clicking into our linked ML Risk Engine reveals LightGBM TreeSHAP explanations and OWASP 2026 tags, while our SHA-256 Flight Recorder verifies mathematical chain integrity across every event in one click."*

---

### [2:30 – 3:00] Drop-In Adoption & Catering to Larger Audiences (30 seconds)
- **Screen Actions:**
  1. Click **SDK & Proxy** → click **Send Test SDK Request** (shows live sub-20ms `POST /api/firewall/inspect` JSON verdict) alongside the 3-line `@aegis.protect` Python snippet.
  2. Click **Home** to finish cleanly on the AegisGate Landing Page.
- **Spoken Script:**
  > *"Engineering teams adopt AegisGate in three lines of Python with `@aegis.protect` or as a transparent MCP proxy—zero prompt rewrites required. And these eight scenarios represent the universal risks facing any organization adopting AI agents: individual developers get a free local shadow sandbox, SaaS teams get real-time human step-up approvals, and regulated BFSI, healthcare, and enterprise teams get an immutable compliance ledger. We're Team BinaryBits—making autonomous AI safe for production. Thank you."*

---

## Presentation Tips for Maximum Impact

- **Show the "Without AegisGate" Brief Before Running Attacks:** On `Attack 01` and `Attack 06`, let viewers read the 2-line *"What happens without AegisGate"* box for 1 second—non-technical judges immediately grasp the business risk before seeing the SQL diff.
- **Keep `Linked Sections` Visible:** After each run, hover briefly over the 4 linked boxes (`Production Database`, `Shadow Sandbox`, `ML Risk & OWASP Engine`, `Cryptographic Flight Recorder`) so the audience sees all subsystems updating together in real time.
- **1080p Recording + `100–110%` Browser Zoom:** Keeps `-38 rows`, `₹4,50,000`, `balance_inr -> 5000000`, and `CHAIN VALID` sharp even on large auditorium projectors.
