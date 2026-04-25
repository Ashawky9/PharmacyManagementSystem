# pharmacy/views.py
from django.shortcuts import render
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from django.http import HttpResponse, JsonResponse
from rest_framework import viewsets, status, generics
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from datetime import datetime, timedelta
from decimal import Decimal
import random
import re

from .models import *
from .serializers import *
from .filters import *

# ==================== إعدادات Pagination ====================
class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== Product ViewSet ====================
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ['name', 'code', 'barcode', 'scientific_name']
    ordering_fields = ['name', 'quantity', 'selling_price', 'expiry_date']
    ordering = ['name']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category_id=category)
        
        product_type = self.request.query_params.get('product_type')
        if product_type:
            queryset = queryset.filter(product_type=product_type)
        
        low_stock = self.request.query_params.get('low_stock')
        if low_stock == 'true':
            queryset = queryset.filter(quantity__lte=F('min_quantity'))
        
        expiring = self.request.query_params.get('expiring')
        if expiring == 'true':
            thirty_days = timezone.now().date() + timedelta(days=30)
            queryset = queryset.filter(expiry_date__lte=thirty_days)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        products = self.get_queryset().filter(quantity__lte=F('min_quantity'))
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def expiring_soon(self, request):
        thirty_days = timezone.now().date() + timedelta(days=30)
        products = self.get_queryset().filter(expiry_date__lte=thirty_days, quantity__gt=0)
        page = self.paginate_queryset(products)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        product = self.get_object()
        quantity = Decimal(str(request.data.get('quantity', 0)))
        movement_type = request.data.get('movement_type', 'adjustment')
        notes = request.data.get('notes', '')
        
        old_quantity = product.quantity
        
        if movement_type == 'add':
            product.quantity += quantity
        elif movement_type == 'remove':
            if product.quantity >= quantity:
                product.quantity -= quantity
            else:
                return Response(
                    {'error': f'كمية غير كافية. المتوفر: {product.quantity}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        elif movement_type == 'set':
            product.quantity = quantity
        
        product.save()
        
        StockMovement.objects.create(
            product=product,
            movement_type=movement_type,
            quantity=quantity,
            old_quantity=old_quantity,
            new_quantity=product.quantity,
            reference_number=request.data.get('reference_number', ''),
            notes=notes,
            user=request.user
        )
        
        return Response({
            'status': 'success',
            'product_id': product.id,
            'product_name': product.name,
            'old_quantity': float(old_quantity),
            'new_quantity': float(product.quantity)
        })


# ==================== Category ViewSet ====================
class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']


# ==================== Supplier ViewSet ====================
class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.filter(is_active=True)
    serializer_class = SupplierSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'phone', 'email']


# ==================== Customer ViewSet ====================
class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name', 'phone', 'email']
    
    @action(detail=True, methods=['get'])
    def purchase_history(self, request, pk=None):
        customer = self.get_object()
        sales = Sale.objects.filter(customer=customer)
        serializer = SaleSerializer(sales, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_points(self, request, pk=None):
        customer = self.get_object()
        points = request.data.get('points', 0)
        customer.points += points
        customer.save()
        return Response({'status': 'success', 'points': customer.points})


# ==================== Sale ViewSet ====================
class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['payment_method', 'is_returned']
    search_fields = ['invoice_number', 'customer__name']
    ordering_fields = ['sale_date', 'total']
    ordering = ['-sale_date']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if start_date:
            queryset = queryset.filter(sale_date__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(sale_date__date__lte=end_date)
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        data = request.data
        items_data = data.pop('items', [])
        
        if not items_data:
            return Response(
                {'error': 'يجب إضافة منتجات إلى الفاتورة'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        subtotal = Decimal('0')
        items_list = []
        
        for item in items_data:
            try:
                product = Product.objects.get(id=item['product_id'])
            except Product.DoesNotExist:
                return Response(
                    {'error': f'المنتج غير موجود: {item["product_id"]}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            quantity = Decimal(str(item['quantity']))
            
            if product.quantity < quantity:
                return Response(
                    {'error': f'كمية غير كافية للمنتج {product.name}. المتوفر: {product.quantity}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if product.expiry_date < timezone.now().date():
                return Response(
                    {'error': f'المنتج {product.name} منتهي الصلاحية'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            price = product.selling_price
            total = quantity * price
            subtotal += total
            
            items_list.append({
                'product': product,
                'quantity': quantity,
                'price': price,
                'total': total
            })
        
        discount = Decimal(str(data.get('discount', 0)))
        tax_rate = Decimal(str(data.get('tax_rate', 14))) / 100
        tax = subtotal * tax_rate
        total = subtotal - discount + tax
        
        paid_amount = Decimal(str(data.get('paid_amount', total)))
        change_amount = paid_amount - total
        
        if paid_amount < total:
            return Response(
                {'error': f'المبلغ المدفوع أقل من الإجمالي. المطلوب: {total}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        sale = Sale.objects.create(
            invoice_number=self.generate_invoice_number(),
            customer_id=data.get('customer_id'),
            user=request.user,
            subtotal=subtotal,
            discount=discount,
            tax=tax,
            total=total,
            payment_method=data.get('payment_method', 'cash'),
            paid_amount=paid_amount,
            change_amount=change_amount,
            notes=data.get('notes', '')
        )
        
        for item in items_list:
            SaleItem.objects.create(
                sale=sale,
                product=item['product'],
                quantity=item['quantity'],
                price=item['price'],
                total=item['total']
            )
            
            item['product'].quantity -= item['quantity']
            item['product'].save()
            
            StockMovement.objects.create(
                product=item['product'],
                movement_type='sale',
                quantity=item['quantity'],
                old_quantity=item['product'].quantity + item['quantity'],
                new_quantity=item['product'].quantity,
                reference_number=sale.invoice_number,
                user=request.user
            )
        
        if sale.customer:
            points_earned = int(total / 100)
            sale.customer.points += points_earned
            sale.customer.total_purchases += total
            sale.customer.save()
        
        serializer = self.get_serializer(sale)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def generate_invoice_number(self):
        today = timezone.now()
        prefix = f"INV-{today.strftime('%Y%m%d')}"
        last_sale = Sale.objects.filter(
            invoice_number__startswith=prefix
        ).order_by('-id').first()
        
        if last_sale:
            last_number = int(last_sale.invoice_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f"{prefix}-{new_number:04d}"
    
    @action(detail=True, methods=['post'])
    def return_sale(self, request, pk=None):
        sale = self.get_object()
        
        if sale.is_returned:
            return Response(
                {'error': 'هذه الفاتورة تم إرجاعها بالفعل'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        for item in sale.items.all():
            item.product.quantity += item.quantity
            item.product.save()
            
            StockMovement.objects.create(
                product=item.product,
                movement_type='return',
                quantity=item.quantity,
                old_quantity=item.product.quantity - item.quantity,
                new_quantity=item.product.quantity,
                reference_number=sale.invoice_number,
                notes=f'مرتجع فاتورة رقم {sale.invoice_number}',
                user=request.user
            )
        
        sale.is_returned = True
        sale.save()
        
        if sale.customer:
            points_deducted = int(sale.total / 100)
            sale.customer.points -= points_deducted
            sale.customer.total_purchases -= sale.total
            sale.customer.save()
        
        return Response({'status': 'success', 'message': 'تم إرجاع الفاتورة بنجاح'})


# ==================== Prescription ViewSet ====================
class PrescriptionViewSet(viewsets.ModelViewSet):
    queryset = Prescription.objects.all()
    serializer_class = PrescriptionSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['is_filled']
    search_fields = ['prescription_number', 'doctor_name', 'customer__name']
    
    def create(self, request, *args, **kwargs):
        data = request.data
        items_data = data.pop('items', [])
        
        prescription = Prescription.objects.create(
            prescription_number=self.generate_prescription_number(),
            doctor_name=data.get('doctor_name'),
            customer_id=data.get('customer_id'),
            issue_date=data.get('issue_date', timezone.now().date()),
            expiry_date=data.get('expiry_date'),
            notes=data.get('notes', '')
        )
        
        for item in items_data:
            PrescriptionItem.objects.create(
                prescription=prescription,
                product_id=item['product_id'],
                dosage=item['dosage'],
                duration=item['duration'],
                instructions=item['instructions'],
                quantity=Decimal(str(item['quantity']))
            )
        
        serializer = self.get_serializer(prescription)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def generate_prescription_number(self):
        last_prescription = Prescription.objects.order_by('-id').first()
        if last_prescription:
            last_number = int(last_prescription.prescription_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        return f"RX-{timezone.now().strftime('%Y%m')}-{new_number:04d}"


# ==================== StockMovement ViewSet ====================
class StockMovementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockMovement.objects.all()
    serializer_class = StockMovementSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['movement_type', 'product']
    ordering = ['-created_at']


# ==================== دوال التقارير ====================
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_products_excel(request):
    """تصدير المنتجات إلى ملف Excel"""
    try:
        products = Product.objects.filter(is_active=True).select_related('category', 'supplier')
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "المنتجات"
        
        headers = ['الرمز', 'الاسم', 'الكمية', 'سعر الشراء', 'سعر البيع', 'تاريخ الصلاحية', 'التصنيف', 'المورد']
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for product in products:
            ws.append([
                product.code, product.name, float(product.quantity),
                float(product.purchase_price), float(product.selling_price),
                product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else '',
                product.category.name if product.category else '',
                product.supplier.name if product.supplier else ''
            ])
        
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column_letter].width = min(max_length + 2, 30)
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=products_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        wb.save(response)
        return response
        
    except Exception as e:
        return HttpResponse(f'حدث خطأ: {str(e)}', status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_sales_excel(request):
    """تصدير المبيعات إلى ملف Excel"""
    try:
        sales = Sale.objects.filter(is_returned=False).select_related('customer', 'user')
        
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        if start_date:
            sales = sales.filter(sale_date__date__gte=start_date)
        if end_date:
            sales = sales.filter(sale_date__date__lte=end_date)
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "المبيعات"
        
        headers = ['رقم الفاتورة', 'التاريخ', 'العميل', 'الإجمالي', 'الخصم', 'الضريبة', 'طريقة الدفع', 'المستخدم']
        ws.append(headers)
        
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        for sale in sales:
            ws.append([
                sale.invoice_number,
                sale.sale_date.strftime('%Y-%m-%d %H:%M'),
                sale.customer.name if sale.customer else 'نقدي',
                float(sale.total), float(sale.discount), float(sale.tax),
                sale.get_payment_method_display(),
                sale.user.username if sale.user else ''
            ])
        
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column_letter].width = min(max_length + 2, 25)
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=sales_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        wb.save(response)
        return response
        
    except Exception as e:
        return HttpResponse(f'حدث خطأ: {str(e)}', status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def generate_invoice_pdf(request, sale_id):
    """توليد فاتورة PDF"""
    try:
        sale = Sale.objects.get(id=sale_id)
    except Sale.DoesNotExist:
        return Response({'error': 'الفاتورة غير موجودة'}, status=status.HTTP_404_NOT_FOUND)
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    elements = []
    
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=24, alignment=1, spaceAfter=20)
    elements.append(Paragraph("صيدلية", title_style))
    elements.append(Spacer(1, 0.5*cm))
    
    elements.append(Paragraph(f"<b>فاتورة رقم:</b> {sale.invoice_number}", styles['Normal']))
    elements.append(Paragraph(f"<b>التاريخ:</b> {sale.sale_date.strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    elements.append(Paragraph(f"<b>العميل:</b> {sale.customer.name if sale.customer else 'نقدي'}", styles['Normal']))
    elements.append(Spacer(1, 0.5*cm))
    
    table_data = [['المنتج', 'الكمية', 'السعر', 'الإجمالي']]
    for item in sale.items.all():
        table_data.append([item.product.name, str(item.quantity), f"{item.price:.2f}", f"{item.total:.2f}"])
    
    product_table = Table(table_data, colWidths=[7*cm, 2*cm, 3*cm, 3*cm])
    product_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
    ]))
    elements.append(product_table)
    elements.append(Spacer(1, 0.5*cm))
    
    total_data = [
        ['المجموع الفرعي:', f"{sale.subtotal:.2f} ج.م"],
        ['الخصم:', f"{sale.discount:.2f} ج.م"],
        ['الضريبة:', f"{sale.tax:.2f} ج.م"],
        ['الإجمالي:', f"{sale.total:.2f} ج.م"],
        ['المدفوع:', f"{sale.paid_amount:.2f} ج.م"],
        ['الباقي:', f"{sale.change_amount:.2f} ج.م"],
    ]
    
    total_table = Table(total_data, colWidths=[6*cm, 6*cm])
    total_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
    ]))
    elements.append(total_table)
    
    doc.build(elements)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{sale.invoice_number}.pdf"'
    return response


# ==================== دوال الإحصائيات ====================
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    """إحصائيات لوحة التحكم"""
    today = timezone.now().date()
    start_of_month = today.replace(day=1)
    
    total_products = Product.objects.filter(is_active=True).count()
    total_customers = Customer.objects.count()
    
    today_sales = Sale.objects.filter(sale_date__date=today, is_returned=False).aggregate(total=Sum('total'))['total'] or 0
    month_sales = Sale.objects.filter(sale_date__date__gte=start_of_month, is_returned=False).aggregate(total=Sum('total'))['total'] or 0
    low_stock_products = Product.objects.filter(quantity__lte=F('min_quantity'), is_active=True).count()
    expiring_products = Product.objects.filter(expiry_date__lte=today + timedelta(days=30), expiry_date__gte=today, quantity__gt=0).count()
    
    return Response({
        'total_products': total_products,
        'total_customers': total_customers,
        'today_sales': float(today_sales),
        'month_sales': float(month_sales),
        'low_stock_products': low_stock_products,
        'expiring_products': expiring_products
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def low_stock_report(request):
    """تقرير المنتجات منخفضة المخزون"""
    products = Product.objects.filter(quantity__lte=F('min_quantity'), is_active=True)
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def expiring_products_report(request):
    """تقرير المنتجات منتهية الصلاحية"""
    today = timezone.now().date()
    thirty_days = today + timedelta(days=30)
    expiring_soon = Product.objects.filter(expiry_date__lte=thirty_days, expiry_date__gte=today, quantity__gt=0, is_active=True)
    expired = Product.objects.filter(expiry_date__lt=today, quantity__gt=0, is_active=True)
    return Response({
        'expiring_soon': ProductSerializer(expiring_soon, many=True).data,
        'expired': ProductSerializer(expired, many=True).data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def daily_sales_report(request):
    """تقرير المبيعات اليومية"""
    date = request.GET.get('date', timezone.now().date())
    sales = Sale.objects.filter(sale_date__date=date, is_returned=False)
    total = sales.aggregate(sum=Sum('total'))['sum'] or 0
    return Response({
        'date': date,
        'total_sales': float(total),
        'sales_count': sales.count(),
        'sales': SaleSerializer(sales, many=True).data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def monthly_sales_report(request):
    """تقرير المبيعات الشهرية"""
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))
    sales = Sale.objects.filter(sale_date__year=year, sale_date__month=month, is_returned=False)
    total = sales.aggregate(sum=Sum('total'))['sum'] or 0
    
    daily_breakdown = {}
    for sale in sales:
        day = sale.sale_date.day
        daily_breakdown[day] = daily_breakdown.get(day, 0) + float(sale.total)
    
    return Response({
        'year': year,
        'month': month,
        'total_sales': float(total),
        'sales_count': sales.count(),
        'daily_breakdown': daily_breakdown
    })


# ==================== دوال نظام التكويد ====================
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_product_code(request):
    """توليد كود منتج جديد تلقائياً"""
    try:
        data = request.data
        product_type = data.get('product_type', 'medicine')
        category_id = data.get('category_id', 1)
        supplier_id = data.get('supplier_id', 1)
        
        type_map = {
            'medicine': 'MED',
            'medical_supply': 'SUP',
            'cosmetic': 'COS',
            'other': 'OTH'
        }
        
        last_product = Product.objects.filter(product_type=product_type).order_by('-id').first()
        
        if last_product:
            numbers = re.findall(r'\d+', last_product.code)
            if numbers:
                sequence = int(numbers[-1]) + 1
            else:
                sequence = 1
        else:
            sequence = 1
        
        product_prefix = type_map.get(product_type, 'PRD')
        code = f"{product_prefix}-{int(category_id):02d}-{int(supplier_id):02d}-{sequence:04d}"
        
        # توليد EAN-13
        country_code = "628"
        manufacturer_code = str(random.randint(10000, 99999))
        product_code_num = str(random.randint(10000, 99999))
        base = f"{country_code}{manufacturer_code}{product_code_num}"
        
        total = 0
        for i, digit in enumerate(base):
            weight = 3 if (i % 2 == 1) else 1
            total += int(digit) * weight
        check_digit = (10 - (total % 10)) % 10
        ean13 = f"{base}{check_digit}"
        
        # توليد رقم الدفعة
        date_str = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        batch_number = f"BATCH-{date_str}-{random_num}"
        
        return Response({
            'success': True,
            'product_code': code,
            'barcode': ean13,
            'batch_number': batch_number
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_batch_number(request):
    """توليد رقم دفعة جديد"""
    try:
        date_str = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        batch_number = f"BATCH-{date_str}-{random_num}"
        
        return Response({
            'success': True,
            'batch_number': batch_number
        })
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_code_info(request, code):
    """الحصول على معلومات المنتج من الكود"""
    try:
        product = Product.objects.filter(code=code).first()
        
        if not product:
            product = Product.objects.filter(barcode=code).first()
        
        if product:
            return Response({
                'found': True,
                'product': {
                    'id': product.id,
                    'name': product.name,
                    'code': product.code,
                    'barcode': product.barcode or 'غير متوفر',
                    'price': float(product.selling_price),
                    'quantity': float(product.quantity),
                    'expiry_date': product.expiry_date.strftime('%Y-%m-%d') if product.expiry_date else 'غير محدد',
                    'batch_number': product.batch_number or 'غير محدد'
                }
            })
        else:
            return Response({
                'found': False,
                'message': 'المنتج غير موجود'
            })
    except Exception as e:
        return Response({
            'found': False,
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)

# أضف هذه الدالة في نهاية ملف views.py

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user(request):
    """الحصول على معلومات المستخدم الحالي"""
    user = request.user
    return Response({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'is_staff': user.is_staff,
        'is_superuser': user.is_superuser,
    })        