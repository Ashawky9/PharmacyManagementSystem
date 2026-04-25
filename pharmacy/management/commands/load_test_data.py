# pharmacy/management/commands/load_test_data.py
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from pharmacy.models import *
from decimal import Decimal
from datetime import date, timedelta
import random

class Command(BaseCommand):
    help = 'تحميل بيانات تجريبية للنظام'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('بدء تحميل البيانات التجريبية...'))
        
        # إنشاء مستخدمين
        self.create_users()
        
        # إنشاء التصنيفات
        self.create_categories()
        
        # إنشاء الموردين
        self.create_suppliers()
        
        # إنشاء المنتجات
        self.create_products()
        
        # إنشاء العملاء
        self.create_customers()
        
        # إنشاء المبيعات
        self.create_sales()
        
        # إنشاء الوصفات الطبية
        self.create_prescriptions()
        
        self.stdout.write(self.style.SUCCESS('✅ تم تحميل البيانات التجريبية بنجاح!'))
    
    def create_users(self):
        self.stdout.write('📝 إنشاء المستخدمين...')
        
        # إنشاء مشرف
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@pharmacy.com', 'admin123')
            self.stdout.write('  ✓ تم إنشاء المستخدم admin')
        
        # إنشاء صيدلي
        if not User.objects.filter(username='pharmacist').exists():
            pharmacist = User.objects.create_user('pharmacist', 'pharmacist@pharmacy.com', 'pharmacy123')
            pharmacist.is_staff = True
            pharmacist.save()
            self.stdout.write('  ✓ تم إنشاء المستخدم pharmacist')
        
        # إنشاء محاسب
        if not User.objects.filter(username='accountant').exists():
            accountant = User.objects.create_user('accountant', 'accountant@pharmacy.com', 'account123')
            accountant.is_staff = True
            accountant.save()
            self.stdout.write('  ✓ تم إنشاء المستخدم accountant')
    
    def create_categories(self):
        self.stdout.write('📁 إنشاء التصنيفات...')
        
        categories = [
            {'name': 'أدوية', 'description': 'الأدوية والمستحضرات الطبية'},
            {'name': 'مستلزمات طبية', 'description': 'المستلزمات الطبية والأجهزة'},
            {'name': 'مستحضرات تجميل', 'description': 'منتجات العناية بالبشرة والشعر'},
            {'name': 'فيتامينات ومكملات', 'description': 'فيتامينات ومكملات غذائية'},
            {'name': 'عناية بالأطفال', 'description': 'منتجات العناية بالأطفال والرضع'},
        ]
        
        for cat in categories:
            Category.objects.get_or_create(name=cat['name'], defaults=cat)
            self.stdout.write(f'  ✓ تم إنشاء تصنيف {cat["name"]}')
    
    def create_suppliers(self):
        self.stdout.write('🏢 إنشاء الموردين...')
        
        suppliers = [
            {'name': 'شركة الأدوية العربية', 'phone': '01234567890', 'email': 'info@arabpharma.com', 'address': 'القاهرة'},
            {'name': 'المستلزمات الطبية المتحدة', 'phone': '01123456789', 'email': 'sales@medical-sup.com', 'address': 'الإسكندرية'},
            {'name': 'شركة الجمال للتجميل', 'phone': '01098765432', 'email': 'info@beauty.com', 'address': 'الجيزة'},
            {'name': 'فيتامينات المستقبل', 'phone': '01555555555', 'email': 'info@futurevitamins.com', 'address': 'القاهرة الجديدة'},
        ]
        
        for sup in suppliers:
            Supplier.objects.get_or_create(name=sup['name'], defaults=sup)
            self.stdout.write(f'  ✓ تم إنشاء مورد {sup["name"]}')
    
    def create_products(self):
        self.stdout.write('💊 إنشاء المنتجات...')
        
        category = Category.objects.first()
        supplier = Supplier.objects.first()
        
        products = [
            {'code': 'MED001', 'name': 'باراسيتامول 500 مجم', 'price': 15.00, 'quantity': 150, 'prescription': False},
            {'code': 'MED002', 'name': 'ايبوبروفين 400 مجم', 'price': 25.00, 'quantity': 100, 'prescription': False},
            {'code': 'MED003', 'name': 'أموكسيسيلين 500 مجم', 'price': 35.00, 'quantity': 80, 'prescription': True},
            {'code': 'MED004', 'name': 'فيتامين سي 1000 مجم', 'price': 45.00, 'quantity': 200, 'prescription': False},
            {'code': 'MED005', 'name': 'زنك 50 مجم', 'price': 30.00, 'quantity': 300, 'prescription': False},
            {'code': 'MED006', 'name': 'أوميجا 3', 'price': 85.00, 'quantity': 70, 'prescription': False},
            {'code': 'MED007', 'name': 'كالسيوم مع فيتامين د', 'price': 50.00, 'quantity': 110, 'prescription': False},
            {'code': 'MED008', 'name': 'مضاد حيوي كليندامايسين', 'price': 55.00, 'quantity': 60, 'prescription': True},
            {'code': 'SUP001', 'name': 'ضمادات معقمة', 'price': 5.00, 'quantity': 500, 'prescription': False},
            {'code': 'SUP002', 'name': 'شاش طبي', 'price': 8.00, 'quantity': 300, 'prescription': False},
            {'code': 'COS001', 'name': 'كريم ترطيب', 'price': 60.00, 'quantity': 120, 'prescription': False},
            {'code': 'COS002', 'name': 'شامبو طبي', 'price': 75.00, 'quantity': 90, 'prescription': False},
        ]
        
        for p in products:
            product, created = Product.objects.get_or_create(
                code=p['code'],
                defaults={
                    'name': p['name'],
                    'category': category,
                    'product_type': 'medicine' if p['code'].startswith('MED') else ('medical_supply' if p['code'].startswith('SUP') else 'cosmetic'),
                    'quantity': p['quantity'],
                    'min_quantity': 20,
                    'unit': 'علبة',
                    'purchase_price': Decimal(str(p['price'] * 0.7)),
                    'selling_price': Decimal(str(p['price'])),
                    'wholesale_price': Decimal(str(p['price'] * 0.85)),
                    'expiry_date': date.today() + timedelta(days=365),
                    'manufacturing_date': date.today() - timedelta(days=180),
                    'batch_number': f"BATCH-{p['code']}",
                    'supplier': supplier,
                    'requires_prescription': p['prescription'],
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'  ✓ تم إنشاء منتج {p["name"]}')
    
    def create_customers(self):
        self.stdout.write('👥 إنشاء العملاء...')
        
        customers = [
            {'name': 'أحمد محمد علي', 'phone': '01012345678', 'email': 'ahmed@example.com', 'points': 150},
            {'name': 'سارة أحمد إبراهيم', 'phone': '01123456789', 'email': 'sara@example.com', 'points': 320},
            {'name': 'محمد عبد الله', 'phone': '01234567890', 'email': 'mohamed@example.com', 'points': 85},
            {'name': 'فاطمة حسن', 'phone': '01555555555', 'email': 'fatma@example.com', 'points': 200},
            {'name': 'علي محمود', 'phone': '01666666666', 'email': 'ali@example.com', 'points': 50},
        ]
        
        for c in customers:
            Customer.objects.get_or_create(
                phone=c['phone'],
                defaults={
                    'name': c['name'],
                    'email': c['email'],
                    'points': c['points'],
                    'total_purchases': 0
                }
            )
            self.stdout.write(f'  ✓ تم إنشاء عميل {c["name"]}')
    
    def create_sales(self):
        self.stdout.write('💰 إنشاء المبيعات...')
        
        from django.utils import timezone
        from decimal import Decimal
        
        products = list(Product.objects.all())
        customers = list(Customer.objects.all())
        user = User.objects.first()
        
        for i in range(20):  # إنشاء 20 فاتورة
            customer = random.choice(customers) if random.choice([True, False]) else None
            num_items = random.randint(1, 4)
            selected_products = random.sample(products, min(num_items, len(products)))
            
            subtotal = Decimal('0')
            items = []
            
            for product in selected_products:
                quantity = Decimal(str(random.randint(1, 3)))
                total = product.selling_price * quantity
                subtotal += total
                items.append({'product': product, 'quantity': quantity, 'price': product.selling_price, 'total': total})
            
            discount = Decimal(str(random.randint(0, 50))) if random.choice([True, False]) else Decimal('0')
            tax = subtotal * Decimal('0.14')
            total = subtotal - discount + tax
            paid_amount = total
            change_amount = Decimal('0')
            
            sale = Sale.objects.create(
                invoice_number=self.generate_invoice_number(),
                customer=customer,
                user=user,
                sale_date=timezone.now() - timedelta(days=random.randint(0, 30)),
                subtotal=subtotal,
                discount=discount,
                tax=tax,
                total=total,
                payment_method=random.choice(['cash', 'card', 'insurance']),
                paid_amount=paid_amount,
                change_amount=change_amount,
                notes=''
            )
            
            for item in items:
                SaleItem.objects.create(
                    sale=sale,
                    product=item['product'],
                    quantity=item['quantity'],
                    price=item['price'],
                    total=item['total']
                )
                
                # تحديث المخزون
                item['product'].quantity -= item['quantity']
                item['product'].save()
                
                # تسجيل حركة المخزون
                StockMovement.objects.create(
                    product=item['product'],
                    movement_type='sale',
                    quantity=item['quantity'],
                    reference_number=sale.invoice_number,
                    user=user
                )
            
            # تحديث نقاط العميل
            if customer:
                customer.points += int(total / 100)
                customer.total_purchases += total
                customer.save()
            
            self.stdout.write(f'  ✓ تم إنشاء فاتورة رقم {sale.invoice_number}')
    
    def create_prescriptions(self):
        self.stdout.write('📋 إنشاء الوصفات الطبية...')
        
        customers = list(Customer.objects.all())
        products = list(Product.objects.filter(requires_prescription=True))
        
        for i in range(5):
            customer = random.choice(customers)
            prescription = Prescription.objects.create(
                prescription_number=f"RX-2024-{i+1:04d}",
                doctor_name=f"د. {random.choice(['أحمد', 'محمد', 'سارة', 'نور'])}",
                customer=customer,
                issue_date=date.today() - timedelta(days=random.randint(1, 10)),
                expiry_date=date.today() + timedelta(days=random.randint(10, 30)),
                notes="الوصفة الطبية"
            )
            
            for product in random.sample(products, min(2, len(products))):
                PrescriptionItem.objects.create(
                    prescription=prescription,
                    product=product,
                    dosage=f"{random.randint(1, 2)} قرص {random.choice(['صباحاً', 'مساءً', 'صباحاً ومساءً'])}",
                    duration=f"{random.randint(3, 7)} أيام",
                    instructions="يؤخذ بعد الأكل",
                    quantity=Decimal(str(random.randint(1, 2)))
                )
            
            self.stdout.write(f'  ✓ تم إنشاء وصفة رقم {prescription.prescription_number}')
    
    def generate_invoice_number(self):
        from django.utils import timezone
        today = timezone.now()
        prefix = f"INV-{today.strftime('%Y%m%d')}"
        last_sale = Sale.objects.filter(invoice_number__startswith=prefix).order_by('-id').first()
        
        if last_sale:
            last_number = int(last_sale.invoice_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f"{prefix}-{new_number:04d}"