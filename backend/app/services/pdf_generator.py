import datetime
import hashlib
import io
import logging
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)


class NumberedCanvas(canvas.Canvas):
    """Canvas wrapper that calculates total page count and adds running header/footer."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int) -> None:
        if self._pageNumber == 1:
            # Suppress header/footer on cover page
            return

        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#475569"))

        # Header line & text
        self.drawString(54, 750, "InvestiGraph AI — Investigation Intelligence Report")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)

        # Footer line & text
        self.line(54, 50, 558, 50)
        self.drawString(54, 38, "CONFIDENTIAL — Internal Investigation Use Only")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 38, page_str)
        self.restoreState()


class PDFReportGenerator:
    """Generates professional, evidence-grounded PDF investigation reports."""

    def generate_pdf(self, snapshot: dict[str, Any]) -> tuple[bytes, str]:
        """Render snapshot dict into PDF bytes and compute SHA-256 report hash."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )

        styles = getSampleStyleSheet()

        # Custom Palette
        c_primary = colors.HexColor("#0f172a")     # Slate 900
        c_navy = colors.HexColor("#1e293b")        # Slate 800
        c_accent = colors.HexColor("#0284c7")      # Sky 600
        c_muted = colors.HexColor("#64748b")       # Slate 500
        c_light = colors.HexColor("#f8fafc")       # Slate 50
        c_border = colors.HexColor("#e2e8f0")      # Slate 200
        c_warn = colors.HexColor("#b45309")        # Amber 700
        c_warn_bg = colors.HexColor("#fef3c7")     # Amber 100

        # Custom Paragraph Styles
        title_style = ParagraphStyle(
            "CoverTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=32,
            textColor=c_primary,
            alignment=0,
            spaceAfter=12,
        )
        subtitle_style = ParagraphStyle(
            "CoverSubTitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=14,
            leading=18,
            textColor=c_accent,
            spaceAfter=24,
        )
        h1_style = ParagraphStyle(
            "Heading1_Custom",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=c_navy,
            spaceBefore=16,
            spaceAfter=8,
            keepWithNext=True,
        )
        h2_style = ParagraphStyle(
            "Heading2_Custom",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=c_accent,
            spaceBefore=10,
            spaceAfter=4,
            keepWithNext=True,
        )
        body_style = ParagraphStyle(
            "Body_Custom",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=c_navy,
            spaceAfter=6,
        )
        caption_style = ParagraphStyle(
            "Caption_Custom",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8,
            leading=11,
            textColor=c_muted,
            alignment=1,
            spaceAfter=8,
        )
        warn_style = ParagraphStyle(
            "Warning_Custom",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=13,
            textColor=c_warn,
            spaceAfter=6,
        )
        table_cell_style = ParagraphStyle(
            "TableCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=c_navy,
        )
        table_header_style = ParagraphStyle(
            "TableHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=colors.white,
        )

        elements = []

        # ----------------------------------------------------
        # SECTION 1: COVER PAGE
        # ----------------------------------------------------
        elements.append(Spacer(1, 40))
        elements.append(Paragraph("InvestiGraph AI", subtitle_style))
        elements.append(Paragraph("Investigation Intelligence Report", title_style))
        elements.append(HRFlowable(width="100%", thickness=2, color=c_accent, spaceBefore=0, spaceAfter=20))

        case_info = snapshot.get("case_overview", {})
        report_meta = snapshot.get("report_meta", {})

        cover_meta_data = [
            [Paragraph("<b>Case ID:</b>", body_style), Paragraph(str(case_info.get("case_number", "N/A")), body_style)],
            [Paragraph("<b>Case Name:</b>", body_style), Paragraph(str(case_info.get("name", "N/A")), body_style)],
            [Paragraph("<b>Report ID:</b>", body_style), Paragraph(str(report_meta.get("report_id", "N/A")), body_style)],
            [Paragraph("<b>Version:</b>", body_style), Paragraph(f"v{report_meta.get('version', 1)}", body_style)],
            [Paragraph("<b>Generated Date:</b>", body_style), Paragraph(str(report_meta.get("generated_at", "N/A")), body_style)],
            [Paragraph("<b>Generated By:</b>", body_style), Paragraph(str(report_meta.get("generated_by", "System Analyst")), body_style)],
            [Paragraph("<b>Classification:</b>", body_style), Paragraph("INTERNAL INVESTIGATION USE ONLY", body_style)],
        ]
        cover_table = Table(cover_meta_data, colWidths=[130, 374])
        cover_table.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, c_border),
            ])
        )
        elements.append(cover_table)
        elements.append(Spacer(1, 30))

        # Stale Graph Banner on Cover Page if graph is stale
        graph_data = snapshot.get("graph_overview", {})
        if graph_data.get("is_stale", False):
            stale_box = Table(
                [[Paragraph("⚠️ <b>WARNING: STALE GRAPH PROJECTION</b><br/>Graph projection is stale. This generated report may not reflect the latest uploaded evidence records.", warn_style)]],
                colWidths=[504],
            )
            stale_box.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), c_warn_bg),
                    ("BOX", (0, 0), (-1, -1), 1, c_warn),
                    ("PADDING", (0, 0), (-1, -1), 10),
                ])
            )
            elements.append(stale_box)
            elements.append(Spacer(1, 20))

        elements.append(PageBreak())

        # ----------------------------------------------------
        # SECTION 2: EXECUTIVE SUMMARY
        # ----------------------------------------------------
        elements.append(Paragraph("1. Executive Summary", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        summary_text = (
            f"This investigation intelligence report synthesizes all active evidence, resolved entities, "
            f"graph topologies, structural analytics, transaction patterns, and machine learning anomaly detection "
            f"for Case <b>{case_info.get('case_number', '')} ({case_info.get('name', '')})</b>.<br/><br/>"
            f"<b>Key Case Volume Metrics:</b><br/>"
            f"• Evidence Files Uploaded: <b>{snapshot.get('evidence_count', 0)}</b><br/>"
            f"• Canonical Resolved Entities: <b>{snapshot.get('entity_count', 0)}</b><br/>"
            f"• Graph Relationships Projected: <b>{graph_data.get('relationship_count', 0)}</b><br/>"
            f"• ML Anomaly Analysis Records: <b>{snapshot.get('anomaly_overview', {}).get('total_scored', 0)}</b>"
        )
        elements.append(Paragraph(summary_text, body_style))
        elements.append(Spacer(1, 10))

        ai_summary = snapshot.get("ai_summary", {})
        if ai_summary.get("text"):
            ai_title = "AI-Assisted Analytical Summary (Grounded)" if ai_summary.get("available") else "AI Analysis Notice"
            ai_box = Table(
                [[
                    Paragraph(f"<b>{ai_title}:</b>", h2_style),
                ], [
                    Paragraph(ai_summary.get("text", "").replace("\n", "<br/>"), body_style),
                ]],
                colWidths=[504],
            )
            ai_box.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), c_light),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ])
            )
            elements.append(ai_box)
            elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 3: CASE OVERVIEW
        # ----------------------------------------------------
        elements.append(Paragraph("2. Case Overview", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        overview_grid = [
            [Paragraph("<b>Case ID:</b>", body_style), Paragraph(str(case_info.get("case_number", "")), body_style),
             Paragraph("<b>Priority:</b>", body_style), Paragraph(str(case_info.get("priority", "")), body_style)],
            [Paragraph("<b>Case Name:</b>", body_style), Paragraph(str(case_info.get("name", "")), body_style),
             Paragraph("<b>Status:</b>", body_style), Paragraph(str(case_info.get("status", "")), body_style)],
            [Paragraph("<b>Investigation Type:</b>", body_style), Paragraph(str(case_info.get("investigation_type", "GENERAL")), body_style),
             Paragraph("<b>Created At:</b>", body_style), Paragraph(str(case_info.get("created_at", "")), body_style)],
        ]
        t_overview = Table(overview_grid, colWidths=[100, 152, 100, 152])
        t_overview.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BACKGROUND", (0, 0), (-1, -1), c_light),
                ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
            ])
        )
        elements.append(t_overview)
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 4: EVIDENCE INVENTORY
        # ----------------------------------------------------
        elements.append(Paragraph("3. Evidence Inventory", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        evidence_list = snapshot.get("evidence_inventory", [])
        if evidence_list:
            evd_rows = [[
                Paragraph("Evidence ID", table_header_style),
                Paragraph("Filename", table_header_style),
                Paragraph("Source Type", table_header_style),
                Paragraph("Records", table_header_style),
                Paragraph("Status", table_header_style),
                Paragraph("SHA-256 Hash", table_header_style),
            ]]
            for ev in evidence_list[:15]:
                sha_str = str(ev.get("sha256_hash", ""))
                short_sha = f"{sha_str[:8]}...{sha_str[-8:]}" if len(sha_str) > 16 else sha_str
                evd_rows.append([
                    Paragraph(str(ev.get("evidence_id", "")), table_cell_style),
                    Paragraph(str(ev.get("filename", "")), table_cell_style),
                    Paragraph(str(ev.get("source_type", "")), table_cell_style),
                    Paragraph(str(ev.get("records_count", 0)), table_cell_style),
                    Paragraph(str(ev.get("status", "")), table_cell_style),
                    Paragraph(short_sha, table_cell_style),
                ])
            t_evd = Table(evd_rows, colWidths=[64, 110, 70, 50, 60, 150])
            t_evd.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_light]),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ])
            )
            elements.append(t_evd)
        else:
            elements.append(Paragraph("<i>No evidence files uploaded.</i>", body_style))
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 5: ENTITY RESOLUTION SUMMARY
        # ----------------------------------------------------
        elements.append(Paragraph("4. Entity Resolution Summary", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        er_stats = snapshot.get("entity_resolution_stats", {})
        er_text = (
            f"Canonical Entities: <b>{er_stats.get('total_entities', 0)}</b> | "
            f"Candidate Pairs: <b>{er_stats.get('total_candidates', 0)}</b> | "
            f"Confirmed Merges: <b>{er_stats.get('confirmed_candidates', 0)}</b> | "
            f"Review Required: <b>{er_stats.get('review_required_candidates', 0)}</b>"
        )
        elements.append(Paragraph(er_text, body_style))
        elements.append(Spacer(1, 8))

        top_entities = snapshot.get("top_entities", [])
        if top_entities:
            ent_rows = [[
                Paragraph("Entity ID", table_header_style),
                Paragraph("Name / Primary Val", table_header_style),
                Paragraph("Type", table_header_style),
                Paragraph("Confidence", table_header_style),
                Paragraph("Identifiers", table_header_style),
            ]]
            for ent in top_entities[:10]:
                ent_rows.append([
                    Paragraph(str(ent.get("entity_id", "")), table_cell_style),
                    Paragraph(str(ent.get("name", "")), table_cell_style),
                    Paragraph(str(ent.get("type", "")), table_cell_style),
                    Paragraph(f"{float(ent.get('confidence', 1.0)):.2f}", table_cell_style),
                    Paragraph(str(ent.get("identifier_count", 1)), table_cell_style),
                ])
            t_ent = Table(ent_rows, colWidths=[70, 174, 80, 80, 100])
            t_ent.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_light]),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ])
            )
            elements.append(t_ent)
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 6: GRAPH OVERVIEW & STATIC VISUALIZATION
        # ----------------------------------------------------
        elements.append(Paragraph("5. Graph Structure & Bounded Topology", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        g_text = (
            f"Graph Node Count: <b>{graph_data.get('node_count', 0)}</b> | "
            f"Relationship Count: <b>{graph_data.get('relationship_count', 0)}</b> | "
            f"Stale Status: <b>{'STALE' if graph_data.get('is_stale') else 'UP_TO_DATE'}</b>"
        )
        elements.append(Paragraph(g_text, body_style))
        elements.append(Spacer(1, 8))

        # Draw static bounded graph chart using matplotlib
        graph_img_bytes = self._generate_static_graph_image(snapshot)
        if graph_img_bytes:
            img_buf = io.BytesIO(graph_img_bytes)
            elements.append(Image(img_buf, width=6.5 * inch, height=3.0 * inch))
            elements.append(Paragraph("<i>Figure 5.1: Visualization is a bounded representation of the case graph (top entities & relationships).</i>", caption_style))
            elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 7: GRAPH INTELLIGENCE & ANALYTICS
        # ----------------------------------------------------
        elements.append(Paragraph("6. Graph Intelligence & Structural Analytics", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        analytics_data = snapshot.get("graph_analytics", {})
        engine_str = analytics_data.get("engine", "networkx-fallback")
        elements.append(Paragraph(f"Analytics Execution Engine: <b>{engine_str}</b>", body_style))
        elements.append(Spacer(1, 6))

        pagerank_list = analytics_data.get("pagerank", [])
        if pagerank_list:
            elements.append(Paragraph("Top Entities by PageRank Structural Importance:", h2_style))
            pr_rows = [[
                Paragraph("Rank", table_header_style),
                Paragraph("Entity ID", table_header_style),
                Paragraph("Name", table_header_style),
                Paragraph("Type", table_header_style),
                Paragraph("PageRank", table_header_style),
            ]]
            for i, pr in enumerate(pagerank_list[:5], start=1):
                pr_rows.append([
                    Paragraph(str(i), table_cell_style),
                    Paragraph(str(pr.get("entity_id", "")), table_cell_style),
                    Paragraph(str(pr.get("name", "")), table_cell_style),
                    Paragraph(str(pr.get("type", "")), table_cell_style),
                    Paragraph(f"{float(pr.get('score', 0.0)):.4f}", table_cell_style),
                ])
            t_pr = Table(pr_rows, colWidths=[40, 90, 184, 90, 100])
            t_pr.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_light]),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ])
            )
            elements.append(t_pr)
            elements.append(Spacer(1, 10))

        # ----------------------------------------------------
        # SECTION 8: TRANSACTION ANALYSIS
        # ----------------------------------------------------
        elements.append(Paragraph("7. Transaction Analysis", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        tx_data = analytics_data.get("transactions", {})
        tx_text = (
            f"High-Value Transfers: <b>{len(tx_data.get('high_value_transfers', []))}</b> | "
            f"Repeated Transfer Pairs: <b>{len(tx_data.get('repeated_transfers', []))}</b> | "
            f"Rapid Transaction Chains (24h): <b>{len(tx_data.get('rapid_bursts', []))}</b>"
        )
        elements.append(Paragraph(tx_text, body_style))
        elements.append(Spacer(1, 10))

        # ----------------------------------------------------
        # SECTION 9: TIMELINE ANALYSIS
        # ----------------------------------------------------
        elements.append(Paragraph("8. Timeline Analysis", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        timeline_data = analytics_data.get("timeline", {})
        tl_points = timeline_data.get("points", [])
        if tl_points:
            elements.append(Paragraph(f"Active Date Range Points: <b>{len(tl_points)}</b>", body_style))
            tl_rows = [[
                Paragraph("Date", table_header_style),
                Paragraph("Event Count", table_header_style),
                Paragraph("Unique Sources", table_header_style),
            ]]
            for pt in tl_points[:7]:
                tl_rows.append([
                    Paragraph(str(pt.get("date", "")), table_cell_style),
                    Paragraph(str(pt.get("event_count", 0)), table_cell_style),
                    Paragraph(str(pt.get("sources_count", 1)), table_cell_style),
                ])
            t_tl = Table(tl_rows, colWidths=[150, 177, 177])
            t_tl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_light]),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ])
            )
            elements.append(t_tl)
        else:
            elements.append(Paragraph("<i>No timestamped timeline data recorded.</i>", body_style))
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 10: ML / ANOMALY ANALYSIS
        # ----------------------------------------------------
        elements.append(Paragraph("9. ML Anomaly Analysis & Priority Ranking", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        anom_overview = snapshot.get("anomaly_overview", {})
        elements.append(Paragraph(
            f"ML Run ID: <b>{anom_overview.get('run_id', 'N/A')}</b> | "
            f"Model: <b>IsolationForest (n_estimators=200, contamination=auto)</b> | "
            f"Entities Evaluated: <b>{anom_overview.get('total_scored', 0)}</b>",
            body_style,
        ))
        elements.append(Spacer(1, 6))

        top_anomalies = snapshot.get("top_anomalies", [])
        if top_anomalies:
            anom_rows = [[
                Paragraph("Entity ID", table_header_style),
                Paragraph("Name", table_header_style),
                Paragraph("Score", table_header_style),
                Paragraph("Priority", table_header_style),
                Paragraph("Risk Indicators", table_header_style),
            ]]
            for a in top_anomalies[:10]:
                indicators = ", ".join(a.get("risk_indicators", [])) or "None"
                anom_rows.append([
                    Paragraph(str(a.get("entity_id", "")), table_cell_style),
                    Paragraph(str(a.get("name", "")), table_cell_style),
                    Paragraph(f"{float(a.get('anomaly_score', 0.0)):.2f}", table_cell_style),
                    Paragraph(str(a.get("investigation_priority", "LOW")), table_cell_style),
                    Paragraph(indicators, table_cell_style),
                ])
            t_anom = Table(anom_rows, colWidths=[65, 120, 50, 75, 194])
            t_anom.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_light]),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ])
            )
            elements.append(t_anom)
            elements.append(Spacer(1, 8))

        # Mandatory Anomaly Disclaimer Box
        disc_box = Table(
            [[Paragraph("<b>MANDATORY ANOMALY DISCLAIMER:</b> Anomaly scores and investigation priority ratings are statistical indicators intended strictly for analyst prioritization. They do not establish criminality, fraud, or wrongdoing.", warn_style)]],
            colWidths=[504],
        )
        disc_box.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), c_light),
                ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                ("PADDING", (0, 0), (-1, -1), 6),
            ])
        )
        elements.append(disc_box)
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 11: AI-ASSISTED ANALYSIS
        # ----------------------------------------------------
        elements.append(Paragraph("10. AI-Assisted Grounded Analysis", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        ai_details = snapshot.get("ai_analysis_details", {})
        if ai_details.get("observations"):
            for obs in ai_details.get("observations", []):
                elements.append(Paragraph(f"• {obs}", body_style))
        else:
            elements.append(Paragraph("<i>AI-assisted grounded analysis unavailable or omitted during generation.</i>", body_style))
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 12: EVIDENCE & PROVENANCE
        # ----------------------------------------------------
        elements.append(Paragraph("11. Evidence & Provenance References", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        prov_records = snapshot.get("provenance_records", [])
        if prov_records:
            prov_rows = [[
                Paragraph("Record ID", table_header_style),
                Paragraph("Source File", table_header_style),
                Paragraph("Row", table_header_style),
                Paragraph("Entity", table_header_style),
                Paragraph("Relationship", table_header_style),
                Paragraph("Target", table_header_style),
            ]]
            for pr in prov_records[:15]:
                prov_rows.append([
                    Paragraph(str(pr.get("record_id", ""))[:12], table_cell_style),
                    Paragraph(str(pr.get("source", "")), table_cell_style),
                    Paragraph(str(pr.get("source_row", 0)), table_cell_style),
                    Paragraph(str(pr.get("entity", "")), table_cell_style),
                    Paragraph(str(pr.get("relationship", "")), table_cell_style),
                    Paragraph(str(pr.get("target", "")), table_cell_style),
                ])
            t_prov = Table(prov_rows, colWidths=[65, 115, 34, 100, 90, 100])
            t_prov.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_light]),
                    ("BOX", (0, 0), (-1, -1), 0.5, c_border),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ])
            )
            elements.append(t_prov)
        else:
            elements.append(Paragraph("<i>No explicit provenance records attached.</i>", body_style))
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 13: METHODOLOGY
        # ----------------------------------------------------
        elements.append(Paragraph("12. Methodology", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        method_text = (
            "The InvestiGraph AI platform processes investigation data through a strict multi-tier pipeline:<br/>"
            "1. <b>Evidence Ingestion & Integrity:</b> Uploaded CSV/JSON files are validated and indexed with SHA-256 checksums.<br/>"
            "2. <b>Identifier Normalization:</b> Phone numbers (E.164), emails, IP addresses, crypto wallets, and names are standard-formatted.<br/>"
            "3. <b>Entity Resolution:</b> Identifiers are matched via deterministic exact matching and fuzzy string distance.<br/>"
            "4. <b>Property Graph Projection:</b> Canonical entities and relations are projected into Neo4j (or NetworkX fallback).<br/>"
            "5. <b>Graph Analytics:</b> PageRank, Centrality, and Louvain modularity communities measure structural importance.<br/>"
            "6. <b>ML Anomaly Detection:</b> scikit-learn IsolationForest models behavioral feature vectors.<br/>"
            "7. <b>Grounded AI Retrieval:</b> Local Ollama (llama3.2) generates evidence-bounded analytical responses."
        )
        elements.append(Paragraph(method_text, body_style))
        elements.append(Spacer(1, 12))

        # ----------------------------------------------------
        # SECTION 14: LIMITATIONS
        # ----------------------------------------------------
        elements.append(Paragraph("13. Analytical Limitations", h1_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=2, spaceAfter=8))

        limitations_text = (
            "• <b>Incomplete Data Boundary:</b> Results reflect only uploaded evidence files.<br/>"
            "• <b>Stale Graph Notice:</b> If new evidence was uploaded after projection, graph metrics may be stale.<br/>"
            "• <b>Small-Data Policy:</b> ML anomaly detection requires $\\ge 5$ entities for statistical significance.<br/>"
            "• <b>Non-Incriminating Scope:</b> All metrics serve analytical prioritization and do not constitute legal proof.<br/>"
            "• <b>AI Groundedness Boundary:</b> AI summaries are generated from retrieved context and verify citation grounding."
        )
        elements.append(Paragraph(limitations_text, body_style))
        elements.append(Spacer(1, 20))

        # Build Document using Custom NumberedCanvas
        doc.build(elements, canvasmaker=NumberedCanvas)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        # Compute SHA-256 Report Integrity Hash
        sha256_hash = hashlib.sha256(pdf_bytes).hexdigest()

        return pdf_bytes, sha256_hash

    def _generate_static_graph_image(self, snapshot: dict[str, Any]) -> bytes | None:
        """Render a clean bounded matplotlib graph topology PNG for PDF embedding."""
        try:
            top_entities = snapshot.get("top_entities", [])[:15]
            prov_records = snapshot.get("provenance_records", [])[:30]

            if not top_entities and not prov_records:
                return None

            G = nx.Graph()
            for ent in top_entities:
                G.add_node(ent.get("entity_id", ""), label=ent.get("name", "")[:12])

            for rec in prov_records:
                src = rec.get("entity", "")
                tgt = rec.get("target", "")
                if src and tgt:
                    G.add_node(src, label=src[:10])
                    G.add_node(tgt, label=tgt[:10])
                    G.add_edge(src, tgt)

            if len(G.nodes) == 0:
                return None

            fig, ax = plt.subplots(figsize=(7, 3), dpi=150)
            fig.patch.set_facecolor("#f8fafc")
            ax.set_facecolor("#f8fafc")

            pos = nx.spring_layout(G, seed=42)
            nx.draw_networkx_nodes(G, pos, ax=ax, node_size=400, node_color="#0284c7", alpha=0.85)
            nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#94a3b8", alpha=0.6, width=1.2)
            
            labels = {n: G.nodes[n].get("label", n) for n in G.nodes}
            nx.draw_networkx_labels(G, pos, labels=labels, ax=ax, font_size=7, font_color="#0f172a", font_weight="bold")

            ax.axis("off")
            plt.tight_layout()

            img_buf = io.BytesIO()
            plt.savefig(img_buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
            plt.close(fig)

            return img_buf.getvalue()
        except Exception as err:
            logger.warning(f"Error generating static graph image for PDF: {err}")
            return None
