"""Phase 2: Advanced Real-World RAG Validation (Multi-PDF, Multi-Page, Cross-Doc, Persistence)."""

import json
import subprocess
import time
from pathlib import Path

import pymupdf as fitz
from playwright.sync_api import sync_playwright

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _make_multipage_pdf(path: Path, pages_text: list[str]) -> Path:
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def _start_streamlit(port: int) -> subprocess.Popen:
    return subprocess.Popen(
        [
            "/home/vibhoo/knox_venv/bin/streamlit",
            "run",
            "app.py",
            "--server.headless",
            "true",
            "--server.port",
            str(port),
        ],
        cwd=str(PROJECT_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def test_advanced_real_world_rag(tmp_path: Path):
    pdf1 = _make_multipage_pdf(
        tmp_path / "hr_policy_2026.pdf",
        [
            "HR Policy 2026 - Page 1\nRemote Work: Employees may work remotely up to 3 days per week.\nCore Hours: 10:00 AM to 4:00 PM.",
            "HR Policy 2026 - Page 2\nAnnual Leave: Full-time employees receive 22 days of paid annual leave.\nParental Leave: 16 weeks fully paid.",
        ],
    )
    pdf2 = _make_multipage_pdf(
        tmp_path / "security_architecture.pdf",
        [
            "Security Architecture - Page 1\nZero-Trust Network: All services enforce mTLS and TLS 1.3.\nEncryption: AES-256 at rest.",
            "Security Architecture - Page 2\nIncident Response SLA: Critical security incidents must be triaged within 15 minutes.\nAudits: Quarterly penetration testing.",
        ],
    )
    pdf3 = _make_multipage_pdf(
        tmp_path / "q3_financial_summary.pdf",
        [
            "Q3 Financial Summary - Page 1\nQ3 Revenue: $14.2M (up 18% YoY).\nR&D Spend: $3.8M.",
            "Q3 Financial Summary - Page 2\nCloud Infrastructure Cost: $920K.\nNet Margin: 18.5%.",
        ],
    )

    port = 8503
    results = []

    # 1. Start Streamlit & upload 3 PDFs through Document Library
    proc = _start_streamlit(port)
    try:
        time.sleep(6)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(f"http://localhost:{port}", wait_until="networkidle")
            sidebar = page.get_by_test_id("stSidebar")
            sidebar.get_by_text("Document Library").click()
            page.get_by_text("Upload PDF Documents").wait_for(timeout=10000)
            page.locator('input[type="file"]').set_input_files([str(pdf1), str(pdf2), str(pdf3)])
            page.get_by_role("button", name="Process & Index Uploaded PDFs").click()
            page.get_by_text("q3_financial_summary.pdf").first.wait_for(timeout=60000)
            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    # 2. Restart Streamlit to verify persistence & run all RAG queries
    proc2 = _start_streamlit(port)
    try:
        time.sleep(6)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(f"http://localhost:{port}", wait_until="networkidle")
            sidebar = page.get_by_test_id("stSidebar")

            # Verify persistence in Document Library
            sidebar.get_by_text("Document Library").click()
            page.get_by_text("hr_policy_2026.pdf").first.wait_for(timeout=15000)
            page.get_by_text("security_architecture.pdf").first.wait_for(timeout=10000)
            page.get_by_text("q3_financial_summary.pdf").first.wait_for(timeout=10000)

            # Go to AI Chat
            sidebar.get_by_text("AI Chat").click()
            page.get_by_text("AI Intelligence Chat").wait_for(timeout=10000)

            queries = [
                ("Direct factual", "What is the incident response SLA?", "15 minutes"),
                ("Paraphrased", "How many paid vacation days do employees get each year?", "22"),
                ("Multi-page", "Summarize the remote work core hours and annual leave policy.", "22"),
                ("Cross-document", "What is the Q3 R&D spend and the security incident response SLA?", "3.8"),
                ("Non-existent", "What is the CEO's favorite coffee flavor?", "sufficient evidence"),
            ]

            for qtype, question, expected in queries:
                t0 = time.perf_counter()
                chat_input = page.get_by_placeholder("Ask a question across your indexed documents...")
                chat_input.fill(question)
                chat_input.press("Enter")
                page.get_by_test_id("stChatMessage").last.get_by_text(expected, exact=False).first.wait_for(timeout=60000)
                elapsed = round(time.perf_counter() - t0, 2)
                results.append({"type": qtype, "question": question, "expected": expected, "elapsed_s": elapsed, "status": "PASSED"})

            # Clean up the 3 test PDFs via UI Delete buttons
            sidebar.get_by_text("Document Library").click()
            page.get_by_text("hr_policy_2026.pdf").first.wait_for(timeout=10000)
            for _ in range(3):
                page.get_by_role("button", name="Delete").first.click()
                time.sleep(1.5)

            browser.close()
    finally:
        proc2.terminate()
        proc2.wait(timeout=10)

    print("ADVANCED_RAG_RESULTS=" + json.dumps(results))

