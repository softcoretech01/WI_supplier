import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.models.proposal import Proposal

class PdfService:
    @staticmethod
    def generate_proposal_pdf(proposal: Proposal) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=18)
        styles = getSampleStyleSheet()
        elements = []

        # Styles
        title_style = styles['Heading1']
        title_style.alignment = 1 # Center
        normal_style = styles['Normal']
        
        # Header (Company Placeholder)
        elements.append(Paragraph("<b>[COMPANY LOGO]</b>", normal_style))
        elements.append(Paragraph("<b>ETEX ENTERPRISES LTD.</b>", title_style))
        elements.append(Spacer(1, 12))

        # Metadata
        elements.append(Paragraph(f"<b>Proposal Number:</b> {proposal.propasalNo or 'N/A'}", normal_style))
        elements.append(Paragraph(f"<b>Proposal Date:</b> {proposal.propasalDt or 'N/A'}", normal_style))
        elements.append(Spacer(1, 12))

        # Supplier & Buyer Info
        elements.append(Paragraph("<b>Supplier Details:</b>", styles['Heading3']))
        elements.append(Paragraph(f"Supplier ID: {proposal.fkSupplierId or 'N/A'}", normal_style))
        elements.append(Spacer(1, 12))

        # We assume proposal items are eager loaded or fetched. 
        # But we build a placeholder structure based on ERP data requirements.
        elements.append(Paragraph("<b>Machine Details:</b>", styles['Heading3']))
        
        data = [["Model Name", "Quantity", "Rate", "Total"]]
        
        has_items = False
        if hasattr(proposal, 'details') and proposal.details:
            for d in proposal.details:
                try:
                    qty = float(d.Quantity) if d.Quantity else 0.0
                    rate = float(d.Rate) if d.Rate else 0.0
                except (ValueError, TypeError):
                    qty = 0.0
                    rate = 0.0
                total = qty * rate
                
                if hasattr(d, 'machine_model') and d.machine_model:
                    model_str = str(d.machine_model.modelName or d.machine_model.Macmodel or d.fkmModelid or 'Unknown')
                elif hasattr(d, 'machine') and d.machine:
                    model_str = str(d.machine.MName or d.fkMachineId or 'Unknown')
                else:
                    model_str = str(d.fkmModelid or d.Macmodel or 'Unknown')
                    
                data.append([
                    model_str,
                    f"{qty:,.0f}",
                    f"{rate:,.2f}",
                    f"{total:,.2f}"
                ])
                has_items = True
                
        if not has_items:
            data.append(["-", "-", "-", "-"])

        t = Table(data, colWidths=[150, 80, 100, 100])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t)
        elements.append(Spacer(1, 20))

        # Remarks & Footer
        elements.append(Paragraph("<b>Remarks:</b>", styles['Heading3']))
        elements.append(Paragraph(str(proposal.remarks or 'No remarks.'), normal_style))
        elements.append(Spacer(1, 40))

        elements.append(Paragraph("<font size=8>This is a computer generated document and requires no signature.</font>", normal_style))

        doc.build(elements)
        buffer.seek(0)
        return buffer
