"""Playwright End-to-End Browser UI Automation for KNOX AI."""

import subprocess
import time
from pathlib import Path

import pymupdf as fitz
import pytest
from playwright.sync_api import sync_playwright

PROJECT_DIR = Path(__file__).resolve().parent.parent
SCREENSHOT_DIR = PROJECT_DIR / "tests" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def _create_qa_pdf(path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Company name: KNOX AI\n"
        "Project: Intelligent Document Assistant\n"
        "Technology: Python, Streamlit, Ollama, ChromaDB\n"
        "LLM: Qwen 2.5 3B\n"
        "Embedding model: nomic-embed-text\n"
        "Purpose: Local document question answering.",
    )
    doc.save(str(path))
    doc.close()
    return path


def test_playwright_full_ui_workflow(tmp_path: Path):
    pdf_path = _create_qa_pdf(tmp_path / "knox_ui_qa.pdf")
    port = 8502
    proc = subprocess.Popen(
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

    console_errors = []
    try:
        time.sleep(6)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

            # 1. Dashboard
            page.goto(f"http://localhost:{port}", wait_until="networkidle")
            page.get_by_text("Knowledge Intelligence Dashboard").wait_for(timeout=15000)
            page.screenshot(path=str(SCREENSHOT_DIR / "01_dashboard_initial.png"))

            sidebar = page.get_by_test_id("stSidebar")

            # 2. Document Library & PDF Upload
            sidebar.get_by_text("Document Library").click()
            page.get_by_text("Upload PDF Documents").wait_for(timeout=10000)
            file_input = page.locator('input[type="file"]')
            file_input.set_input_files(str(pdf_path))
            page.get_by_role("button", name="Process & Index Uploaded PDFs").click()
            page.get_by_text("knox_ui_qa.pdf").first.wait_for(timeout=30000)
            page.screenshot(path=str(SCREENSHOT_DIR / "02_document_library_indexed.png"))

            # 3. AI Chat
            sidebar.get_by_text("AI Chat").click()
            page.get_by_text("AI Intelligence Chat").wait_for(timeout=10000)
            chat_input = page.get_by_placeholder("Ask a question across your indexed documents...")
            chat_input.fill("What is the project name?")
            chat_input.press("Enter")
            page.get_by_text("Intelligent Document Assistant").first.wait_for(timeout=60000)
            page.screenshot(path=str(SCREENSHOT_DIR / "03_ai_chat_response.png"))

            # 4. Dashboard updated metrics
            sidebar.get_by_text("Dashboard").click()
            page.get_by_text("Knowledge Intelligence Dashboard").wait_for(timeout=10000)
            page.screenshot(path=str(SCREENSHOT_DIR / "04_dashboard_updated.png"))

            # 5. Remaining pages navigation
            for nav_label, heading in [
                ("Document Comparison", "Document Comparison"),
                ("Conflict Detection", "Conflict Detection"),
                ("Knowledge Graph", "Knowledge Graph"),
                ("Insights & Reports", "Insights & Reports"),
                ("Settings", "Settings & Diagnostics"),
            ]:
                sidebar.get_by_text(nav_label).click()
                page.get_by_text(heading).first.wait_for(timeout=10000)

            page.screenshot(path=str(SCREENSHOT_DIR / "05_settings.png"))

            # 6. Clean up test document via UI Delete button
            sidebar.get_by_text("Document Library").click()
            page.get_by_text("knox_ui_qa.pdf").first.wait_for(timeout=10000)
            page.get_by_role("button", name="Delete").first.click()
            time.sleep(2)

            browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    assert len(console_errors) == 0, f"Browser console errors: {console_errors}"

