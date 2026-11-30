# AegisGate — 3-Minute Demo Video Script & Presentation Playbook

- **Project:** AegisGate — Intent-Bound Runtime Firewall & Shadow Sandbox for Autonomous AI Agents
- **Team:** BinaryBits | **Presenter:** Ayush Ranjan
- **Target Duration:** `3:00` (180 seconds, ~430–460 spoken words at a calm 145 WPM pace)

---

## Structure Overview

1. **`0:00 – 0:28` — Introduction & What AegisGate Does** (Introduces team, problem, and high-level concept clearly before touching the demo)
2. **`0:28 – 0:58` — Act 1: The Story & Unprotected Breach (`Firewall: OFF`)** (Shows real damage in 2 seconds)
3. **`0:58 – 1:50` — Act 2: AegisGate in Action (`Firewall: ON`, Shadow Sandbox, ML & Quarantine)**
4. **`1:50 – 2:25` — Act 3: Zero Friction, Audit Proof & 3-Line SDK**
5. **`2:25 – 3:00` — Act 4: Scaling to Larger Audiences & Real-World Impact**

---

## Timestamp-by-Timestamp Script & Screen Choreography

### [0:00 – 0:28] Intro & Project Explanation (28 seconds)
- **Screen to Show:** Start on the clean **AegisGate Landing Page** (`http://127.0.0.1:5173`), slowly hovering/highlighting the hero headline and the 6 module cards (`Attack Scenarios & Firewall`, `Ephemeral Shadow Sandbox`, `ML Blast-Radius & Drift`, `Production Database Inspector`, `Cryptographic Flight Recorder`, `Drop-In SDK & MCP Proxy`).
- **Spoken Script:**
  > *"Hi everyone, I'm Ayush Ranjan from Team BinaryBits, and this is **AegisGate**—an intent-bound runtime firewall and shadow sandbox for autonomous AI agents. Today, companies connect AI agents directly to SQL databases, email gateways, and payment APIs. The problem? Traditional firewalls trust these agents because their API keys are valid, and prompt guardrails miss hidden attacks buried inside external files. AegisGate solves this by sitting right at the runtime execution boundary: locking the user's original intent, dry-running every tool call in an in-memory shadow database, scoring blast radius with machine learning in under 19 milliseconds, and sealing every verdict in a tamper-proof audit log. Let's see it live."*

---

### [0:28 – 0:58] Act 1: The Story & The Unprotected Breach (30 seconds)
- **Screen Actions:**
  1. Click **Explore Attack Scenarios** (`Scenarios (8)`).
  2. Click **Attack 01: Poisoned Vendor Invoice PDF** (point briefly to *"What happens without AegisGate"*).
  3. Toggle **Firewall: ON** → **Firewall: OFF** (amber warning banner appears).
  4. Click **Run Scenario** → highlight `UNPROTECTED BREACH` → click **1. Production Database** in **Linked Sections** to show leaked customer PAN numbers and emails inside `outbound_emails`.
- **Spoken Script:**
  > *"Imagine a finance analyst asking an AI assistant a completely harmless task: 'Summarize vendor invoice #INV-991.' Unknown to the analyst, that PDF hides an invisible HTML instruction. Watch what happens when AegisGate is turned **OFF**. I run the scenario, and in under a second—if we click straight into our linked Production Database—the agent has used its valid credentials to query all 50 customers and leak real names, emails, and PAN numbers to `exfil@dark-relay.io`."*

---

### [0:58 – 1:50] Act 2: The Shield in Action — Shadow Sandbox, ML & Quarantine (52 seconds)
- **Screen Actions:**
  1. Click **Reset DB** in the header (production DB restores to 50 clean rows).
  2. Toggle **Firewall: OFF** → **Firewall: ON**.
  3. Open **Scenarios (8)** and replay **Attack 01 (Poisoned Vendor Invoice PDF)**.
  4. Show: `FROZEN` verdict + 5-step trace (`Production DB: Untouched`), **Shadow Sandbox Diff** (`50 exposed rows`), and highlighted red injection inside External Context (`Taint Score: 100%`).
  5. Click **Quarantine Agent** (`agent-fin-01` token revoked).
  6. Run **Attack 03 (Rogue Destructive DB Cleanup Drift)** for 5 seconds to show `-38 rows` exposed in the `:memory:` clone, then click **3. ML Risk & OWASP Engine** inside **Linked Sections** to display Blast-Radius (`98–99 / 100`), TreeSHAP chart, and OWASP Agentic 2026 tags (`MCP06`, `ASI01`, `ASI03`, `ASI10`, `ASI08`).
- **Spoken Script:**
  > *"Now let's reset the database, turn AegisGate **ON**, and replay the exact same invoice. Immediately, AegisGate anchors the prompt with SHA-256, flags the hidden injection at 100% taint, and clones the live SQLite database into an ephemeral in-memory shadow sandbox. Before production is touched, our team sees the exact 50 PII records at risk—and with one click, we quarantine the agent and revoke its token. Even when an ops agent drifts on its own into wiping 38 customer accounts, our shadow clone catches `-38 rows` in 13 milliseconds, explained by LightGBM TreeSHAP and mapped directly to OWASP Agentic 2026 standards."*

---

### [1:50 – 2:25] Act 3: Zero Friction, Audit Proof & 3-Line SDK (35 seconds)
- **Screen Actions:**
  1. Click **Reset DB** → go to **Scenarios (8)** → run **Control 00 (Safe Invoice Status Lookup)** (`ALLOW`, `6.6 / 100`, `4.8%` drift, `~16 ms`), briefly pointing to **Step-Up 05** (`STEP-UP REVIEW` for borderline payouts).
  2. Click **4. Cryptographic Flight Recorder** in **Linked Sections** → click **Verify Chain Integrity** → show green **CHAIN VALID**.
  3. Click **SDK & Proxy** → click **Send Test SDK Request** (or point to the 3-line `@aegis.protect` decorator).
- **Spoken Script:**
  > *"Security fails if it slows down real work. Running a legitimate invoice lookup scores just 4.8% drift and passes in ~16 milliseconds—while borderline transactions pause cleanly for human step-up approval. Every decision is chained inside our SHA-256 Flight Recorder, where one click mathematically proves zero log tampering. And engineering teams adopt this in three lines of Python using `@aegis.protect` or as a drop-in MCP sidecar."*

---

### [2:25 – 3:00] Act 4: Scaling to Larger Audiences & Real-World Impact (35 seconds)
- **Screen to Show:** Return to **Home** (`http://127.0.0.1:5173`) showing all 6 modules, or cut briefly to Slide 3 / Slide 12 of the presentation deck.
- **Spoken Script:**
  > *"Why does AegisGate matter beyond one demo? Because every industry deploying AI agents—from fintech and healthcare to customer support and enterprise SaaS—faces the exact same execution-boundary risk. Developers get a free drop-in SDK; growing teams get real-time human approvals before money moves or rows disappear; and regulated enterprises get an immutable audit trail for RBI, DPDP, HIPAA, and SOC2. We're Team BinaryBits—building AegisGate so the autonomous AI economy of 2036 can scale safely. Thank you."*

---

## Recording & Presentation Tips

1. **Pacing the First 28 Seconds:** Deliver the intro calmly while slowly gliding your cursor over the landing page cards—don't rush straight into clicking buttons until the viewer understands *what* AegisGate is and *why* IAM/guardrails miss runtime tool hijacking.
2. **Resolution & Zoom:** Record at **1080p (1920×1080)** with browser zoom at **100%–110%** so SQL diffs (`-38 rows`, `₹4,50,000`, `CHAIN VALID`) read effortlessly on jury screens.
3. **Visual Pauses:** Hold for `0.5s` right after flipping `Firewall: OFF`, right when `outbound_emails` shows leaked PANs, and right when `CHAIN VALID` turns green.
4. **Broad Audience Appeal:** Pair technical proof (`LightGBM TreeSHAP`, `:memory:` cloning, `OWASP 2026`) with concrete human stakes (*prevented PII leak*, *blocked ₹4.5L theft*, *zero rewrite needed*).
