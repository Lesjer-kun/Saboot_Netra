
import hashlib
import re
from pathlib import Path
from xml.sax.saxutils import escape

from io import BytesIO

from PIL import Image as PILImage

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    Image as PDFImage,
)


def _safe_filename(value):
    """Convert a case number into a safe filename component."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value))
    return cleaned.strip("_") or "case"


def _text(value, default="Not available"):
    """Safely convert values into PDF-friendly text."""
    if value is None or value == "":
        value = default
    return escape(str(value))


def _make_table(headers, rows, widths):
    """Create a consistently styled PDF table."""
    data = [[Paragraph(f"<b>{_text(h)}</b>", _make_styles()["table"]) for h in headers]]

    for row in rows:
        data.append([
            Paragraph(_text(value), _make_styles()["table"])
            for value in row
        ])

    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#26364A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C2CC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F4F7")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _make_styles():
    styles = getSampleStyleSheet()

    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontSize=18,
            leading=23,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#172B45"),
            spaceAfter=12,
        ),
        "heading": ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#26364A"),
            spaceBefore=12,
            spaceAfter=7,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=13,
            spaceAfter=5,
        ),
        "table": ParagraphStyle(
            "TableText",
            parent=styles["BodyText"],
            fontSize=7,
            leading=9,
            wordWrap="CJK",
        ),
    }

def _make_recovered_thumbnail(image_path):
    """
    Create a small PDF thumbnail from a recovered JPEG.

    Missing or invalid images must never prevent report generation.
    """
    if image_path is None:
        return None

    try:
        with PILImage.open(image_path) as source:
            source.load()

            thumbnail = source.convert("RGB")
            thumbnail.thumbnail(
                (640, 360),
                PILImage.Resampling.LANCZOS,
            )

            width_px, height_px = thumbnail.size

            buffer = BytesIO()
            thumbnail.save(
                buffer,
                format="JPEG",
                quality=85,
            )
            buffer.seek(0)

    except (OSError, ValueError):
        return None

    max_width = 65 * mm
    max_height = 45 * mm

    scale = min(
        max_width / width_px,
        max_height / height_px,
    )

    pdf_image = PDFImage(
        buffer,
        width=width_px * scale,
        height=height_px * scale,
    )

    # Keep the in-memory image available until ReportLab builds the PDF.
    pdf_image._saboot_buffer = buffer

    return pdf_image


def build_case_report(
    case_data,
    evidence_items,
    custody_blocks,
    output_path,
    recovered_jpeg_path=None,
):
    """
    Generate a case PDF using supplied data.

    Returns:
        tuple: (PDF path, SHA-256 hex digest)
    """
    case_number = case_data.get("case_number", "UNKNOWN")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    styles = _make_styles()
    story = []

    story.append(Paragraph(
        "SABOOT NETRA<br/>FORENSIC CASE REPORT",
        styles["title"],
    ))

    story.append(Paragraph("Case Information", styles["heading"]))

    case_rows = [
        ["Case Number", _text(case_number)],
        ["Investigator", _text(case_data.get("investigator"))],
        ["Organization", _text(case_data.get("organization"))],
        ["Report Date", _text(case_data.get("report_date"))],
    ]

    for label, value in case_rows:
        story.append(Paragraph(
            f"<b>{label}:</b> {value}",
            styles["body"],
        ))

    story.append(Paragraph("Evidence Register", styles["heading"]))

    evidence_rows = []

    for item in evidence_items:
        evidence_rows.append([
            item.get("filename"),
            item.get("size_bytes"),
            item.get("vendor"),
            item.get("hash_sha256"),
            item.get("hash_md5"),
            "Yes" if item.get("is_read_only") else "No",
            item.get("integrity_status", "UNAVAILABLE"),
            item.get("first_mutated_offset") or "N/A",
        ])

    story.append(_make_table(
        [
            "Filename",
            "Size (bytes)",
            "Vendor",
            "SHA-256",
            "MD5",
            "Read-only",
            "Integrity",
            "First Difference",
        ],
        evidence_rows,
        [
            29 * mm,
            14 * mm,
            17 * mm,
            35 * mm,
            24 * mm,
            14 * mm,
            27 * mm,
            20 * mm,
        ],
    ))

    # Include a recovered JPEG thumbnail only when a valid image exists.
    thumbnail = _make_recovered_thumbnail(recovered_jpeg_path)

    if thumbnail is not None:
        story.append(Paragraph(
            "Recovered JPEG Thumbnail",
            styles["heading"],
        ))
        story.append(thumbnail)
        story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Chain of Custody", styles["heading"]))

    custody_rows = []
    for block in custody_blocks:
        custody_rows.append([
            block.get("block_index"),
            block.get("action"),
            block.get("actor"),
            block.get("timestamp"),
            block.get("current_hash"),
        ])

    story.append(_make_table(
        ["Block", "Action", "Actor", "Timestamp", "Current Hash"],
        custody_rows,
        [12 * mm, 27 * mm, 23 * mm, 39 * mm, 66 * mm],
    ))

    story.append(Paragraph(
        "Section 65B Certificate (Project Template)",
        styles["heading"],
    ))

    certificate = (
        "This report contains electronic records and forensic information "
        "processed by the Saboot Netra platform. The evidence entries include "
        "the available integrity hashes and read-only status recorded by the "
        "system. The chain-of-custody section records the custody events "
        "provided to the report generator. This project template is intended "
        "for examination and documentation purposes; it must be reviewed and "
        "completed by the responsible examiner before any formal use."
    )
    story.append(Paragraph(certificate, styles["body"]))

    story.append(Spacer(1, 15 * mm))

    signature = [
        ["Examiner Name:", _text(case_data.get("examiner_name"))],
        ["Signature:", "________________________________"],
        ["Date:", _text(case_data.get("report_date"))],
    ]

    story.append(KeepTogether([
        Paragraph("Examiner Declaration", styles["heading"]),
        _make_table(
            ["Field", "Details"],
            signature,
            [45 * mm, 115 * mm],
        ),
    ]))

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"Saboot Netra - {case_number}",
        author="Saboot Netra",
    )

    document.build(story)

    # Hash the completed PDF, not the source data.
    digest = hashlib.sha256(output_path.read_bytes()).hexdigest()

    return str(output_path), digest
