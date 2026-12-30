
from pathlib import Path
import csv
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    LongTable,
    TableStyle,
    PageBreak,
)

# ==================================================
# 1. CONFIGURATION
# ==================================================

router = APIRouter()

PROJECT_DIR = Path(__file__).resolve().parents[2]

REPORTS = {
    "overall-comparison": {
        "title": "Overall Algorithm Comparison",
        "filename": "algorithm_comparison.csv",
        "output": "DataShield_Overall_Comparison.pdf",
        "columns": [
            "algorithm",
            "common_images",
            "mean_encryption_time_seconds",
            "mean_decryption_time_seconds",
            "mean_encryption_throughput_MB_s",
            "mean_decryption_throughput_MB_s",
            "mean_overhead_bytes",
            "verification_rate_percent",
        ],
    },
    "per-image": {
        "title": "Per-Image Experimental Results",
        "filename": "algorithm_per_image.csv",
        "output": "DataShield_Per_Image_Results.pdf",
        "columns": [
            "algorithm",
            "filename",
            "measurements",
            "mean_encryption_time_seconds",
            "mean_decryption_time_seconds",
            "mean_encryption_throughput_MB_s",
            "mean_decryption_throughput_MB_s",
            "overhead_bytes",
            "verified_measurements",
        ],
    },
    "aes-trials": {
        "title": "AES-256-GCM Trial Results",
        "filename": "aes_trial_results_improved.csv",
        "output": "DataShield_AES_Trials.pdf",
        "columns": [
            "filename",
            "trial",
            "operations_per_trial",
            "average_encryption_time_seconds",
            "average_decryption_time_seconds",
            "encryption_throughput_MB_s",
            "decryption_throughput_MB_s",
            "verified",
        ],
    },
    "chacha-trials": {
        "title": "ChaCha20-Poly1305 Trial Results",
        "filename": "chacha_trial_results_improved.csv",
        "output": "DataShield_ChaCha_Trials.pdf",
        "columns": [
            "filename",
            "trial",
            "operations_per_trial",
            "average_encryption_time_seconds",
            "average_decryption_time_seconds",
            "encryption_throughput_MB_s",
            "decryption_throughput_MB_s",
            "verified",
        ],
    },
    "ascon-trials": {
        "title": "ASCON-AEAD128 Trial Results",
        "filename": "ascon_trial_results_improved.csv",
        "output": "DataShield_ASCON_Trials.pdf",
        "columns": [
            "filename",
            "trial",
            "operations_per_trial",
            "average_encryption_time_seconds",
            "average_decryption_time_seconds",
            "encryption_throughput_MB_s",
            "decryption_throughput_MB_s",
            "verified",
        ],
    },
    "lightweight-trials": {
        "title": "Lightweight Image Encryption Trial Results",
        "filename": "lightweight_trial_results_improved.csv",
        "output": "DataShield_Lightweight_Trials.pdf",
        "columns": [
            "filename",
            "trial",
            "operations_per_trial",
            "average_encryption_time_seconds",
            "average_decryption_time_seconds",
            "encryption_throughput_MB_s",
            "decryption_throughput_MB_s",
            "key_generation_time_seconds",
            "context_initialization_time_seconds",
            "verified",
        ],
    },
}


# ==================================================
# 2. READ CSV DATA
# ==================================================

def read_report_csv(filename):
    file_path = PROJECT_DIR / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Required CSV file not found: {filename}",
        )

    try:
        with file_path.open(
            "r",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            return list(csv.DictReader(file))

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read {filename}: {error}",
        )


# ==================================================
# 3. PDF FORMATTING
# ==================================================

def format_value(value):
    if value is None or value == "":
        return "-"

    try:
        number = float(value)

        if number.is_integer():
            return str(int(number))

        return f"{number:.6f}"

    except (ValueError, TypeError):
        return str(value)


def make_pdf(title, rows, columns, source_filename):
    buffer = io.BytesIO()

    page_size = landscape(A4)

    document = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=17 * mm,
        bottomMargin=17 * mm,
        title=title,
        author="DataShield Research",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=19,
        leading=23,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#115DA4"),
        spaceAfter=7,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#555555"),
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#115DA4"),
        spaceBefore=10,
        spaceAfter=6,
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
    )

    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["BodyText"],
        fontSize=6.5,
        leading=8,
        wordWrap="CJK",
    )

    header_style = ParagraphStyle(
        "TableHeader",
        parent=cell_style,
        textColor=colors.white,
        fontName="Helvetica-Bold",
    )

    story = []

    story.append(Paragraph("DataShield Research", subtitle_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(title, title_style))
    story.append(
        Paragraph(
            "Image Encryption Algorithm Performance Evaluation",
            subtitle_style,
        )
    )
    story.append(Spacer(1, 12))

    # Report overview
    story.append(Paragraph("Report Overview", heading_style))

    overview = (
        f"This report presents experimental measurements from "
        f"<b>{source_filename}</b>. "
        f"It contains <b>{len(rows)}</b> recorded data rows. "
        "The original experimental CSV data is used without modification."
    )

    story.append(Paragraph(overview, body_style))
    story.append(Spacer(1, 8))

    if not rows:
        story.append(
            Paragraph("No experimental records were found.", body_style)
        )
    else:
        story.append(Paragraph("Experimental Results", heading_style))

        header = [
            Paragraph(column.replace("_", " "), header_style)
            for column in columns
        ]

        table_data = [header]

        for row in rows:
            table_data.append([
                Paragraph(
                    format_value(row.get(column, "-")),
                    cell_style,
                )
                for column in columns
            ])

        available_width = page_size[0] - 24 * mm
        column_width = available_width / len(columns)

        results_table = LongTable(
            table_data,
            colWidths=[column_width] * len(columns),
            repeatRows=1,
            hAlign="LEFT",
        )

        results_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#115DA4")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35,
                 colors.HexColor("#D5DDE5")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                    colors.white,
                    colors.HexColor("#F1F5F9"),
                ]),
            ])
        )

        story.append(results_table)

    story.append(Spacer(1, 12))
    story.append(Paragraph("Understanding the Measurements", heading_style))

    definitions = [
        "<b>Encryption time:</b> Time required to encrypt the input image.",
        "<b>Decryption time:</b> Time required to recover the original image.",
        "<b>Throughput:</b> Amount of processed data per second, in MB/s.",
        "<b>Overhead:</b> Additional storage introduced by the encryption representation; interpretation depends on the implementation.",
        "<b>Verification:</b> Whether decrypted output matched the original input.",
        "<b>Trial:</b> A repeated experimental measurement. Operations per trial are reported separately.",
        "<b>Key generation:</b> Time to generate the Lightweight algorithm's key, measured separately.",
        "<b>Context initialization:</b> Time to initialize the Lightweight algorithm's encryption context, measured separately.",
    ]

    for definition in definitions:
        story.append(Paragraph(
            "â€¢ " + definition,
            body_style,
        ))

    story.append(Spacer(1, 8))

    story.append(Paragraph("Experimental Scope and Limitations", heading_style))

    limitation_text = (
        "These results represent the performance of the tested software "
        "implementations and experimental environment, not pure hardware-independent "
        "algorithm comparisons. AES-256-GCM and ChaCha20-Poly1305 were tested "
        "through Python cryptographic libraries, while ASCON-AEAD128 used a C "
        "reference implementation accessed through Python ctypes. These three "
        "algorithms process raw TIFF file bytes. The Lightweight-Image-Encryption "
        "implementation processes decoded image pixel arrays instead. Therefore, "
        "their throughput, input-size and storage-overhead measurements do not "
        "represent identical workloads and must not be interpreted as a strictly "
        "apples-to-apples ranking. The first three algorithms used 10 trials per "
        "image with 20 operations per trial; the Lightweight implementation used "
        "10 trials per image with one operation per trial. Lightweight key-generation "
        "and context-initialization times were recorded separately and excluded "
        "from its encryption and decryption timings. Its implementation does not "
        "provide an authentication mechanism or authenticated tamper detection. "
        "Successful reconstruction verification is not proof of tamper rejection. "
        "The separately recorded ASCON tampering test should not be treated as a "
        "tampering test of every algorithm."
    )

    story.append(Paragraph(limitation_text, body_style))

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(
            12 * mm,
            9 * mm,
            "DataShield Research | Experimental Report",
        )
        canvas.drawRightString(
            page_size[0] - 12 * mm,
            9 * mm,
            f"Page {doc.page}",
        )
        canvas.restoreState()

    try:
        document.build(
            story,
            onFirstPage=add_page_number,
            onLaterPages=add_page_number,
        )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate PDF: {error}",
        )

    buffer.seek(0)
    return buffer


# ==================================================
# 4. PDF DOWNLOAD ENDPOINTS
# ==================================================

def download_report(report_id):
    config = REPORTS.get(report_id)

    if config is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found.",
        )

    rows = read_report_csv(config["filename"])

    pdf_buffer = make_pdf(
        title=config["title"],
        rows=rows,
        columns=config["columns"],
        source_filename=config["filename"],
    )

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{config["output"]}"'
            )
        },
    )


@router.get("/api/reports/overall-comparison")
def overall_comparison_report():
    return download_report("overall-comparison")


@router.get("/api/reports/per-image")
def per_image_report():
    return download_report("per-image")


@router.get("/api/reports/aes-trials")
def aes_trials_report():
    return download_report("aes-trials")


@router.get("/api/reports/chacha-trials")
def chacha_trials_report():
    return download_report("chacha-trials")


@router.get("/api/reports/ascon-trials")
def ascon_trials_report():
    return download_report("ascon-trials")

@router.get("/api/reports/lightweight-trials")
def lightweight_trials_report():
    return download_report("lightweight-trials")