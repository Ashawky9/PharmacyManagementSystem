from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import *

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'created_at']
    list_filter = ['parent']
    search_fields = ['name']

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'phone', 'email']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'quantity', 'selling_price', 'expiry_date', 'stock_status', 'expiry_status']
    list_filter = ['category', 'product_type', 'requires_prescription', 'is_active']
    search_fields = ['name', 'code', 'barcode', 'scientific_name']
    list_editable = ['selling_price']
    readonly_fields = ['created_at', 'updated_at']
    
    def stock_status(self, obj):
        if obj.quantity <= 0:
            return format_html('<span style="color: red; font-weight: bold;">⚠️ نفد</span>')
        elif obj.quantity <= obj.min_quantity:
            return format_html('<span style="color: orange; font-weight: bold;">⚠️ منخفض</span>')
        return format_html('<span style="color: green;">✓ متوفر</span>')
    stock_status.short_description = 'المخزون'
    
    def expiry_status(self, obj):
        from django.utils import timezone
        today = timezone.now().date()
        if obj.expiry_date < today:
            return format_html('<span style="color: red; font-weight: bold;">✗ منتهي</span>')
        elif (obj.expiry_date - today).days <= 30:
            return format_html('<span style="color: orange; font-weight: bold;">⚠️ ينتهي قريباً</span>')
        return format_html('<span style="color: green;">✓ ساري</span>')
    expiry_status.short_description = 'الصلاحية'

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'points', 'total_purchases']
    search_fields = ['name', 'phone', 'email']
    readonly_fields = ['points', 'total_purchases']

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0
    readonly_fields = ['product', 'quantity', 'price', 'total']

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'sale_date', 'customer_name', 'total', 'payment_method', 'is_returned']
    list_filter = ['payment_method', 'is_returned', 'sale_date']
    search_fields = ['invoice_number', 'customer__name']
    readonly_fields = ['invoice_number', 'subtotal', 'tax', 'total', 'change_amount']
    inlines = [SaleItemInline]
    
    def customer_name(self, obj):
        return obj.customer.name if obj.customer else 'نقدي'
    customer_name.short_description = 'العميل'

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['product', 'movement_type', 'quantity', 'created_at', 'user']
    list_filter = ['movement_type', 'created_at']
    search_fields = ['product__name', 'reference_number']
    readonly_fields = ['created_at']

@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ['prescription_number', 'customer', 'doctor_name', 'issue_date', 'expiry_date', 'is_filled']
    list_filter = ['is_filled', 'issue_date']
    search_fields = ['prescription_number', 'doctor_name', 'customer__name']

admin.site.site_header = 'نظام إدارة الصيدلية'
admin.site.site_title = 'لوحة تحكم الصيدلية'
admin.site.index_title = 'مرحباً بك في نظام إدارة الصيدلية'