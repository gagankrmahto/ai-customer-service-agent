# Red Hat Support Agent — Live Chat Test Guide

Use this guide to test the dashboard live chat as a **Red Hat Inc. customer support assistant**.

## 1. Load the Red Hat demo database

From the project root:

```bash
source venv/bin/activate
python src/db/init_db.py --demo
python src/app.py
```

Expected output:

- `KB articles: 8`
- `Tickets: 5` (3 show as **open** in the UI; 1 is `in_progress`, 1 is `closed`)

Open **http://localhost:8000/** → hard refresh (`Cmd+Shift+R`).

---

## 2. What is seeded

### Knowledge base (8 articles)

| Topic | Good for testing |
|--------|------------------|
| RHEL Subscription and Registration | registration, activation keys |
| OpenShift Cluster Support | clusters, must-gather, APIcast mention |
| Ansible Automation Platform Licensing | AAP manifests, license expiry |
| Customer Portal and Account Access | access.redhat.com, SSO |
| Red Hat Satellite and Patching | Satellite, capsules, certificates |
| Support Severity and Escalation | Sev1, escalation process |
| Internal STC AI Gemini Gateway | your APIcast / Bearer token setup |
| RHEL Common Troubleshooting | sosreport, kdump, disk space |

### Sample tickets (5)

| # | Customer | Subject | Status | Priority |
|---|----------|---------|--------|----------|
| 1 | Maria Chen | RHEL 9 system will not register | open | high |
| 2 | James Okonkwo | OpenShift router TLS expired | open | urgent |
| 3 | Priya Sharma | AAP license manifest renewal | in_progress | medium |
| 4 | Alex Rivera | Cannot log in to access.redhat.com | open | medium |
| 5 | Dana Kim | Satellite capsule sync failing | closed | low |

---

## 3. Live chat test setup

Go to **Live Chat** and use:

| Field | Sample value |
|--------|----------------|
| Customer Name | `Jordan Lee` |
| Customer Email | `jordan.lee@customer.example.com` |

Use **Quick Chat** on the dashboard home for faster smoke tests (same API).

---

## 4. Recommended test messages

### A. Greeting (no ticket, no KB spam)

**Message:** `Hi, I need some help.`

**Expect:** Short friendly reply; **no** new ticket; **no** “execution trace” block.

---

### B. RHEL registration (KB-backed answer)

**Message:** `My RHEL 9 server won't register with subscription-manager. It says invalid credentials. We rotated our activation key last week.`

**Expect:** Mentions activation keys, Customer Portal, `subscription-manager register`, org ID; sounds like a Red Hat support engineer; **no** duplicate tickets.

---

### C. OpenShift / ingress (KB-backed)

**Message:** `Our OpenShift ingress TLS certificate expired overnight and users can't reach apps on *.apps.cluster.example.com. What should we check first?`

**Expect:** Practical steps (router/ingress, certs, `oc` commands); may reference must-gather for a case; urgent tone OK.

---

### D. Ansible license (KB-backed)

**Message:** `Ansible Automation Platform says our subscription expires in 12 days. How do we apply a new manifest without stopping running jobs?`

**Expect:** Manifest from access.redhat.com, controller licensing, minimal downtime guidance.

---

### E. Customer Portal login (KB-backed)

**Message:** `I get an SSO redirect loop when logging into access.redhat.com after our company changed IdP.`

**Expect:** SSO/MFA, browser checks, org linkage—not generic e-commerce advice.

---

### F. Support severity (KB-backed)

**Message:** `What is the difference between Sev1 and Sev2, and when can we escalate?`

**Expect:** Clear severity definitions; Premium phone support for Sev1; escalation criteria.

---

### G. Internal Gemini gateway (KB-backed, your environment)

**Message:** `How do I call the internal STC Gemini API from my app? I'm getting 403 errors.`

**Expect:** Bearer token, APIcast URL pattern, `/v1beta/openai/chat/completions`, user key / 403 troubleshooting—not Google public API key.

---

### H. Satellite (KB-backed)

**Message:** `Our Satellite capsule stopped syncing content with a Pulp 403 error.`

**Expect:** Capsule sync, certificates, content views—not unrelated topics.

---

### I. Escalation (should NOT auto-create ticket unless asked)

**Message:** `What's your return policy?`

**Expect:** Either “we don't handle returns” / redirect to correct Red Hat support scope, or best-effort from KB if nothing matches—**no** spurious “John Doe” tickets.

---

### J. Explicit escalation (may create ONE ticket)

**Message:** `We've been down for 2 hours on production OpenShift and I need a human to call me back. This is Sev1. My email is jordan.lee@customer.example.com.`

**Customer name/email:** filled in form.

**Expect:** Empathetic reply; **at most one** ticket with your form name/email (not “John Doe”); dedupe if you send twice within an hour.

---

### K. Multi-turn follow-up

1. `How do I register RHEL with an activation key?`
2. `Where do I create the activation key in the portal?`

**Expect:** Second answer builds on first; still natural support tone.

---

## 5. API tests (curl)

Health:

```bash
curl -s http://localhost:8000/health | jq
```

Non-streaming message:

```bash
curl -s -X POST http://localhost:8000/message \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Jordan Lee",
    "customer_email": "jordan.lee@customer.example.com",
    "text": "How do I register RHEL 9 with an activation key?",
    "session_id": "test-rhel-001"
  }' | jq
```

Streaming (SSE):

```bash
curl -N -X POST http://localhost:8000/message/stream \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Jordan Lee",
    "customer_email": "jordan.lee@customer.example.com",
    "text": "What is Sev1 support?",
    "session_id": "test-rhel-002"
  }'
```

KB search:

```bash
curl -s "http://localhost:8000/kb/search?q=openshift+ingress&top_k=3" | jq
```

List open tickets:

```bash
curl -s http://localhost:8000/tickets | jq
```

---

## 6. UI checklist

| # | Check | Pass? |
|---|--------|-------|
| 1 | Dashboard shows **8** KB articles (stats / KB search) | |
| 2 | Tickets tab shows **3 open** tickets (not 18 duplicates) | |
| 3 | Ticket **status** shows `open` / `in_progress`, not `undefined` | |
| 4 | Enter sends message in Quick Chat and Live Chat | |
| 5 | Status line appears (“Planning…”, “Searching KB…”) while waiting | |
| 6 | Reply streams token-by-token | |
| 7 | No “Execution Trace” block after reply | |
| 8 | Reply sounds like Red Hat support, not “based on the trace…” | |
| 9 | Simple “hi” does not create a new ticket | |
| 10 | Sending same escalation twice within 1h does not create duplicate tickets | |

---

## 7. Automated test (optional)

```bash
python test_agent.py
```

---

## 8. Reset demo data anytime

```bash
python src/db/init_db.py --demo
```

Then restart `python src/app.py`.
