# Corpus public sources

Every chunk in `corpus_chunks` is paraphrased or summarised from a **public-domain source** listed below. Each chunk carries a `url` field linking back to the source.

> **Do not** add chunks sourced from internal Unlimit / SmartVista / proprietary vendor PDFs. Those are protected; the public repo cannot ship them. The `private_corpus/` directory is for local-only ingestion.

## Approved sources

### Visa

- **Visa Core Rules and Visa Product and Service Rules** — public PDF
  https://corporate.visa.com/content/dam/VCOM/download/about-visa/visa-rules-public.pdf
- **Visa Chargeback Management Guidelines** — public summaries on `usa.visa.com`
- **Visa Dispute Resolution / VCR (Visa Claims Resolution)** — public reference
  https://usa.visa.com/dam/VCOM/global/support-legal/documents/dispute-resolution-quick-reference.pdf

### Mastercard

- **Mastercard Rules** (M-A-001) — public PDF
  https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/mastercard-rules.pdf
- **Mastercard Chargeback Guide** — public reference document

### UK statute and regulation

- **Consumer Credit Act 1974, Section 75** — verbatim from `legislation.gov.uk`
  https://www.legislation.gov.uk/ukpga/1974/39/section/75
- **Payment Services Regulations 2017** — `legislation.gov.uk`
  https://www.legislation.gov.uk/uksi/2017/752
- **Financial Services and Markets Act 2000** (as amended) — relevant excerpts
  https://www.legislation.gov.uk/ukpga/2000/8

### PSR — APP fraud Mandatory Reimbursement Scheme

- **PSR Specific Direction 20** — Reimbursement requirement
  https://www.psr.org.uk/publications/policy-statements/ps24-7-fighting-authorised-push-payment-fraud/
- **Pay.UK Faster Payments Reimbursement Rules** — operational rules
  https://www.wearepay.uk/what-we-do/payment-systems/faster-payments-reimbursement/

### FCA / FOS

- **FCA Handbook** (DISP for complaints; CONC for consumer credit) — public
  https://www.handbook.fca.org.uk
- **FCA Finalised Guidance FG21/1** — fair treatment of vulnerable customers (public)
  https://www.fca.org.uk/publications/finalised-guidance/guidance-firms-fair-treatment-vulnerable-customers
- **Financial Ombudsman Service** — process and decisions (public guidance)
  https://www.financial-ombudsman.org.uk

### UK government-backed consumer guidance

These bodies publish authoritative summaries of statute and scheme rules, written for consumers. Cite them when paraphrasing for plain-English readability.

- **MoneyHelper** (Money and Pensions Service — UK statutory body, public)
  https://www.moneyhelper.org.uk
- **Citizens Advice** (registered charity, public guidance)
  https://www.citizensadvice.org.uk

### Voluntary / industry

- **Pay.UK CRM Code (Contingent Reimbursement Model)** — predecessor voluntary scheme
  https://www.wearepay.uk/what-we-do/payment-systems/faster-payments/the-crm-code/

## Chunk format

Every chunk in `scripts/seed_corpus.py` follows this shape:

```python
{
  "route": "visa" | "mc" | "s75" | "mrs" | "fos" | "common",
  "title": "<short human-readable label>",
  "section_ref": "<authoritative cross-reference>",  # e.g. "Visa Core Rules ID#0026440"
  "url": "<public source URL>",
  "text": "<paraphrased or verbatim public-domain text — keep under 500 words>",
  "tags": ["<topic>", "<topic>"]
}
```

## Coverage targets

| Route | Min chunks | Topics to cover |
|---|---|---|
| `visa` | 10 | Reason codes 10.4, 12.1, 13.1, 13.2, 13.3, 13.4, 13.5; deadlines; compelling evidence; second presentment |
| `mc` | 8 | Reason codes 4853, 4855, 4859, 4860; chargeback cycle; second presentment; arbitration |
| `s75` | 6 | Verbatim s75; £100–£30k bracket; joint-and-several; debit/credit distinction; associated transactions; how to invoke |
| `mrs` | 8 | Direction 20 eligibility; £415,000 cap; £100 excess; gross negligence test; vulnerable carve-out; 5-day rule; sending vs receiving bank split; FOS escalation |
| `fos` | 4 | Process; jurisdiction; £430k award limit; binding nature; 6-month rule |
| `common` | 4 | Evidence to keep; how to file; what NOT to say; vulnerable consumer definition |

**Total target: 40 chunks. Acceptable minimum: 25, evenly distributed.**

## Verification rule

Before merging a chunk, verify:

1. The `url` resolves to a public source (no paywall, no login).
2. The text is paraphrased (not copy-pasted in long stretches) **OR** is verbatim from a statute or government publication (statutes are not copyrightable in the UK).
3. The `section_ref` is specific enough that a human can find the rule in the source.
