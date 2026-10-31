"""Generate demonstration DILRMP Progress PDF with real government land governance sections."""

import os
import fitz  # PyMuPDF

def generate_demo_pdf():
    pdf_path = os.path.join(os.path.dirname(__file__), "dilrmp_policy_report.pdf")
    doc = fitz.open()

    pages_content = [
        # Page 1: Executive Summary & Framework
        (
            "DIGITAL INDIA LAND RECORDS MODERNIZATION PROGRAMME (DILRMP)\n"
            "ANNUAL PHYSICAL PROGRESS AND REFORM SYNTHESIS REPORT (2023-24)\n"
            "Department of Land Resources, Ministry of Rural Development, Government of India\n\n"
            "1. EXECUTIVE OVERVIEW AND OBJECTIVES\n"
            "The Digital India Land Records Modernization Programme (DILRMP) was revitalized to build an integrated, "
            "transparent, and real-time land management system across India. The major components include:\n"
            "- Computerization of Land Records (RoR - Record of Rights).\n"
            "- Digitization and Georeferencing of Cadastral Maps.\n"
            "- Integration of Property Registration with Land Revenue Offices.\n"
            "- Establishment of Modern Record Rooms (MRRs) at Tehsil and Taluk levels.\n"
            "- Implementation of the Unique Land Parcel Identification Number (ULPIN / Bhu-Aadhaar).\n\n"
            "2. COMPUTERIZATION OF RECORD OF RIGHTS (RoR)\n"
            "As of the reporting period 2023-24, computerization of land records has achieved unprecedented national coverage. "
            "Out of 6,57,403 villages across India, over 6,25,000 villages have computerized RoRs, achieving over 95% national coverage. "
            "Leading states including Maharashtra, Madhya Pradesh, Karnataka, and Gujarat report near 100% computerized records.\n"
            "Citizen-facing web portals provide mutation status tracking, digitized land ownership certificates, and online fee payment."
        ),
        # Page 2: Cadastral Map Digitization & Georeferencing
        (
            "3. CADASTRAL MAP DIGITIZATION AND GEOREFERENCING\n"
            "Cadastral maps (Bhu-Naksha) serve as the spatial anchor for property demarcation. "
            "A total of 1.62 crore cadastral map sheets out of 1.70 crore have been vectorized into digital GIS formats (95.3% coverage).\n\n"
            "Key Technical Parameters:\n"
            "- Coordinate Reference System: WGS84 with UTM projections.\n"
            "- DGPS Ground Control Points (GCPs): Coordinated through Survey of India CORS network.\n"
            "- High-Resolution Drone Imagery: Undertaken under the SVAMITVA scheme for inhabited village Abadi lands.\n\n"
            "Regional Progress Variations:\n"
            "Western and Southern states demonstrated accelerated digitization due to early spatial data infrastructure investments. "
            "Maharashtra achieved 97.2% cadastral digitization, Madhya Pradesh reached 96.2%, and Karnataka reached 96.2%.\n"
            "Conversely, eastern states including Bihar (80.7%), Assam (74.5%), and Jharkhand (70.5%) experienced delays attributable to "
            "complex legacy land tenures, recurring riverine changes in diara lands, and historical surveyor shortages."
        ),
        # Page 3: Modern Record Rooms & Sub-Registrar Integration
        (
            "4. MODERN RECORD ROOMS (MRRs) AND SUB-REGISTRAR OFFICE (SRO) INTEGRATION\n"
            "A critical bottleneck in legacy governance was the physical deterioration of cloth and paper maps. "
            "Under DILRMP, 4,800 Modern Record Rooms have been sanctioned across Tehsils, with over 3,850 fully operational.\n"
            "Each MRR is equipped with high-speed document scanners, fire-retardant storage compactors, and server terminals.\n\n"
            "Integration with Registration (SROs):\n"
            "Seamless integration between Sub-Registrar Offices (Deed Registration) and Revenue Tehsils (Record of Rights) "
            "has been operationalized in 28 States and Union Territories. Over 88% of SROs are digitally linked, enabling automatic "
            "initiation of mutation upon registration of deed, drastically reducing fraudulent multi-party land transfers."
        ),
        # Page 4: Policy Challenges & Strategic Recommendations
        (
            "5. STRATEGIC POLICY CHALLENGES AND ROADMAP\n"
            "Independent policy evaluations identify four persistent challenges in land administration:\n"
            "A. Cadastral-to-Ground Discrepancies: Field boundaries often deviate from century-old paper records by 5-15%.\n"
            "B. Revenue Court Litigation Backlog: More than 65 lakh title dispute suits remain pending in revenue courts.\n"
            "C. Inheritance and Succession Delays: Unregistered partition of ancestral agricultural land leads to fragmented parcels.\n"
            "D. Inter-Departmental Silos: Forest, Irrigation, Railways, and Revenue departments frequently maintain conflicting boundary claims.\n\n"
            "RECOMMENDED INTERVENTIONS:\n"
            "1. Universal ULPIN/Bhu-Aadhaar roll-out across all 14-digit geo-coordinates.\n"
            "2. Statutory adoption of conclusive land titling (Torrens system) with state guarantee against title defects.\n"
            "3. Drone-based resurveying integrated with digital revenue court management systems (RCMS)."
        ),
    ]

    for title, text in pages_content:
        page = doc.new_page()
        page.insert_text((50, 60), text, fontsize=10, lineheight=1.4)

    doc.save(pdf_path)
    doc.close()
    print(f"Generated demo PDF: {pdf_path}")

if __name__ == "__main__":
    generate_demo_pdf()
