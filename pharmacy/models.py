from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
import uuid

class Category(models.Model):
    """تصنيف المنتجات"""
    name = models.CharField(max_length=100, verbose_name="اسم التصنيف")
    description = models.TextField(blank=True, null=True, verbose_name="الوصف")
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, verbose_name="التصنيف الأب")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "تصنيف"
        verbose_name_plural = "التصنيفات"
        ordering = ['name']
    
    def __str__(self):
        return self.name

class Supplier(models.Model):
    """الموردون"""
    name = models.CharField(max_length=200, verbose_name="اسم المورد")
    phone = models.CharField(max_length=20, verbose_name="الهاتف")
    email = models.EmailField(blank=True, null=True, verbose_name="البريد الإلكتروني")
    address = models.TextField(blank=True, null=True, verbose_name="العنوان")
    tax_number = models.CharField(max_length=50, blank=True, null=True, verbose_name="الرقم الضريبي")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    is_active = models.BooleanField(default=True, verbose_name="نشط")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "مورد"
        verbose_name_plural = "الموردون"
    
    def __str__(self):
        return self.name

class Product(models.Model):
    """المنتجات (الأدوية)"""
    PRODUCT_TYPES = [
        ('medicine', 'دواء'),
        ('medical_supply', 'مستلزمات طبية'),
        ('cosmetic', 'مستحضرات تجميل'),
        ('other', 'أخرى'),
    ]
    
    code = models.CharField(max_length=50, unique=True, verbose_name="رمز المنتج")
    barcode = models.CharField(max_length=100, unique=True, blank=True, null=True, verbose_name="الباركود")
    name = models.CharField(max_length=200, verbose_name="اسم المنتج")
    scientific_name = models.CharField(max_length=200, blank=True, null=True, verbose_name="الاسم العلمي")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, verbose_name="التصنيف")
    product_type = models.CharField(max_length=20, choices=PRODUCT_TYPES, default='medicine', verbose_name="نوع المنتج")
    
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="الكمية الحالية")
    min_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=10, verbose_name="الحد الأدنى للتنبيه")
    unit = models.CharField(max_length=20, default='قطعة', verbose_name="الوحدة")
    
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الشراء")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر البيع")
    wholesale_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الجملة")
    
    expiry_date = models.DateField(verbose_name="تاريخ الانتهاء")
    manufacturing_date = models.DateField(verbose_name="تاريخ التصنيع")
    batch_number = models.CharField(max_length=50, verbose_name="رقم الدفعة")
    
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, verbose_name="المورد")
    requires_prescription = models.BooleanField(default=False, verbose_name="يحتاج وصفة طبية")
    description = models.TextField(blank=True, null=True, verbose_name="الوصف")
    side_effects = models.TextField(blank=True, null=True, verbose_name="الآثار الجانبية")
    storage_conditions = models.TextField(blank=True, null=True, verbose_name="شروط التخزين")
    is_active = models.BooleanField(default=True, verbose_name="نشط")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "منتج"
        verbose_name_plural = "المنتجات"
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - {self.code}"
    
    @property
    def is_expiring_soon(self):
        return (self.expiry_date - timezone.now().date()).days <= 30
    
    @property
    def is_low_stock(self):
        return self.quantity <= self.min_quantity
    # نظام التكويد المتقدم
    parent_product = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="المنتج الأب")
    is_kit = models.BooleanField(default=False, verbose_name="مجموعة منتجات")
    kit_products = models.ManyToManyField('self', through='ProductKit', related_name='kit_members', blank=True, verbose_name="منتجات المجموعة")
    
    # معلومات إضافية للتكويد
    brand = models.CharField(max_length=100, blank=True, null=True, verbose_name="العلامة التجارية")
    manufacturer = models.CharField(max_length=200, blank=True, null=True, verbose_name="الشركة المصنعة")
    country_of_origin = models.CharField(max_length=100, blank=True, null=True, verbose_name="بلد المنشأ")
    
    # أكواد إضافية
    gtin = models.CharField(max_length=14, blank=True, null=True, verbose_name="GTIN")
    manufacturer_code = models.CharField(max_length=50, blank=True, null=True, verbose_name="رمز الشركة المصنعة")
    internal_code = models.CharField(max_length=50, blank=True, null=True, unique=True, verbose_name="الكود الداخلي")

class ProductKit(models.Model):
    """نموذج ربط منتجات المجموعة"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='kit_parents')
    kit_product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='kit_children')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1, verbose_name="الكمية")
    
    class Meta:
        unique_together = ['product', 'kit_product']

class ProductBarcode(models.Model):
    """نموذج لأكواد الباركود المتعددة"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='barcodes')
    barcode = models.CharField(max_length=100, unique=True, verbose_name="الباركود")
    barcode_type = models.CharField(max_length=50, choices=[
        ('EAN13', 'EAN-13'),
        ('EAN8', 'EAN-8'),
        ('UPC', 'UPC'),
        ('CODE128', 'Code 128'),
        ('QR', 'QR Code'),
    ], default='EAN13', verbose_name="نوع الباركود")
    is_primary = models.BooleanField(default=False, verbose_name="باركود رئيسي")
    created_at = models.DateTimeField(auto_now_add=True)
class Customer(models.Model):
    """العملاء"""
    name = models.CharField(max_length=200, verbose_name="اسم العميل")
    phone = models.CharField(max_length=20, verbose_name="الهاتف")
    email = models.EmailField(blank=True, null=True, verbose_name="البريد الإلكتروني")
    address = models.TextField(blank=True, null=True, verbose_name="العنوان")
    birth_date = models.DateField(blank=True, null=True, verbose_name="تاريخ الميلاد")
    medical_history = models.TextField(blank=True, null=True, verbose_name="التاريخ الطبي")
    allergies = models.TextField(blank=True, null=True, verbose_name="الحساسية")
    points = models.IntegerField(default=0, verbose_name="نقاط الولاء")
    total_purchases = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="إجمالي المشتريات")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "عميل"
        verbose_name_plural = "العملاء"
    
    def __str__(self):
        return self.name

class Sale(models.Model):
    """سجل المبيعات"""
    PAYMENT_METHODS = [
        ('cash', 'نقدي'),
        ('card', 'بطاقة ائتمان'),
        ('insurance', 'تأمين صحي'),
    ]
    
    invoice_number = models.CharField(max_length=50, unique=True, verbose_name="رقم الفاتورة")
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="العميل")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="المستخدم")
    sale_date = models.DateTimeField(default=timezone.now, verbose_name="تاريخ البيع")
    
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="المجموع الفرعي")
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="الخصم")
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="الضريبة")
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="الإجمالي")
    
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash', verbose_name="طريقة الدفع")
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="المبلغ المدفوع")
    change_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="الباقي")
    
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    is_returned = models.BooleanField(default=False, verbose_name="مرتجع")
    
    class Meta:
        verbose_name = "بيع"
        verbose_name_plural = "المبيعات"
        ordering = ['-sale_date']
    
    def __str__(self):
        return f"فاتورة #{self.invoice_number} - {self.sale_date}"

class SaleItem(models.Model):
    """عناصر الفاتورة"""
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items', verbose_name="البيع")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="المنتج")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="الكمية")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="السعر")
    total = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="الإجمالي")
    
    def save(self, *args, **kwargs):
        self.total = self.quantity * self.price
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = "عنصر فاتورة"
        verbose_name_plural = "عناصر الفاتورة"

class StockMovement(models.Model):
    """حركات المخزون"""
    MOVEMENT_TYPES = [
        ('purchase', 'شراء'),
        ('sale', 'بيع'),
        ('return', 'مرتجع'),
        ('adjustment', 'تسوية'),
        ('expired', 'منتهي الصلاحية'),
    ]
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="المنتج")
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES, verbose_name="نوع الحركة")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="الكمية")
    old_quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="الكمية القديمة")
    new_quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="الكمية الجديدة")
    reference_number = models.CharField(max_length=100, blank=True, null=True, verbose_name="الرقم المرجعي")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="المستخدم")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "حركة مخزون"
        verbose_name_plural = "حركات المخزون"
        ordering = ['-created_at']

class Prescription(models.Model):
    """الوصفات الطبية"""
    prescription_number = models.CharField(max_length=50, unique=True, verbose_name="رقم الوصفة")
    doctor_name = models.CharField(max_length=200, verbose_name="اسم الطبيب")
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, verbose_name="العميل")
    issue_date = models.DateField(default=timezone.now, verbose_name="تاريخ الإصدار")
    expiry_date = models.DateField(verbose_name="تاريخ الانتهاء")
    is_filled = models.BooleanField(default=False, verbose_name="تم الصرف")
    filled_date = models.DateField(blank=True, null=True, verbose_name="تاريخ الصرف")
    notes = models.TextField(blank=True, null=True, verbose_name="ملاحظات")
    sale = models.OneToOneField(Sale, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="البيع المرتبط")
    
    class Meta:
        verbose_name = "وصفة طبية"
        verbose_name_plural = "الوصفات الطبية"
    
    def __str__(self):
        return f"وصفة #{self.prescription_number} - {self.customer.name}"

class PrescriptionItem(models.Model):
    """عناصر الوصفة الطبية"""
    prescription = models.ForeignKey(Prescription, on_delete=models.CASCADE, related_name='items', verbose_name="الوصفة")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="المنتج")
    dosage = models.CharField(max_length=100, verbose_name="الجرعة")
    duration = models.CharField(max_length=100, verbose_name="المدة")
    instructions = models.TextField(verbose_name="تعليمات")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="الكمية")