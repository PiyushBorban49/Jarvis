"""
Sandbox Evolution Engine
Detects capability gaps and proposes new tools/scripts for Jarvis to expand its own abilities.
"""
from typing import Dict, Optional, List
from datetime import datetime
from utils.logging_config import logger


class SandboxEvolution:
    """Detects when Jarvis lacks a capability and proposes solutions."""

    # Known capability gaps that can be auto-proposed
    TOOL_PROPOSALS = {
        "pdf_reader": {
            "name": "PDF Reader",
            "trigger_keywords": ["read pdf", "extract pdf", "parse pdf", "open pdf"],
            "description": "Extract text and data from PDF files",
            "packages": ["PyPDF2", "pdfplumber"],
            "code_template": '''
import pdfplumber

def extract_pdf_text(file_path: str) -> str:
    """Extract all text from a PDF file."""
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text += page.extract_text() or ""
    return text
'''
        },
        "image_ocr": {
            "name": "Image OCR",
            "trigger_keywords": ["read text from image", "ocr", "extract text from photo"],
            "description": "Extract text from images using OCR",
            "packages": ["pytesseract", "Pillow"],
            "code_template": '''
from PIL import Image
import pytesseract

def extract_text_from_image(image_path: str) -> str:
    """Extract text from an image using OCR."""
    img = Image.open(image_path)
    return pytesseract.image_to_string(img)
'''
        },
        "qr_generator": {
            "name": "QR Code Generator",
            "trigger_keywords": ["generate qr", "create qr code", "make qr"],
            "description": "Generate QR codes from text or URLs",
            "packages": ["qrcode", "Pillow"],
            "code_template": '''
import qrcode

def generate_qr(data: str, output_path: str = "qr_output.png") -> str:
    """Generate a QR code image from data."""
    qr = qrcode.make(data)
    qr.save(output_path)
    return f"QR code saved to {output_path}"
'''
        },
        "excel_handler": {
            "name": "Excel Handler",
            "trigger_keywords": ["read excel", "write excel", "spreadsheet", "xlsx"],
            "description": "Read and write Excel spreadsheet files",
            "packages": ["openpyxl", "pandas"],
            "code_template": '''
import pandas as pd

def read_excel(file_path: str) -> str:
    """Read an Excel file and return summary."""
    df = pd.read_excel(file_path)
    return f"Rows: {len(df)}, Columns: {list(df.columns)}\\n{df.head().to_string()}"

def write_excel(data: dict, output_path: str) -> str:
    """Write data to an Excel file."""
    df = pd.DataFrame(data)
    df.to_excel(output_path, index=False)
    return f"Excel file written to {output_path}"
'''
        },
        "audio_transcriber": {
            "name": "Audio Transcriber",
            "trigger_keywords": ["transcribe audio", "convert speech to text", "transcribe recording"],
            "description": "Transcribe audio files to text",
            "packages": ["openai-whisper", "torch"],
            "code_template": '''
import whisper

def transcribe_audio(file_path: str, model_size: str = "base") -> str:
    """Transcribe an audio file using Whisper."""
    model = whisper.load_model(model_size)
    result = model.transcribe(file_path)
    return result["text"]
'''
        },
        "web_scraper": {
            "name": "Web Scraper",
            "trigger_keywords": ["scrape website", "extract data from site", "crawl page"],
            "description": "Structured web scraping with data extraction",
            "packages": ["beautifulsoup4", "requests"],
            "code_template": '''
import requests
from bs4 import BeautifulSoup

def scrape_page(url: str, selector: str = None) -> str:
    """Scrape and extract text from a web page."""
    resp = requests.get(url, timeout=10)
    soup = BeautifulSoup(resp.text, "html.parser")
    if selector:
        elements = soup.select(selector)
        return "\\n".join(el.get_text(strip=True) for el in elements)
    return soup.get_text(strip=True)[:5000]
'''
        },
    }

    def __init__(self):
        self._proposals_log: List[Dict] = []

    def detect_capability_gap(self, query: str, response: str = "") -> Optional[Dict]:
        """
        Check if the query or response indicates a missing capability.
        Returns a tool proposal if a gap is detected, else None.
        """
        q_lower = query.lower()
        resp_lower = (response or "").lower()
        
        combined = f"{q_lower} {resp_lower}"

        for tool_id, tool_info in self.TOOL_PROPOSALS.items():
            for trigger in tool_info["trigger_keywords"]:
                if trigger in combined:
                    proposal = self._build_proposal(tool_id, tool_info, query)
                    self._proposals_log.append(proposal)
                    logger.info(f"[Sandbox Evolution] Capability gap detected: {tool_info['name']}")
                    return proposal

        # Check for generic indicators of missing capability
        if any(phrase in resp_lower for phrase in [
            "i don't have the ability",
            "i cannot currently",
            "this feature is not available",
            "not implemented",
            "i lack the tool"
        ]):
            return {
                "type": "generic_gap",
                "query": query,
                "response_hint": response[:200],
                "suggestion": "Sir, I've identified a capability gap. I can design a custom solution if you provide more details about the desired functionality.",
                "timestamp": datetime.now().isoformat()
            }

        return None

    def propose_tool(self, query: str) -> Optional[Dict]:
        """Explicitly search for a tool proposal matching the query."""
        return self.detect_capability_gap(query)

    def _build_proposal(self, tool_id: str, tool_info: Dict, query: str) -> Dict:
        """Build a structured tool proposal."""
        return {
            "type": "tool_proposal",
            "tool_id": tool_id,
            "name": tool_info["name"],
            "description": tool_info["description"],
            "packages_required": tool_info["packages"],
            "install_command": f"pip install {' '.join(tool_info['packages'])}",
            "code": tool_info["code_template"].strip(),
            "triggered_by": query[:100],
            "timestamp": datetime.now().isoformat(),
            "jarvis_message": (
                f"Sir, I don't currently have {tool_info['name']} capabilities, "
                f"but I've designed a solution. With your approval, I can install "
                f"{', '.join(tool_info['packages'])} and deploy the following module. "
                f"Shall I proceed?"
            ),
        }

    def get_proposals_history(self) -> List[Dict]:
        """Return all proposals made in this session."""
        return self._proposals_log

    def clear_proposals(self):
        """Clear the proposals log."""
        self._proposals_log = []


# Singleton
sandbox_evolution = SandboxEvolution()
