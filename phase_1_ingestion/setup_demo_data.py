"""Script to generate realistic mock documents for the supply chain compliance chatbot demo.

Generates documents in different formats (TXT, CSV, PDF) demonstrating active, expired,
and expiring soon expiration states.
"""

from __future__ import annotations

import os
from pathlib import Path
import fitz  # PyMuPDF is used to dynamically write PDF files

# Get settings to find repo root
from phase_0_foundation.config.settings import get_settings


def generate_demo_data() -> None:
    settings = get_settings()
    source_dir = settings.repo_root / "data" / "source_docs" / "demo_supply_co"
    policies_dir = source_dir / "policies"
    regulations_dir = source_dir / "regulations"

    # Ensure directories exist
    policies_dir.mkdir(parents=True, exist_ok=True)
    regulations_dir.mkdir(parents=True, exist_ok=True)

    print(f"Generating demo files in: {source_dir}")

    # 1. ESG Carbon Policy (TXT, Active)
    esg_policy_content = """---
title: ESG Carbon Reduction Policy & Environmental Compliance Framework
document_type: policy
compliance_domain: esg
jurisdiction: EU
effective_date: 2025-01-01
expiry_date: 2030-12-31
---
1. PURPOSE & SCOPE
This policy establishes the mandatory environmental standards and carbon reduction benchmarks for all operations of Demo Supply Co and its global supply chain partners. It is aligned with the Greenhouse Gas (GHG) Protocol, ISO 14064 standards, and the EU Corporate Sustainability Due Diligence Directive (CSDDD).

2. KEY EMISSION BENCHMARKS
All Tier-1 suppliers must conduct a comprehensive Scope 1, Scope 2, and Scope 3 greenhouse gas emissions audit annually. Audits must be verified by an accredited third-party auditor under ISO 14065 and submitted to the Demo Supply Co Sustainability Committee by April 30 of each calendar year.
- Intermediate Milestone: All supply chain partners must achieve a minimum 45% reduction in absolute carbon dioxide equivalent (CO2e) emissions by 2030 (relative to a 2020 baseline).
- Net-Zero Target: Zero-emission operations must achieve net-zero carbon dioxide equivalent emissions across all Scope 1, 2, and 3 activities by 2040.

3. REMEDIATION & NON-COMPLIANCE CONTEXT
Non-compliant partners will be subject to a formal 90-day Sustainability Improvement Plan (SIP). Failure to meet SIP milestones or report annual audits will result in immediate suspension of supplier status and contract termination.
"""
    esg_policy_path = policies_dir / "esg_carbon_policy.txt"
    esg_policy_path.write_text(esg_policy_content, encoding="utf-8")
    print(f"Created TXT: {esg_policy_path.relative_to(settings.repo_root)}")

    # 2. US Sanctions Waiver for Supplier X (TXT, Expired)
    sanctions_waiver_content = """---
title: US Export Control License & Sanctions Waiver for Supplier X
document_type: waiver
compliance_domain: sanctions
jurisdiction: US
effective_date: 2025-06-01
expiry_date: 2026-05-15
---
1. REGULATORY AUTHORITY
Pursuant to the Export Administration Regulations (EAR), 15 C.F.R. Parts 730-774, and the International Emergency Economic Powers Act (IEEPA), 50 U.S.C. §§ 1701-1706, the United States Department of Commerce Bureau of Industry and Security (BIS) hereby grants Demo Supply Co a temporary, non-transferable waiver and export license.

2. LICENSED TRANSACTION DETAILS
This waiver authorizes Demo Supply Co to engage in trade transactions with Supplier X (Entity List reference ID: BIS-EL-SGP-2025; located at 88 Marina Boulevard, Singapore) strictly for the acquisition of dual-use lithium-ion batteries classified under ECCN 3A001.e.1.a.
- Authorized Transaction Volume: Cumulative trade volume under this license must not exceed $500,000 USD.
- Waiver Reference Number: US-BIS-2025-998A.

3. VALIDITY & REGULATORY COMPLIANCE LIMITS
This waiver is effective from June 1, 2025, and remains valid until May 15, 2026. Any transactions, shipments, or payments executed after the expiry date of May 15, 2026, without a formal license renewal will constitute a willful violation of US trade restrictions and are subject to civil penalties under 15 C.F.R. § 764.3 and criminal prosecution.
"""
    sanctions_waiver_path = regulations_dir / "us_sanctions_waiver_supplier_x.txt"
    sanctions_waiver_path.write_text(sanctions_waiver_content, encoding="utf-8")
    print(f"Created TXT: {sanctions_waiver_path.relative_to(settings.repo_root)}")

    # 3. Supplier Onboarding Registry (CSV, Permanent)
    registry_content = """supplier_id,supplier_name,country,approved_bank,approved_iban,contact_name,contact_phone,gstin,vat_number,risk_rating
sup_001,Asia Trade Corp,SG,DBS Bank Singapore,SG65DBSK1234567890,Kenji Sato,+65-9876-5432,GSTIN-SG123,VAT-SG456,Low
sup_002,Volta Materials Inc,US,Chase Bank NY,US99CHAS9876543210,Sarah Jenkins,+1-202-555-0143,GSTIN-US789,VAT-US012,Medium
"""
    registry_path = policies_dir / "supplier_onboarding_registry.csv"
    registry_path.write_text(registry_content, encoding="utf-8")
    print(f"Created CSV: {registry_path.relative_to(settings.repo_root)}")

    # 4. Purchase Order PO-2026-089 (TXT, Indefinite)
    po_content = """---
title: Purchase Order PO-2026-089
document_type: po
compliance_domain: supplier_governance
jurisdiction: Global
effective_date: 2026-06-05
expiry_date: None
---
PURCHASE ORDER
PO Number: PO-2026-089
Date: 2026-06-05
Buyer: Demo Supply Co
Supplier: Asia Trade Corp
Delivery Address: 500 Innovator Way, London, UK
Line Items:
1. Product Code: Cell-LI-B, Description: Lithium Ion Cells Type-B, Quantity: 500, Unit Price: $40.00, Total: $20,000.00
VAT (7%): $1,400.00
Total PO Amount: $21,400.00
Authorized By: Chief Operations Officer, Demo Supply Co.
"""
    po_path = policies_dir / "purchase_order_po_2026_089.txt"
    po_path.write_text(po_content, encoding="utf-8")
    print(f"Created TXT: {po_path.relative_to(settings.repo_root)}")

    # 5. UK ISO 14001 Environmental Certification (PDF, Expiring Soon)
    iso_cert_pdf_path = policies_dir / "uk_iso_14001_certification.pdf"
    doc1 = fitz.open()
    page1 = doc1.new_page()
    rect1 = fitz.Rect(50, 50, 550, 750)
    page1.insert_textbox(
        rect1,
        "---\\ntitle: UK ISO 14001 Environmental Certification\\ndocument_type: certification\\ncompliance_domain: esg\\njurisdiction: UK\\neffective_date: 2023-07-15\\nexpiry_date: 2026-07-15\\n---\\nENVIRONMENTAL MANAGEMENT SYSTEM CERTIFICATE\\nCertificate Number: UK-ISO-14001-2023-88B\\nThis certifies that Demo Supply Co's UK Distribution Hub located at London Gateway has been audited and found to comply with the requirements of ISO 14001:2015.\\nScope: Storage and logistics of electronics and components.\\nEffective Date: July 15, 2023\\nExpiry Date: July 15, 2026\\nApproved by: UK Accreditation Service (UKAS).",
    )
    doc1.save(str(iso_cert_pdf_path))
    doc1.close()
    print(f"Created PDF: {iso_cert_pdf_path.relative_to(settings.repo_root)}")

    # 6. Proforma Invoice PI-99881 (PDF, Indefinite)
    invoice_pdf_path = policies_dir / "proforma_invoice_pi_99881.pdf"
    doc2 = fitz.open()
    page2 = doc2.new_page()
    rect2 = fitz.Rect(50, 50, 550, 750)
    page2.insert_textbox(
        rect2,
        "---\\ntitle: Proforma Invoice PI-99881\\ndocument_type: invoice\\ncompliance_domain: supplier_governance\\njurisdiction: Global\\neffective_date: 2026-06-10\\nexpiry_date: None\\n---\\nPROFORMA INVOICE\\nInvoice Number: PI-99881\\nDate: 2026-06-10\\nSupplier: Asia Trade Corp\\nSupplier Address: 88 Marina Boulevard, Singapore\\nContact Person: Kenji Sato\\nPhone: +65-9876-5432\\nGSTIN: GSTIN-SG123\\nBank Details:\\nBank Name: DBS Bank Singapore\\nBank Address: 12 Marina Boulevard, Singapore\\nIBAN/Account: SG65DBSK1234567890\\nBill To: Demo Supply Co\\nLine Items:\\n1. Description: Lithium Ion Cells Type-B, Quantity: 500, Unit Price: $40.00, Total: $20,000.00\\nVAT (7%): $1,400.00\\nTotal Invoice Amount: $21,400.00",
    )
    doc2.save(str(invoice_pdf_path))
    doc2.close()
    print(f"Created PDF: {invoice_pdf_path.relative_to(settings.repo_root)}")

    # 7. GDPR Privacy Policy (TXT, Active)
    gdpr_policy_content = """---
title: EU GDPR General Data Protection & Privacy Policy
document_type: policy
compliance_domain: privacy
jurisdiction: EU
effective_date: 2025-01-01
expiry_date: 2030-12-31
---
1. MANDATORY REGULATORY FRAMEWORK
This policy implements GDPR (Regulation (EU) 2016/679) Article 5 principles for personal data processed by Demo Supply Co. All partners, processors, and suppliers handling data on behalf of EU residents must enforce technical and organizational security measures under GDPR Article 32.

2. PII RETENTION AND SECURITY BENCHMARKS
Personally Identifiable Information (PII) — including supplier names, phone numbers, email addresses, and bank accounts — must be stored in encrypted repositories using AES-256 and TLS 1.3 standards.
- Data Retention Limit: Personally Identifiable Information (PII) must not be retained for longer than 5 years post-contract termination. All data must be securely purged using NIST SP 800-88 sanitization standards.

3. DATA BREACH NOTIFICATIONS
Under GDPR Article 33, suppliers must notify the Demo Supply Co Data Protection Officer (dpo@demosupply.com) within 72 hours of discovering any unauthorized access, leak, or data breach. Failure to notify constitutes a material breach of contract and is subject to GDPR regulatory fines up to €20M or 4% of global turnover.
"""
    gdpr_policy_path = policies_dir / "eu_privacy_gdpr_policy.txt"
    gdpr_policy_path.write_text(gdpr_policy_content, encoding="utf-8")
    print(f"Created TXT: {gdpr_policy_path.relative_to(settings.repo_root)}")

    # 8. Anti-Bribery Policy (TXT, Active)
    bribery_policy_content = """---
title: Global Anti-Bribery, Corruption & Supplier Ethics Policy
document_type: policy
compliance_domain: general
jurisdiction: Global
effective_date: 2024-01-01
expiry_date: None
---
1. PURPOSE & ETHICAL CHARTER
Demo Supply Co maintains zero tolerance for bribery, extortion, kickbacks, or corrupt business actions. This policy is aligned with the US Foreign Corrupt Practices Act (FCPA), 15 U.S.C. §§ 78dd-1, et seq., and the UK Bribery Act 2010.

2. SUPPLIER GIFT AND HOSPITALITY STANDARDS
Suppliers and supply chain partners are strictly prohibited from offering, promising, or giving cash, gifts, or entertainment values exceeding $50.00 USD (or local equivalent) to any employee of Demo Supply Co.
- Exceptions: Any corporate hospitality or promotional gifts valued under $50.00 USD must be reported and logged in the Demo Supply Co Supplier Gift Registry.
- Whistleblower Reporting: Ethical violations must be reported immediately via the secure compliance portal (compliance@demosupply.com).

3. COMPLIANCE AUDITS & PENALTIES
Demo Supply Co reserves the right to conduct unannounced audits of supplier records. Any violation of FCPA or this policy will result in the immediate termination of the supplier agreement, suspension of payments, and reporting to legal authorities.
"""
    bribery_policy_path = policies_dir / "global_anti_bribery_policy.txt"
    bribery_policy_path.write_text(bribery_policy_content, encoding="utf-8")
    print(f"Created TXT: {bribery_policy_path.relative_to(settings.repo_root)}")

    # 9. UK Modern Slavery Act (TXT, Active)
    slavery_content = """---
title: UK Modern Slavery Act Supplier Compliance Declaration
document_type: regulation
compliance_domain: general
jurisdiction: UK
effective_date: 2024-06-01
expiry_date: None
---
1. MANDATORY STATEMENT OF COMPLIANCE
This statement is published pursuant to Section 54 of the UK Modern Slavery Act 2015. It defines the supply chain due diligence required to eliminate modern slavery, debt bondage, child labor, and human trafficking.

2. SUPPLIER AUDITING & OBLIGATIONS
All global partners and Tier-1 suppliers must audit their facilities annually. Suppliers must submit a signed Supplier Compliance Declaration confirming that no forced labor is utilized.
- Annual Deadline: Compliance declarations must be signed and submitted by June 30 of each calendar year.
- Audit Performance: Suppliers must allow independent labor audits by Demo Supply Co designated compliance inspectors.

3. ZERO-TOLERANCE COMPLIANCE ACTIONS
If forced labor is detected, the supplier agreement will be suspended immediately. Demo Supply Co will work with law enforcement to support local labor organizations and protect vulnerable individuals.
"""
    slavery_path = regulations_dir / "uk_modern_slavery_act.txt"
    slavery_path.write_text(slavery_content, encoding="utf-8")
    print(f"Created TXT: {slavery_path.relative_to(settings.repo_root)}")

    print("Demo data generation complete!")


if __name__ == "__main__":
    generate_demo_data()
