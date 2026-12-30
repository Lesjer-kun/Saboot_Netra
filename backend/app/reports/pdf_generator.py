
import hashlib
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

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
    Image as PDFImage,
)


def _text(value):
    """Convert a value into safe PDF text."""
    if value is None or value == "":
        return "Not available"
    return escape(str(value))


def _make_styles():
    base = getSampleStyleSheet()

    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontSize=18,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#172B45"),
            spaceAfter=12,
        ),
        "heading": ParagraphStyle(
            "SectionHeading",
            parent=base["Heading2"],
            fontSize=12,
            textColor=colors.HexColor("#26364A"),
            spaceBefore=12,
            spaceAfter=7,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=base["BodyText"],
            fontSize=9,
            leading=13,
        ),
        "table": ParagraphStyle(
            "TableText",
            parent=base["BodyText"],
            fontSize=7,
            leading=9,
            wordWrap="CJK",
        ),
    }


def _make_table(headers, rows, widths, table_style):
    data = [
        [
            Paragraph(f"<b>{_text(header)}</b>", table_style)
            for header in headers
        ]
    ]

    for row in rows:
        data.append([
            Paragraph(_text(value), table_style)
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


def _make_recovered_thumbnail(image_path):
    """Create an optional JPEG thumbnail for the report."""
    if image_path is None:
        return None

    try:
        with PILImage.open(image_path) as source:
            thumbnail = source.convert("RGB")
            thumbnail.thumbnail(
                (640, 360),
                PILImage.Resampling.LANCZOS,
            )

            width, height = thumbnail.size

            buffer = BytesIO()
            thumbnail.save(buffer, format="JPEG", quality=85)
            buffer.seek(0)

    except (OSError, ValueError):
        return None

    scale = min(
        (65 * mm) / width,
        (45 * mm) / height,
    )

    image = PDFImage(
        buffer,
        width=width * scale,
        height=height * scale,
    )

    image._saboot_buffer = buffer

    return image


def build_case_report(
    case_data,
    evidence_items,
    custody_blocks,
    output_path,
    recovered_jpeg_path=None,
):
    """Generate a Section 65B case report and return its SHA-256."""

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

    # Evidence register: exactly the six fields required by Part 8.
    story.append(Paragraph("Evidence Register", styles["heading"]))

    evidence_rows = [
        [
            item.get("filename"),
            item.get("size_bytes"),
            item.get("vendor"),
            item.get("hash_sha256"),
            item.get("hash_md5"),
            "Yes" if item.get("is_read_only") else "No",
        ]
        for item in evidence_items
    ]

    story.append(_make_table(
        [
            "Filename",
            "Size (bytes)",
            "Vendor",
            "SHA-256",
            "MD5",
            "Read-only",
        ],
        evidence_rows,
        [31 * mm, 17 * mm, 21 * mm, 44 * mm, 43 * mm, 24 * mm],
        styles["table"],
    ))

    thumbnail = _make_recovered_thumbnail(recovered_jpeg_path)

    if thumbnail is not None:
        story.append(Paragraph(
            "Recovered JPEG Thumbnail",
            styles["heading"],
        ))
        story.append(thumbnail)
        story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Chain of Custody", styles["heading"]))

    custody_rows = [
        [
            block.get("block_index"),
            block.get("action"),
            block.get("actor"),
            block.get("timestamp"),
            block.get("current_hash"),
        ]
        for block in custody_blocks
    ]

    story.append(_make_table(
        ["Block", "Action", "Actor", "Timestamp", "Current Hash"],
        custody_rows,
        [12 * mm, 27 * mm, 23 * mm, 42 * mm, 76 * mm],
        styles["table"],
    ))

    story.append(Paragraph(
        "Section 65B Certificate (Project Template)",
        styles["heading"],
    ))

    examiner = case_data.get("examiner_name") or case_data.get("investigator")

    certificate = (
        "This report contains electronic records and forensic information "
        "processed by the Saboot Netra platform. The evidence register "
        "contains the recorded file hashes and read-only status. The custody "
        "table contains the recorded chain-of-custody entries. The responsible "
        "examiner must review and complete this certificate before formal use."
    )

    story.append(Paragraph(certificate, styles["body"]))
    story.append(Paragraph(
        f"<b>Examiner:</b> {_text(examiner)}",
        styles["body"],
    ))

    signature_rows = [
        ["Signature", "________________________________"],
        ["Date", _text(case_data.get("report_date"))],
    ]

    story.append(Paragraph(
        "Examiner Declaration",
        styles["heading"],
    ))

    story.append(_make_table(
        ["Field", "Details"],
        signature_rows,
        [45 * mm, 135 * mm],
        styles["table"],
    ))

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

    digest = hashlib.sha256(output_path.read_bytes()).hexdigest()

    return str(output_path), digest
