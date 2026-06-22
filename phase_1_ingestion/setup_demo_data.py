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
title: ESG Carbon Reduction Policy
document_type: policy
compliance_domain: esg
jurisdiction: EU
effective_date: 2025-01-01
expiry_date: 2030-12-31
---
This policy defines the environmental standards for all operations of Demo Supply Co and its partners.
All Tier-1 suppliers must perform a carbon emission audit annually and submit it to Demo Supply Co.
The carbon footprint targets net-zero carbon dioxide equivalent emissions by 2040.
Non-compliant suppliers will be placed on a remediation plan or suspended.
"""
    esg_policy_path = policies_dir / "esg_carbon_policy.txt"
    esg_policy_path.write_text(esg_policy_content, encoding="utf-8")
    print(f"Created TXT: {esg_policy_path.relative_to(settings.repo_root)}")

    # 2. US Sanctions Waiver for Supplier X (TXT, Expired)
    sanctions_waiver_content = """---
title: US Sanctions Waiver for Supplier X
document_type: waiver
compliance_domain: sanctions
jurisdiction: US
effective_date: 2025-06-01
expiry_date: 2026-05-15
---
The United States Department of Commerce Bureau of Industry and Security hereby grants Demo Supply Co a temporary waiver to trade with Supplier X (based in Singapore) for specific dual-use lithium-ion batteries.
Waiver reference number: US-BIS-2025-998A.
This waiver is effective from June 1, 2025 until May 15, 2026.
Any transactions after the expiry date of May 15, 2026 without renewal will constitute a violation of US trade restrictions.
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

    print("Demo data generation complete!")


if __name__ == "__main__":
    generate_demo_data()
