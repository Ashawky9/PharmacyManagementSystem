from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from io import BytesIO
from django.http import HttpResponse

def generate_invoice_pdf(sale):
    """توليد فاتورة PDF"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    elements = []
    
    # عنوان الفاتورة
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=24, alignment=1, spaceAfter=30)
    elements.append(Paragraph("صيدلية", title_style))
    elements.append(Paragraph(f"فاتورة رقم: {sale.invoice_number}", styles['Heading2']))
    elements.append(Spacer(1, 20))
    
    # معلومات الفاتورة
    info_data = [
        ['التاريخ:', sale.sale_date.strftime('%Y-%m-%d %H:%M')],
        ['العميل:', sale.customer.name if sale.customer else 'نقدي'],
        ['طريقة الدفع:', sale.get_payment_method_display()],
    ]
    info_table = Table(info_data, colWidths=[100, 300])
    info_table.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), 1, colors.black)]))
    elements.append(info_table)
    elements.append(Spacer(1, 20))
    
    # جدول المنتجات
    table_data = [['المنتج', 'الكمية', 'السعر', 'الإجمالي']]
    for item in sale.items.all():
        table_data.append([
            item.product.name,
            str(item.quantity),
            f"{item.price:.2f}",
            f"{item.total:.2f}"
        ])
    
    product_table = Table(table_data, colWidths=[200, 80, 80, 80])
    product_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
    ]))
    elements.append(product_table)
    elements.append(Spacer(1, 20))
    
    # المجاميع
    total_data = [
        ['المجموع الفرعي:', f"{sale.subtotal:.2f}"],
        ['الخصم:', f"{sale.discount:.2f}"],
        ['الضريبة:', f"{sale.tax:.2f}"],
        ['الإجمالي:', f"{sale.total:.2f}"],
        ['المدفوع:', f"{sale.paid_amount:.2f}"],
        ['الباقي:', f"{sale.change_amount:.2f}"],
    ]
    total_table = Table(total_data, colWidths=[200, 100])
    total_table.setStyle(TableStyle([('ALIGN', (1, 0), (1, -1), 'RIGHT')]))
    elements.append(total_table)
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{sale.invoice_number}.pdf"'
    return response