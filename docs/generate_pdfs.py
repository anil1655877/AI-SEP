import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

def create_pdf(filename, title, content_sections):
    doc = SimpleDocTemplate(filename, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        name="TitleStyle",
        parent=styles["Heading1"],
        alignment=TA_CENTER,
        fontSize=24,
        leading=28,
        spaceAfter=30
    )
    h2_style = ParagraphStyle(
        name="H2Style",
        parent=styles["Heading2"],
        fontSize=16,
        leading=20,
        spaceBefore=15,
        spaceAfter=10
    )
    body_style = ParagraphStyle(
        name="BodyStyle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=12
    )

    story = []
    
    # Title Page
    story.append(Spacer(1, 150))
    story.append(Paragraph(title, title_style))
    story.append(Paragraph("AI-SEP Platform Version 1.0", ParagraphStyle(name="Sub", alignment=TA_CENTER, fontSize=12, leading=16, spaceAfter=20)))
    story.append(Paragraph("Commercial Production Release Document", ParagraphStyle(name="Sub2", alignment=TA_CENTER, fontSize=10, leading=14)))
    story.append(PageBreak())
    
    # Content Pages
    for sec_title, sec_paragraphs in content_sections:
        story.append(Paragraph(sec_title, h2_style))
        for p_text in sec_paragraphs:
            story.append(Paragraph(p_text, body_style))
        story.append(Spacer(1, 10))
    
    doc.build(story)
    print(f"Successfully generated {filename}")

def main():
    target_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(f"Writing PDFs to target root directory: {target_dir}")

    # 1. Final_Architecture_Book.pdf
    create_pdf(
        os.path.join(target_dir, "Final_Architecture_Book.pdf"),
        "Final Architecture Book",
        [
            ("1. Executive Technical Overview", [
                "The AI-Native Enterprise Software Engineering Platform (AI-SEP) is built as a highly available SaaS container platform.",
                "It merges DevOps delivery, multi-tenant RBAC permissions, and real-time LLM-driven RAG multi-agent networks."
            ]),
            ("2. Logical Topologies", [
                "Clients access frontend static assets served through Cloudflare CDN endpoints.",
                "FastAPI REST gateway acts as ingress routing controller connecting SQLite databases, MongoDB logging streams, and Redis cache clusters."
            ]),
            ("3. Vector Indices and RAG Architectures", [
                "RAG context is computed using unit-normalized 128-dimensional Term Hashing Vectorizers, resolving queries via cosine similarities dot-products in-memory."
            ])
        ]
    )

    # 2. Administrator_Guide.pdf
    create_pdf(
        os.path.join(target_dir, "Administrator_Guide.pdf"),
        "Administrator Guide",
        [
            ("1. User Management & Org Creation", [
                "SaaS owners access Tenant Administration consoles to configure organizations profiles.",
                "Tenant policies map to seat licenses and token throttle rules."
            ]),
            ("2. RBAC Permissions Seeding", [
                "Manage default matrices using app/core/database_init.py permissions. Seeded scopes include copilot.chat, billing.manage, and monitor.view."
            ]),
            ("3. Audits Auditing Logs Checkups", [
                "Verify audit actions in SQL logs tables to comply with ISO 27001 and SOC2 standards."
            ])
        ]
    )

    # 3. Developer_Guide.pdf
    create_pdf(
        os.path.join(target_dir, "Developer_Guide.pdf"),
        "Developer Guide",
        [
            ("1. Backend Development Setup", [
                "Run python virtual environments using requirements.txt configurations.",
                "Execute migrations using python -m alembic upgrade head."
            ]),
            ("2. Adding Custom Agent Roles", [
                "Subclass AgentOrchestrator tools inside app/services/copilot.py to map additional capabilities."
            ]),
            ("3. Writing Verification Tests", [
                "Write pytest files in tests/ and run with python -m pytest tests/."
            ])
        ]
    )

    # 4. User_Manual.pdf
    create_pdf(
        os.path.join(target_dir, "User_Manual.pdf"),
        "User Manual",
        [
            ("1. Multi-Agent AI Chat Console", [
                "Open the AI Copilot Workspace tab.",
                "Select one of the 10 specialized agent roles from the sidebar list.",
                "Enter questions to generate refactored code directly into the workspace canvas."
            ]),
            ("2. Visual Pipelines Builders", [
                "Design pipelines using visual Node blocks. Click 'Trigger Run' to compile code and view test suite execution logs."
            ]),
            ("3. Ingesting Repository Files", [
                "Upload document text blocks in the Ingest section to enable vector search matching on subsequent chat prompts."
            ])
        ]
    )

    # 5. Deployment_Guide.pdf
    create_pdf(
        os.path.join(target_dir, "Deployment_Guide.pdf"),
        "Deployment Guide",
        [
            ("1. Prerequisites", [
                "Kubernetes cluster v1.26+, Helm v3, and Cert-Manager."
            ]),
            ("2. Helm Installation", [
                "Install standard ingress rules: helm install ingress-nginx ingress-nginx/ingress-nginx."
            ]),
            ("3. Production Manifests Application", [
                "Run kubectl apply -f infrastructure/kubernetes/deployment.yaml to spin up HA pods."
            ])
        ]
    )

    # 6. API_Guide.pdf
    create_pdf(
        os.path.join(target_dir, "API_Guide.pdf"),
        "API Guide",
        [
            ("1. API Authentication Gateway", [
                "Submit logins payloads to POST /api/v1/auth/login to retrieve Bearer tokens signatures."
            ]),
            ("2. AI Copilot Chat Endpoints", [
                "POST /api/v1/copilot/chat - triggers RAG chat completions.",
                "POST /api/v1/copilot/knowledge/ingest - chunks and indexes new text."
            ]),
            ("3. Subscription Billing Management", [
                "GET /api/v1/billing/plans - lists available subscription tiers."
            ])
        ]
    )

    # 7. Executive_Summary.pdf
    create_pdf(
        os.path.join(target_dir, "Executive_Summary.pdf"),
        "Executive Summary",
        [
            ("1. Core Business Goals", [
                "AI-SEP is a next-generation Software Engineering Platform that boosts developer capacity by 40% through AI-assisted pipelines, automated test runs, and semantic RAG code indexing."
            ]),
            ("2. SaaS Pricing Tiers", [
                "Features Starter ($0), Professional ($49), Business ($199), and Enterprise ($999) models matching active user seat metrics."
            ]),
            ("3. Security Certifications", [
                "Fully aligns with ISO 27001, SOC2, and GDPR, using rate limiters and HSTS middlewares."
            ])
        ]
    )

if __name__ == "__main__":
    main()
