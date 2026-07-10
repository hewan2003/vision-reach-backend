import base64
from io import BytesIO

from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DR_EXPLANATION = [
    "0: No DR detected",
    "1: Mild DR detected",
    "2: Moderate DR detected",
    "3: Severe DR detected",
    "4: Proliferative DR detected",
]

GLAUCOMA_EXPLANATION = [
    "0: Not suspicious of glaucoma",
    "1: Suspicious of glaucoma",
]

_styles = getSampleStyleSheet()
_TITLE = ParagraphStyle("title", parent=_styles["Title"], fontSize=18, leading=22)
_SECTION = ParagraphStyle("section", parent=_styles["Heading2"], fontSize=13, leading=16, spaceBefore=10)
_NORMAL = ParagraphStyle("normal", parent=_styles["BodyText"], fontSize=9, leading=12)
_SMALL = ParagraphStyle("small", parent=_styles["BodyText"], fontSize=8, leading=10)


def _score_bar(class_index: int, max_class: int, positive: bool) -> Table:
    filled = max(0, min(20, int((class_index / max_class) * 20)))
    cells = [""] * 20
    bar = Table([cells], colWidths=[0.13 * inch] * 20, rowHeights=[0.18 * inch])
    fill_color = rl_colors.salmon if positive else rl_colors.lightgreen
    bar_style = [("BACKGROUND", (i, 0), (i, 0), fill_color if i < filled else rl_colors.whitesmoke) for i in range(20)]
    bar_style += [
        ("GRID", (0, 0), (-1, -1), 0.2, rl_colors.white),
        ("BOX", (0, 0), (-1, -1), 0.4, rl_colors.grey),
    ]
    bar.setStyle(TableStyle(bar_style))
    return bar


def _build_report_bytes(
    *,
    condition_label: str,
    condition_short: str,
    image_path: str,
    class_index: int,
    max_class: int,
    label: str,
    confidence: float,
    recommendation: str,
    outcome_text: str,
    explanation_lines: list[str],
    patient_id: str,
    exam_date: str,
) -> bytes:
    positive = class_index > 0
    color_word = "red" if positive else "green"

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=36, bottomMargin=36)
    story = []

    story.append(Paragraph("VisionReach AI Retinal Screening Report", _TITLE))
    story.append(Paragraph(f"{condition_label} screening support", _NORMAL))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1, color=rl_colors.lightgrey))
    story.append(Spacer(1, 10))

    info_table = Table(
        [
            [Paragraph("<b>Patient information</b>", _NORMAL), "", Paragraph("<b>General information</b>", _NORMAL), ""],
            ["Patient ID", patient_id, "Examination date", exam_date],
            ["Screening type", condition_label, "Processing date", exam_date],
        ],
        colWidths=[1.4 * inch, 1.8 * inch, 1.5 * inch, 1.8 * inch],
    )
    info_table.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (1, 0)),
                ("SPAN", (2, 0), (3, 0)),
                ("TEXTCOLOR", (0, 1), (0, -1), rl_colors.grey),
                ("TEXTCOLOR", (2, 1), (2, -1), rl_colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 12))

    rec_table = Table(
        [
            [
                Paragraph(f"<b>Outcome</b><br/><b>{outcome_text}</b>", _NORMAL),
                Paragraph(f"<b>Recommendation</b><br/><b>{recommendation}</b>", _NORMAL),
            ]
        ],
        colWidths=[3.3 * inch, 3.3 * inch],
    )
    rec_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1.2, rl_colors.deepskyblue),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(rec_table)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Screening Assessment", _SECTION))

    left_content = [
        Paragraph(f"<b>{condition_short} assessment</b>: <font color='{color_word}'>{label}</font>", _NORMAL),
        _score_bar(class_index, max_class, positive),
        Paragraph(f"Score/class: {class_index} / {max_class}", _SMALL),
        Spacer(1, 8),
        Paragraph("<b>Exam quality:</b> good", _NORMAL),
        Spacer(1, 8),
        Image(image_path, width=2.7 * inch, height=2.7 * inch),
    ]

    right_content = [
        Paragraph("<b>AI Results</b>", _NORMAL),
        Spacer(1, 6),
        Table(
            [
                ["Condition", "Prediction", "Confidence"],
                [condition_short, label, f"{confidence:.4f}"],
            ],
            colWidths=[1.0 * inch, 1.6 * inch, 1.0 * inch],
        ),
    ]

    assessment_table = Table([[left_content, right_content]], colWidths=[3.3 * inch, 3.3 * inch])
    assessment_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(assessment_table)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Score explanation", _SECTION))
    story.append(
        Paragraph(f"<b>{condition_label} ({condition_short})</b><br/>" + "<br/>".join(explanation_lines), _SMALL)
    )
    story.append(Spacer(1, 12))

    story.append(Paragraph("Clinical note", _SECTION))
    story.append(
        Paragraph(
            "This report is generated by the VisionReach prototype system. "
            "It is intended for AI-assisted screening support only and is not a final clinical diagnosis. "
            "All positive or suspicious results should be reviewed by a qualified eye-care professional.",
            _SMALL,
        )
    )

    doc.build(story)
    return buffer.getvalue()


def build_dr_report_base64(
    image_path: str, class_index: int, label: str, confidence: float, recommendation: str, patient_id: str, exam_date: str
) -> str:
    outcome_text = "Diabetic Retinopathy detected." if class_index > 0 else "No DR detected."
    report_bytes = _build_report_bytes(
        condition_label="Diabetic Retinopathy",
        condition_short="DR",
        image_path=image_path,
        class_index=class_index,
        max_class=4,
        label=label,
        confidence=confidence,
        recommendation=recommendation,
        outcome_text=outcome_text,
        explanation_lines=DR_EXPLANATION,
        patient_id=patient_id,
        exam_date=exam_date,
    )
    return base64.b64encode(report_bytes).decode("ascii")


def build_glaucoma_report_base64(
    image_path: str, class_index: int, label: str, confidence: float, recommendation: str, patient_id: str, exam_date: str
) -> str:
    outcome_text = "Glaucoma detected." if class_index == 1 else "No Glaucoma detected."
    report_bytes = _build_report_bytes(
        condition_label="Glaucoma",
        condition_short="GLC",
        image_path=image_path,
        class_index=class_index,
        max_class=1,
        label=label,
        confidence=confidence,
        recommendation=recommendation,
        outcome_text=outcome_text,
        explanation_lines=GLAUCOMA_EXPLANATION,
        patient_id=patient_id,
        exam_date=exam_date,
    )
    return base64.b64encode(report_bytes).decode("ascii")
