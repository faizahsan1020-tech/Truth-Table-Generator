"""
Export utilities: CSV and PDF generation for truth tables.
"""

import csv
import io
from typing import List, Dict
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                 Paragraph, Spacer, HRFlowable)
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def export_csv(variables: List[str], rows: List[Dict], expression: str) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([f"Truth Table: {expression}"])
    writer.writerow([])
    writer.writerow(variables + ['Output'])
    for row in rows:
        writer.writerow([row['inputs'][v] for v in variables] + [row['output']])
    return output.getvalue()


def export_pdf(variables: List[str], rows: List[Dict], expression: str,
               sop: str = '', pos: str = '', minterms: List[int] = None,
               maxterms: List[int] = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Title'],
        fontSize=20, spaceAfter=6,
        textColor=colors.HexColor('#1a1a2e')
    )
    heading_style = ParagraphStyle(
        'Heading', parent=styles['Heading2'],
        fontSize=13, spaceBefore=12, spaceAfter=4,
        textColor=colors.HexColor('#16213e')
    )
    body_style = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontSize=10, spaceAfter=4
    )
    mono_style = ParagraphStyle(
        'Mono', parent=styles['Normal'],
        fontSize=10, fontName='Courier',
        backColor=colors.HexColor('#f0f4ff'),
        spaceAfter=4
    )

    story = []

    # Title
    story.append(Paragraph("Discrete Mathematics", title_style))
    story.append(Paragraph("Truth Table Analysis Report", heading_style))
    story.append(HRFlowable(width="100%", thickness=2,
                             color=colors.HexColor('#4361ee')))
    story.append(Spacer(1, 12))

    # Expression
    story.append(Paragraph("Boolean Expression:", heading_style))
    story.append(Paragraph(f"  {expression}", mono_style))
    story.append(Spacer(1, 8))

    # Truth Table
    story.append(Paragraph("Truth Table:", heading_style))

    header = variables + ['f(' + ','.join(variables) + ')']
    data = [header]
    for row in rows:
        r = [str(row['inputs'][v]) for v in variables] + [str(row['output'])]
        data.append(r)

    col_width = min(3.5 * cm, (17 * cm) / len(header))
    t = Table(data, colWidths=[col_width] * len(header))
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4361ee')),
        ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
        ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0, 0), (-1, -1), 10),
        ('ALIGN',      (0, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.HexColor('#f8f9ff'), colors.HexColor('#eef1ff')]),
        ('GRID',       (0, 0), (-1, -1), 0.5, colors.HexColor('#c0c8ff')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.white, colors.HexColor('#f0f4ff')]),
        # Highlight output column
        ('BACKGROUND', (-1, 1), (-1, -1), colors.HexColor('#fff0e0')),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))

    # Canonical forms
    if sop or pos:
        story.append(Paragraph("Canonical Forms:", heading_style))
        if sop:
            story.append(Paragraph(f"Sum of Products (SOP):", body_style))
            story.append(Paragraph(f"  {sop}", mono_style))
        if pos:
            story.append(Paragraph(f"Product of Sums (POS):", body_style))
            story.append(Paragraph(f"  {pos}", mono_style))
        story.append(Spacer(1, 8))

    if minterms is not None:
        story.append(Paragraph("Minterms & Maxterms:", heading_style))
        story.append(Paragraph(
            f"Minterms (where f=1): {{{', '.join(map(str, minterms))}}}", body_style))
        story.append(Paragraph(
            f"Maxterms (where f=0): {{{', '.join(map(str, maxterms or []))}}}", body_style))
        story.append(Paragraph(
            f"Σm notation: Σm({', '.join(map(str, minterms))})", mono_style))

    doc.build(story)
    return buffer.getvalue()
