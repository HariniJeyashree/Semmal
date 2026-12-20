"""Reusable ATS-friendly Markdown-to-A4 PDF resume builder."""

import re
from typing import Dict
from fpdf import FPDF
from fpdf.enums import XPos, YPos


class ResumePDF(FPDF):
    """Custom FPDF layout tuned for clean single-page A4 ATS resumes."""

    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_margins(12.7, 12.7, 12.7)  # 0.5 inches = 12.7mm
        self.set_auto_page_break(auto=True, margin=12.7)

    def add_name(self, text: str) -> None:
        self.set_font("helvetica", "B", 24)
        self.cell(0, 10, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
        self.ln(2)

    def add_contact(self, text: str) -> None:
        self.set_font("helvetica", "", 10)
        clean_text = re.sub(r"\s*\|\s*", " | ", text.strip())
        self.cell(0, 5, clean_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
        self.ln(6)

    def add_heading(self, text: str) -> None:
        self.ln(4)
        self.set_font("helvetica", "B", 14)
        self.set_text_color(40, 40, 40)
        self.cell(0, 8, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        x = self.get_x()
        y = self.get_y()
        self.set_line_width(0.3)
        self.set_draw_color(150, 150, 150)
        self.line(x, y, x + 185, y)
        self.ln(3)
        self.set_text_color(0, 0, 0)

    def add_subheading(self, text: str) -> None:
        self.ln(2)
        self.set_x(self.l_margin)
        self.set_font("helvetica", "B", 11)
        self.multi_cell(0, 6, text)
        self.ln(1)

    def add_body_text(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("helvetica", "", 10.5)
        self.multi_cell(0, 5, text)
        self.ln(1)

    def add_bullet(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("helvetica", "", 10.5)
        bullet = chr(149)
        self.text(self.get_x() + 2, self.get_y() + 3.5, bullet)
        self.set_x(self.l_margin + 6)
        self.multi_cell(0, 5, text)
        self.set_x(self.l_margin)
        self.ln(1)

    def add_skill_line(self, bold_part: str, regular_part: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("helvetica", "B", 10.5)
        self.write(5, bold_part + " ")
        self.set_font("helvetica", "", 10.5)
        self.write(5, regular_part)
        self.ln(6)


class ResumePDFBuilder:
    """Converts structured Markdown resume content into A4 PDF bytes."""

    UNICODE_REPLACEMENTS: Dict[str, str] = {
        "—": "-",
        "–": "-",
        "”": '"',
        "“": '"',
        "’": "'",
        "‘": "'",
        "…": "...",
        "•": "-",
        "✓": "-",
        "✔": "-",
    }

    @classmethod
    def sanitize_latin1(cls, text: str) -> str:
        """Replace common smart typography with latin-1 safe ASCII equivalents."""
        sanitized = text
        for search, replace in cls.UNICODE_REPLACEMENTS.items():
            sanitized = sanitized.replace(search, replace)
        return sanitized.encode("latin-1", errors="replace").decode("latin-1")

    def build(self, markdown_text: str) -> bytes:
        """Render Markdown resume text to PDF bytes."""
        if not markdown_text or not markdown_text.strip():
            raise ValueError("Resume markdown content cannot be empty.")

        safe_markdown = self.sanitize_latin1(markdown_text)
        pdf = ResumePDF()
        pdf.add_page()

        is_first_line = True
        in_skills = False

        for raw_line in safe_markdown.split("\n"):
            line = raw_line.strip()
            if not line:
                continue

            if line.startswith("# ") and is_first_line:
                pdf.add_name(line[2:].strip())
                is_first_line = False
                continue

            is_first_line = False

            if line.startswith("## "):
                heading = line[3:].strip()
                pdf.add_heading(heading)
                in_skills = heading.lower() == "skills"
                continue

            if line.startswith("### "):
                pdf.add_subheading(line[4:].strip())
                continue

            if line.startswith("- ") or line.startswith("* "):
                content = line[2:].strip().replace("**", "")
                pdf.add_bullet(content)
                continue

            if "|" in line and "##" not in line and pdf.get_y() < 40:
                pdf.add_contact(line)
                continue

            if in_skills:
                match = re.match(r"^\*\*(.*?)\*\*\s*[:\-]?\s*(.*)$", line)
                if match:
                    pdf.add_skill_line(match.group(1) + ":", match.group(2))
                    continue

            if line.startswith("**") and line.endswith("**"):
                pdf.add_subheading(line.replace("**", ""))
                continue

            clean_text = line.replace("**", "").replace("*", "")
            pdf.add_body_text(clean_text)

        return bytes(pdf.output())


default_pdf_builder = ResumePDFBuilder()


def generate_resume_pdf(markdown_text: str) -> bytes:
    """Backward-compatible wrapper around ResumePDFBuilder."""
    return default_pdf_builder.build(markdown_text)
