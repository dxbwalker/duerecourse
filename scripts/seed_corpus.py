"""Seed the corpus_chunks collection with public-domain rule chunks.

Run once after `apply_index.py`. Idempotent: drops and re-inserts on each run
so corpus edits propagate cleanly during the build.

CRITICAL: every chunk's `text` is paraphrased or summarised from the public
source named in `url`. Verify any chunk you edit. Do NOT add proprietary
content.

TARGET: 25-40 chunks, evenly spread across routes. The seed below ships
a starter set; expand to coverage targets in CORPUS_PUBLIC_SOURCES.md.
"""

from __future__ import annotations

import sys
from typing import Any

from rich.console import Console
from rich.progress import Progress

from src import db, embeddings

console = Console()

# ─────────────────────────────────────────────────────────────────────────
# Starter chunks — expand toward the targets in CORPUS_PUBLIC_SOURCES.md
# ─────────────────────────────────────────────────────────────────────────

CHUNKS: list[dict[str, Any]] = [
    # ── visa ─────────────────────────────────────────────────────────────
    {
        "route": "visa",
        "title": "Visa reason code 13.1 — Merchandise/Services Not Received",
        "section_ref": "Visa Core Rules and Visa Product and Service Rules — Dispute Category 13.1",
        "url": "https://corporate.visa.com/content/dam/VCOM/download/about-visa/visa-rules-public.pdf",
        "text": (
            "Visa dispute reason code 13.1 applies when a cardholder paid for goods or services "
            "but did not receive them by the agreed delivery date or, where no date was agreed, "
            "within a reasonable time. The cardholder must first attempt to resolve the matter "
            "with the merchant. The chargeback time limit is generally 120 calendar days from "
            "the latest of the transaction date or the expected receipt date, capped at 540 days "
            "from the transaction date. The issuer should obtain the cardholder's description, "
            "the date services were expected, and evidence of attempted resolution."
        ),
        "tags": ["chargeback", "goods_not_received", "deadline_120d"],
    },
    {
        "route": "visa",
        "title": "Visa reason code 13.3 — Not as Described or Defective Merchandise/Services",
        "section_ref": "Visa Core Rules — Dispute Category 13.3",
        "url": "https://corporate.visa.com/content/dam/VCOM/download/about-visa/visa-rules-public.pdf",
        "text": (
            "Reason code 13.3 covers merchandise or services received that materially differ "
            "from the description provided at the time of purchase, or that are defective or "
            "damaged. The cardholder must have attempted return or remediation with the merchant "
            "and that attempt must be documented. Time limit: 120 days from receipt. The "
            "cardholder is expected to provide a clear explanation of the discrepancy."
        ),
        "tags": ["chargeback", "defective", "deadline_120d"],
    },
    {
        "route": "visa",
        "title": "Visa dispute time limits — at-a-glance",
        "section_ref": "Visa Dispute Resolution Quick Reference",
        "url": "https://usa.visa.com/dam/VCOM/global/support-legal/documents/dispute-resolution-quick-reference.pdf",
        "text": (
            "Most consumer disputes under Visa rules carry a 120-day filing window from the "
            "transaction processing date, or — for goods/services to be delivered later — from "
            "the expected delivery/service date. A 540-day outer cap applies. Fraud disputes "
            "(reason 10.x) follow scheme-specific windows. Late filing is the most common "
            "reason a chargeback is rejected; cardholders should file as soon as the "
            "non-delivery or defect is established."
        ),
        "tags": ["deadline", "process"],
    },
    # TODO: add reason codes 10.4, 12.1, 13.2, 13.4, 13.5; compelling evidence rules
    # ── mc ───────────────────────────────────────────────────────────────
    {
        "route": "mc",
        "title": "Mastercard reason code 4855 — Goods or Services Not Provided",
        "section_ref": "Mastercard Chargeback Guide — Reason Code 4855",
        "url": "https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/mastercard-rules.pdf",
        "text": (
            "Mastercard reason code 4855 applies when the cardholder did not receive the goods "
            "or services that were the subject of the transaction. The chargeback right may be "
            "exercised after the latest expected delivery date passes. The standard time limit "
            "is 120 days from the transaction date or expected delivery date. Evidence required "
            "includes the cardholder's certification that goods/services were not received and "
            "any merchant correspondence."
        ),
        "tags": ["chargeback", "goods_not_received", "deadline_120d"],
    },
    {
        "route": "mc",
        "title": "Mastercard reason code 4853 — Cardholder Dispute (umbrella)",
        "section_ref": "Mastercard Chargeback Guide — Reason Code 4853",
        "url": "https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/mastercard-rules.pdf",
        "text": (
            "Reason code 4853 is the umbrella code for general cardholder disputes including "
            "credit not processed, cancelled recurring transaction, defective merchandise, "
            "and goods/services not as described. The applicable sub-condition determines the "
            "evidence required. The cardholder must attempt resolution with the merchant before "
            "the issuer initiates a chargeback. Standard time limit is 120 days."
        ),
        "tags": ["chargeback", "umbrella"],
    },
    # TODO: add reason codes 4859, 4860; chargeback cycle; second presentment; arbitration
    # ── s75 ──────────────────────────────────────────────────────────────
    {
        "route": "s75",
        "title": "Section 75 of the Consumer Credit Act 1974 — joint and several liability",
        "section_ref": "Consumer Credit Act 1974, Section 75",
        "url": "https://www.legislation.gov.uk/ukpga/1974/39/section/75",
        "text": (
            "If the debtor under a debtor-creditor-supplier agreement (e.g., a credit card "
            "agreement) has, in relation to a transaction financed by the agreement, any claim "
            "against the supplier in respect of a misrepresentation or breach of contract, the "
            "debtor has a like claim against the creditor, who, with the supplier, is jointly "
            "and severally liable. This applies where the cash price of the single item or "
            "service is more than £100 and not more than £30,000."
        ),
        "tags": ["statute", "credit_card", "joint_several"],
    },
    {
        "route": "s75",
        "title": "Section 75 — practical scope and limits",
        "section_ref": "FCA / MoneyHelper guidance summarising CCA 1974 s75",
        "url": "https://www.moneyhelper.org.uk/en/everyday-money/credit-and-purchases/section-75-of-the-consumer-credit-act",
        "text": (
            "Section 75 protection applies to credit card transactions only (not debit cards). "
            "The price of the single item must be more than £100 and not more than £30,000 — "
            "you can't 'split' a transaction below £100 to reach the threshold, but you only "
            "need to have paid a small portion of the £100+ purchase on the card to be covered. "
            "Section 75 applies to airline tickets, holidays, electronics, services, and other "
            "purchases where the supplier breached contract or misrepresented the goods/service. "
            "Claim against either the supplier, the card issuer, or both."
        ),
        "tags": ["statute", "credit_card", "thresholds"],
    },
    # TODO: associated transactions; debit/credit distinction; how to invoke; FOS escalation
    # ── mrs ──────────────────────────────────────────────────────────────
    {
        "route": "mrs",
        "title": "PSR Mandatory Reimbursement — eligibility (Specific Direction 20)",
        "section_ref": "PSR Specific Direction 20 — Reimbursement requirement",
        "url": "https://www.psr.org.uk/publications/policy-statements/ps24-7-fighting-authorised-push-payment-fraud/",
        "text": (
            "Under PSR Specific Direction 20, payment service providers must reimburse "
            "consumers, microenterprises, and charities who fall victim to authorised push "
            "payment (APP) fraud sent over Faster Payments or CHAPS. The duty falls 50/50 on "
            "the sending and receiving banks. The maximum claim is £415,000 per claim. A £100 "
            "excess applies, except for vulnerable customers. Reimbursement must be made within "
            "five business days of the claim being assessed, subject to a stop-the-clock "
            "mechanism for further information requests."
        ),
        "tags": ["app_fraud", "reimbursement", "deadline_5d"],
    },
    {
        "route": "mrs",
        "title": "MRS — gross negligence carve-out",
        "section_ref": "PSR Specific Direction 20 — consumer standard of caution",
        "url": "https://www.psr.org.uk/publications/policy-statements/ps24-7-fighting-authorised-push-payment-fraud/",
        "text": (
            "A claim under the Mandatory Reimbursement Scheme may be refused if the consumer "
            "is found to have acted with gross negligence in making the payment. 'Gross "
            "negligence' is a higher bar than ordinary negligence — broadly, conduct that is a "
            "serious disregard for an obvious risk. Banks must evidence the test against a "
            "specific consumer standard of caution; routine missteps do not meet the bar. "
            "Vulnerable customers are excluded from the gross-negligence carve-out."
        ),
        "tags": ["app_fraud", "gross_negligence", "vulnerable"],
    },
    # TODO: sending vs receiving bank split; FOS escalation; vulnerable carve-out detail
    # ── fos ──────────────────────────────────────────────────────────────
    {
        "route": "fos",
        "title": "Financial Ombudsman Service — process and time limits",
        "section_ref": "FCA Handbook DISP 2 — FOS jurisdiction",
        "url": "https://www.financial-ombudsman.org.uk/consumers/how-to-complain",
        "text": (
            "Once a financial business issues a final response to your complaint, you have six "
            "months to refer the matter to the Financial Ombudsman Service (FOS). The service "
            "is free for consumers. FOS decisions are binding on the firm if accepted by the "
            "consumer. The award limit is currently £430,000 for complaints about acts or "
            "omissions on or after 1 April 2024 (lower for earlier events). FOS will not "
            "consider complaints made more than six years after the event, or three years from "
            "when you should reasonably have known you had cause to complain."
        ),
        "tags": ["fos", "process", "deadline_6m"],
    },
    # TODO: jurisdiction detail; binding nature; how to file
    # ── common ───────────────────────────────────────────────────────────
    {
        "route": "common",
        "title": "Evidence to keep when disputing a payment",
        "section_ref": "Composite — FOS / Citizens Advice consumer guidance",
        "url": "https://www.citizensadvice.org.uk/consumer/somethings-gone-wrong-with-a-purchase/",
        "text": (
            "Keep: order confirmations, the receipt or invoice, all email and chat exchanges "
            "with the merchant or scammer, screenshots of the website/listing, the bank "
            "statement showing the transaction, the date you tried to contact the merchant, "
            "any tracking numbers, and (for APP fraud) the recipient bank details and full "
            "transaction reference. Photograph defective items immediately. For APP fraud, "
            "report to Action Fraud on 0300 123 2040 — your case reference will be requested "
            "by the bank."
        ),
        "tags": ["evidence", "process"],
    },
    {
        "route": "common",
        "title": "Vulnerable customer — definition under FCA rules",
        "section_ref": "FCA Finalised Guidance FG21/1 — Guidance for firms on the fair treatment of vulnerable customers",
        "url": "https://www.fca.org.uk/publications/finalised-guidance/guidance-firms-fair-treatment-vulnerable-customers",
        "text": (
            "The FCA defines a vulnerable customer as 'someone who, due to their personal "
            "circumstances, is especially susceptible to harm — particularly when a firm is "
            "not acting with appropriate levels of care.' Drivers of vulnerability include "
            "health conditions, life events (bereavement, redundancy), resilience (low income), "
            "and capability (digital literacy, language). Firms must adapt their service to "
            "ensure vulnerable consumers achieve outcomes as good as those for other consumers."
        ),
        "tags": ["vulnerable", "fca"],
    },
    # ── visa (expanded) ─────────────────────────────────────────────────
    {
        "route": "visa",
        "title": "Visa reason code 13.4 — Counterfeit Merchandise",
        "section_ref": "Visa Core Rules — Dispute Category 13.4",
        "url": "https://corporate.visa.com/content/dam/VCOM/download/about-visa/visa-rules-public.pdf",
        "text": (
            "Dispute category 13.4 applies when merchandise received is counterfeit. The "
            "cardholder must show the item is fake (for example expert opinion or brand "
            "authentication) and that it was purchased from the merchant in question. "
            "Issuer documentation expectations align with other merchandise disputes; "
            "time limits follow the Visa programme calendar for the dispute condition."
        ),
        "tags": ["chargeback", "counterfeit", "13.4"],
    },
    {
        "route": "visa",
        "title": "Visa reason code 13.5 — Misrepresentation",
        "section_ref": "Visa Core Rules — Dispute Category 13.5",
        "url": "https://corporate.visa.com/content/dam/VCOM/download/about-visa/visa-rules-public.pdf",
        "text": (
            "Category 13.5 covers misrepresentation: the cardholder received goods or "
            "services but alleges the merchant materially misrepresented what would be "
            "provided. Evidence typically includes marketing materials, screenshots, and proof "
            "the delivered item or service is not what was promised. Issuers follow Visa "
            "evidence standards and programme deadlines for filing."
        ),
        "tags": ["chargeback", "misrepresentation", "13.5"],
    },
    {
        "route": "visa",
        "title": "Visa fraud disputes — reason family 10.x (orientation)",
        "section_ref": "Visa Dispute Resolution Quick Reference — fraud-related conditions",
        "url": "https://usa.visa.com/dam/VCOM/global/support-legal/documents/dispute-resolution-quick-reference.pdf",
        "text": (
            "Fraud-related Visa disputes are grouped under reason family 10.x (issuer and "
            "cardholder rights vary by condition, e.g. card-absent fraud vs counterfeit card). "
            "Filing calendars can differ from merchandise/service disputes; issuers must map "
            "the scenario to the exact 10.x condition before setting deadlines and evidence "
            "checklists. Late or mis-classified filings are a common rejection reason."
        ),
        "tags": ["fraud", "10.x", "deadlines"],
    },
    {
        "route": "visa",
        "title": "Visa — compelling evidence and issuer documentation",
        "section_ref": "Visa Dispute Resolution Quick Reference — evidence expectations",
        "url": "https://usa.visa.com/dam/VCOM/global/support-legal/documents/dispute-resolution-quick-reference.pdf",
        "text": (
            "Compelling evidence means clear, objective proof tied to the dispute condition "
            "(tracking, delivery scans, signed receipts, police reports for fraud, expert "
            "letters for counterfeit goods). Issuers should collect the cardholder narrative, "
            "merchant replies, and any third-party verification before initiating or "
            "defending a chargeback."
        ),
        "tags": ["evidence", "issuer", "visa"],
    },
    # ── mc (expanded) ────────────────────────────────────────────────────
    {
        "route": "mc",
        "title": "Mastercard reason code 4859 — Addendum / no-show style disputes (summary)",
        "section_ref": "Mastercard Rules — Chargeback reason code 4859",
        "url": "https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/mastercard-rules.pdf",
        "text": (
            "Reason code 4859 is used for certain addendum and no-show style disputes where "
            "the cardholder claims billed charges do not match agreed services (common in "
            "travel/hospitality contexts). Evidence includes contracts, cancellation policies, "
            "and proof of attempted resolution. Issuers must apply the Mastercard Chargeback "
            "Guide time limits and sub-reason requirements for the specific 4859 variant."
        ),
        "tags": ["chargeback", "4859", "travel"],
    },
    {
        "route": "mc",
        "title": "Mastercard reason code 4860 — Credit Not Processed",
        "section_ref": "Mastercard Chargeback Guide — Reason Code 4860",
        "url": "https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/mastercard-rules.pdf",
        "text": (
            "Reason code 4860 applies when the cardholder returned goods or cancelled services "
            "and the merchant agreed a credit or refund that never posted to the account. "
            "Documentation includes proof of return or cancellation, the merchant’s refund "
            "promise, and account statements showing no credit. Standard dispute windows in "
            "the Chargeback Guide apply from the date the credit was expected."
        ),
        "tags": ["chargeback", "4860", "refund"],
    },
    {
        "route": "mc",
        "title": "Mastercard — second presentment and dispute cycle (overview)",
        "section_ref": "Mastercard Rules — chargeback lifecycle",
        "url": "https://www.mastercard.us/content/dam/public/mastercardcom/na/global-site/documents/mastercard-rules.pdf",
        "text": (
            "After a first chargeback, the acquirer may respond with a second presentment "
            "re-presenting the transaction with evidence. The issuer may then file a second "
            "chargeback only where permitted bases exist under the Chargeback Guide. If the "
            "parties cannot resolve the dispute, cases may ultimately progress to arbitration "
            "under Mastercard rules, which carries fees and strict formatting requirements."
        ),
        "tags": ["cycle", "second_presentment", "arbitration"],
    },
    # ── s75 (expanded) ─────────────────────────────────────────────────────
    {
        "route": "s75",
        "title": "Section 75 — associated transactions (linked supplier chain)",
        "section_ref": "Consumer Credit Act 1974, Section 75 — debtor-creditor-supplier link",
        "url": "https://www.legislation.gov.uk/ukpga/1974/39/section/75",
        "text": (
            "Section 75 protection depends on a debtor-creditor-supplier agreement where "
            "there is an arrangement for the financed transaction with the supplier (or a "
            "linked supplier in the statutory chain). Complex purchases (e.g. holidays with "
            "separate flights or suppliers) can raise factual questions about whether the "
            "payment is to the same supplier chain; consumers should map who took the card "
            "payment and who breached the contract before choosing who to claim against."
        ),
        "tags": ["statute", "associated", "holiday"],
    },
    {
        "route": "s75",
        "title": "Section 75 — how to raise a claim with the card issuer",
        "section_ref": "MoneyHelper — Section 75 of the Consumer Credit Act",
        "url": "https://www.moneyhelper.org.uk/en/everyday-money/credit-and-purchases/section-75-of-the-consumer-credit-act",
        "text": (
            "Consumers should complain in writing to the card issuer, explain the breach or "
            "misrepresentation, give purchase details (amount, date, merchant), attach "
            "evidence, and ask for a Section 75 remedy (repair, replacement, or refund as "
            "appropriate). Keep copies of all correspondence. If the issuer refuses or "
            "stalls, escalate to the Financial Ombudsman Service within the FOS time limits."
        ),
        "tags": ["process", "issuer", "s75"],
    },
    # ── mrs (expanded) ─────────────────────────────────────────────────────
    {
        "route": "mrs",
        "title": "MRS — sending vs receiving bank cost split (50/50)",
        "section_ref": "PSR policy statement — Mandatory Reimbursement Scheme (APP fraud)",
        "url": "https://www.psr.org.uk/publications/policy-statements/ps24-7-fighting-authorised-push-payment-fraud/",
        "text": (
            "Under the Mandatory Reimbursement framework, reimbursement costs are split "
            "between the sending payment service provider and the receiving PSP according to "
            "the PSR’s published split (commonly described as 50/50 for in-scope APP fraud "
            "losses). Each bank must operate internal processes to assess claims, apply the "
            "£100 excess (except vulnerable customers), and evidence any gross-negligence "
            "defence within the scheme rules."
        ),
        "tags": ["app_fraud", "split", "banks"],
    },
    {
        "route": "mrs",
        "title": "Pay.UK — Faster Payments reimbursement rules (operational context)",
        "section_ref": "Pay.UK — Faster Payments Reimbursement Rules",
        "url": "https://www.wearepay.uk/what-we-do/payment-systems/faster-payments-reimbursement/",
        "text": (
            "Pay.UK publishes operational reimbursement rules for Faster Payments participants "
            "aligned with the PSR’s APP fraud reimbursement policy. Banks must implement "
            "customer-facing claim handling, information sharing between sending and receiving "
            "institutions, and timelines consistent with the five-business-day reimbursement "
            "objective once a claim is assessed, subject to stop-the-clock information requests."
        ),
        "tags": ["faster_payments", "operations", "mrs"],
    },
    {
        "route": "mrs",
        "title": "MRS — escalating to the Financial Ombudsman after a bank decision",
        "section_ref": "FCA Handbook DISP / FOS consumer guidance (composite)",
        "url": "https://www.financial-ombudsman.org.uk/consumers/how-to-complain",
        "text": (
            "If a bank rejects or underpays an APP reimbursement claim under the Mandatory "
            "Reimbursement Scheme, the consumer may complain to the bank and then, after a "
            "final response, refer eligible complaints to the Financial Ombudsman Service "
            "within six months. FOS can look at fairness against DISP and the scheme’s "
            "published rules; keep the bank’s decision letter and claim file."
        ),
        "tags": ["fos", "escalation", "mrs"],
    },
    # ── fos (expanded) ───────────────────────────────────────────────────
    {
        "route": "fos",
        "title": "FOS — six-year / three-year time bar (jurisdiction orientation)",
        "section_ref": "FCA Handbook DISP 2.8 — time limits",
        "url": "https://www.handbook.fca.org.uk/html/handbook/DISP/2/8.html",
        "text": (
            "DISP sets jurisdictional time limits: FOS will not usually consider a complaint "
            "if the act or omission complained of happened more than six years before the "
            "complaint is referred, or if the complainant became aware (or ought reasonably "
            "to have become aware) of cause to complain more than three years before referral. "
            "Separate rules apply to DISP complaints about certain conduct; check the "
            "handbook text for the precise DISP rule version in force for the complaint date."
        ),
        "tags": ["fos", "time_bar", "disp"],
    },
    {
        "route": "fos",
        "title": "FOS — compulsory jurisdiction for eligible regulated firms",
        "section_ref": "FCA Handbook DISP 2.3 — compulsory jurisdiction",
        "url": "https://www.handbook.fca.org.uk/html/handbook/DISP/2/3.html",
        "text": (
            "Where a complaint falls within the Financial Ombudsman Service’s compulsory "
            "jurisdiction and eligibility tests, the respondent firm must cooperate with FOS "
            "processes. If the ombudsman makes a money award and the consumer accepts it, "
            "the decision can bind the firm. Consumers remain free to reject an ombudsman "
            "decision and pursue other lawful routes if they prefer."
        ),
        "tags": ["fos", "jurisdiction", "binding"],
    },
    # ── common (expanded) ──────────────────────────────────────────────────
    {
        "route": "common",
        "title": "Complaint letters — tone and facts (what helps, what to avoid)",
        "section_ref": "Citizens Advice — complaining when something goes wrong with a purchase",
        "url": "https://www.citizensadvice.org.uk/consumer/somethings-gone-wrong-with-a-purchase/",
        "text": (
            "Effective complaint letters stick to dated facts, name the product or payment, "
            "list prior contact attempts, and request a specific remedy (refund, repair, "
            "chargeback, reimbursement). Avoid abusive language, unverifiable accusations, "
            "or legal conclusions you cannot substantiate. Attach evidence rather than "
            "embedding long chains of hearsay."
        ),
        "tags": ["letter", "tone", "evidence"],
    },
    {
        "route": "common",
        "title": "FCA DISP — internal complaint handling eight-week clock (orientation)",
        "section_ref": "FCA Handbook DISP 1.3 — resolving complaints promptly",
        "url": "https://www.handbook.fca.org.uk/html/handbook/DISP/1/3.html",
        "text": (
            "DISP requires firms to handle complaints promptly. For many regulated activities "
            "firms must issue a final response within eight weeks of receiving a complaint "
            "(with defined exceptions and notification duties if they cannot). Consumers can "
            "use the final-response date to start the six-month window to refer eligible "
            "matters to the Financial Ombudsman Service."
        ),
        "tags": ["disp", "deadline", "complaints"],
    },
]


def main() -> int:
    chunks_col = db.corpus_chunks()

    console.print(
        f"[cyan]Seeding {len(CHUNKS)} corpus chunks "
        f"into {chunks_col.full_name}[/cyan]"
    )

    chunks_col.delete_many({})

    texts = [c["text"] for c in CHUNKS]
    with Progress() as progress:
        task = progress.add_task("[green]Embedding chunks", total=len(CHUNKS))
        vectors = embeddings.embed_documents(texts)
        progress.update(task, completed=len(CHUNKS))

    docs = []
    for chunk, vec in zip(CHUNKS, vectors):
        doc = dict(chunk)
        doc["embedding"] = vec
        docs.append(doc)

    chunks_col.insert_many(docs)

    by_route: dict[str, int] = {}
    for c in CHUNKS:
        by_route[c["route"]] = by_route.get(c["route"], 0) + 1

    console.print(f"[green]Inserted {len(docs)} chunks.[/green]")
    for route, count in sorted(by_route.items()):
        console.print(f"  • {route}: {count}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
