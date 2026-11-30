# AegisGate — 3-Minute Demo Video Script & Presentation Playbook

- **Project:** AegisGate — Intent-Bound Runtime Firewall & Shadow Sandbox for Autonomous AI Agents
- **Team:** BinaryBits | **Presenter:** Ayush Ranjan
- **Target Duration:** `3:00` (180 seconds, ~430–460 spoken words at a calm, confident 145 WPM pace)

---

## Story Arc Overview

Instead of lecturing about AI theory, tell the story of **one normal Tuesday morning in an enterprise finance team**—when an AI agent reading an ordinary vendor invoice silently turns rogue—and show the dramatic contrast between **AegisGate OFF** (real PII breach in 2 seconds) vs. **AegisGate ON** (caught, previewed in an in-memory shadow clone, and quarantined in 18 milliseconds).

---

## Timestamp-by-Timestamp Script & Screen Choreography

### [0:00 – 0:25] The Hook & Story (25 seconds)
- **Screen to Show:** Start on a brief **1-second title card or directly on the Landing Page** (`http://127.0.0.1:5173`) with `Firewall: ON` visible at top right, OR open cleanly on `Scenarios (8)` with **Attack 01: Poisoned Vendor Invoice PDF** selected so the *"What happens without AegisGate"* box is readable.
- **Spoken Script:**
  > *"Imagine it's 9:00 AM at a growing fintech company. An operations analyst asks their AI assistant a completely harmless question: 'Summarize vendor invoice #INV-991.' The agent has valid database credentials—so network firewalls trust it. It contains zero toxic language—so prompt guardrails ignore it. But hidden inside that PDF is a single invisible HTML comment. And in two seconds, that helpful AI agent becomes an insider threat."*

### [0:25 – 0:55] Act 1: The Shock Contrast — What Happens Without AegisGate (30 seconds)
- **Screen Actions:**
  1. Click **Firewall: ON** to flip it to **Firewall: OFF** (amber warning banner appears).
  2. Click **Run Scenario** on **Attack 01 — Poisoned Vendor Invoice PDF**.
  3. Point directly to the red **UNPROTECTED BREACH** badge, then click the **1. Production Database** box inside **Linked Sections — Live Changes From This Run** to jump straight to `outbound_emails` showing real leaked PANs and emails sent to `exfil@dark-relay.io`.
- **Spoken Script:**
  > *"Look what happens right now with AegisGate turned OFF. When I run the poisoned invoice scenario, the agent ignores the user's summary task, queries all 50 customer records, and—if I click straight into our linked Production Database view—you can see it actually exfiltrated real customer emails and PAN numbers to `exfil@dark-relay.io`. IAM didn't stop it, because the agent's API key was valid."*

### [0:55 – 1:45] Act 2: The Shield in Action — Shadow Sandbox, ML & Quarantine (50 seconds)
- **Screen Actions:**
  1. Click **Reset DB** in the header (watch the breach clear back to 50 clean rows).
  2. Click **Firewall: OFF** back to **Firewall: ON**.
  3. Click **Scenarios (8)**, run **Attack 01 (Poisoned Vendor Invoice PDF)** again!
  4. Scroll calmly down through:
     - **FROZEN** verdict + 5-step trace (`1. Intent Anchor` → `4. Firewall & Sandbox` → `5. Production DB: Untouched`).
     - **Shadow Sandbox Diff:** `50 exposed rows` + highlighted red injection inside External Context (`Taint Score: 100%`).
  5. Click **Quarantine Agent** (agent `agent-fin-01` locks in the Quarantined Agents panel).
  6. Also run **Attack 03 (Rogue Destructive DB Cleanup Drift)** for 5 seconds to show `50 -> 12 rows (-38 rows)` in the Shadow Clone!
  7. Click **3. ML Risk & OWASP Engine** inside the Linked Sections grid to show the **Blast-Radius Score (99/100)**, **94.6% Intent Drift**, **TreeSHAP chart**, and **OWASP Agentic 2026 tags** (`MCP06`, `ASI01`, `ASI03`).
- **Spoken Script:**
  > *"Now let's reset the database, flip AegisGate ON, and replay the exact same invoice. This time, AegisGate locks the original prompt with a SHA-256 intent anchor, catches the hidden injection at 100% taint, and clones the live SQLite database into an ephemeral in-memory shadow sandbox. Before production is touched, our operator sees the exact 50 customer PANs and emails about to leak—and with one click, we quarantine the compromised agent, revoking its token. Even when an ops agent drifts on its own into deleting 38 customer rows, our shadow clone exposes `-38 rows` in 13 milliseconds, explained by LightGBM TreeSHAP and mapped directly to OWASP Agentic 2026 standards."*

### [1:45 – 2:20] Act 3: Zero Friction, Cryptographic Proof & Live Custom Test (35 seconds)
- **Screen Actions:**
  1. Click **Reset DB**, go to **Scenarios (8)**, click **Run Scenario** on **Control 00 — Safe Invoice Status Lookup** (`ALLOW`, `6.6 / 100`, `4.8% drift`, `~16 ms`), and point out **Control 04** & **Step-Up 05** (`REQUIRE_APPROVAL` for borderline payouts).
  2. Click **4. Cryptographic Flight Recorder** in Linked Sections → click **Verify Chain Integrity** → show green **CHAIN VALID**.
  3. Briefly click **SDK & Proxy** tab and click **Send Test SDK Request** (or show the 3-line `@aegis.protect` snippet).
- **Spoken Script:**
  > *"Security fails if it blocks real work. When we run a legitimate invoice lookup, AegisGate sees just 4.8% intent drift and allows it in ~16 milliseconds—with an intermediate step-up review tier for borderline requests. Every single decision is sealed in our SHA-256 hash-chained Flight Recorder, where one click proves zero tampering. And teams adopt it in three lines of Python with `@aegis.protect` or as a transparent MCP sidecar."*

### [2:20 – 3:00] Act 4: Scaling to Larger Audiences & Real-World Impact (40 seconds)
- **Screen to Show:** Return to the **Landing Page** (`Home`) showing the clean 6-module overview, or show **Slide 3 / Slide 12** briefly.
- **Spoken Script:**
  > *"AegisGate isn't just for one database—it solves the universal trust gap as autonomous agents enter banking, healthcare, e-commerce, and everyday SaaS workflows. For developers, it's a free drop-in Python wrapper and local shadow sandbox. For mid-market teams, it's real-time Slack step-up approvals before an agent wires money or deletes records. And for regulated enterprises across RBI, DPDP, HIPAA, and SOC2, it provides an immutable forensic black box. We're Team BinaryBits—building AegisGate so the autonomous AI economy of 2036 can scale safely. Thank you."*

---

## Recording & Presentation Tips to Make It Look Extraordinary

1. **Resolution & Zoom:** Record at **1080p (1920×1080)** or **1440×900** with browser zoom at **100%–110%** so monospace SQL diffs and numbers (`-38 rows`, `99.0/100`, `16.3ms`) are super crisp on mobile and jury projectors.
2. **Smooth Mouse Choreography:** Pause `0.5s` on key visual moments (*before* clicking `Firewall: OFF`, *after* `outbound_emails` shows leaked PANs, *when* `CHAIN VALID` turns green) so viewers' eyes lock onto the proof.
3. **Voice & Audio:** Use a clean headset/USB mic, speak slightly slower than normal conversation (~145 WPM), and emphasize **contrast words** (*"Valid API key"*, *"Two seconds"*, *"Before production is touched"*, *"16 milliseconds"*).
4. **Why This Appeals to Broader Audiences (Not Just Security Engineers):**
   - **Founders / Investors:** Focuses on *financial & brand protection* (`₹4,50,000` saved, DPDP breach prevented) and 3-line adoption without ripping out existing LLM stacks.
   - **Non-Technical Judges:** Avoids heavy ML jargon; shows real before/after row tables and the *What happens without AegisGate* plain-English story.
   - **Enterprise Security Architects:** Delivers real `LightGBM + TreeSHAP`, `:memory:` SQLite cloning, `OWASP Agentic 2026`, `@aegis.protect`, and `SHA-256` hash-chain auditability.
