# sell_product.py
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pharmacy_system.settings')
django.setup()

from pharmacy.models import *
from decimal import Decimal
from django.contrib.auth.models import User
from django.utils import timezone
import sys

def sell_product(product_code, quantity, customer_phone=None, payment_method='cash'):
    """
    دالة لبيع منتج
    """
    try:
        # البحث عن المنتج
        product = Product.objects.get(code=product_code, is_active=True)
        
        # التحقق من الكمية
        if product.quantity < quantity:
            print(f"❌ الكمية غير كافية! المتوفر: {product.quantity}")
            return False
        
        # البحث عن العميل
        customer = None
        if customer_phone:
            customer = Customer.objects.filter(phone=customer_phone).first()
            if not customer:
                print(f"⚠️ العميل غير موجود، سيتم البيع كـ نقدي")
        
        # حساب السعر
        subtotal = product.selling_price * Decimal(str(quantity))
        tax = subtotal * Decimal('0.14')
        total = subtotal + tax
        
        # إنشاء الفاتورة
        invoice_number = f"INV-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        user = User.objects.first()
        
        sale = Sale.objects.create(
            invoice_number=invoice_number,
            customer=customer,
            user=user,
            sale_date=timezone.now(),
            subtotal=subtotal,
            discount=Decimal('0'),
            tax=tax,
            total=total,
            payment_method=payment_method,
            paid_amount=total,
            change_amount=Decimal('0')
        )
        
        # إضافة عنصر الفاتورة
        SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=quantity,
            price=product.selling_price,
            total=subtotal
        )
        
        # تحديث المخزون
        product.quantity -= quantity
        product.save()
        
        # تسجيل حركة المخزون
        StockMovement.objects.create(
            product=product,
            movement_type='sale',
            quantity=quantity,
            reference_number=invoice_number,
            user=user
        )
        
        # تحديث نقاط العميل
        if customer:
            points_earned = int(total / 100)
            customer.points += points_earned
            customer.total_purchases += total
            customer.save()
        
        # طباعة الإيصال
        print("\n" + "="*50)
        print("            فاتورة البيع")
        print("="*50)
        print(f"رقم الفاتورة: {invoice_number}")
        print(f"التاريخ: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"العميل: {customer.name if customer else 'نقدي'}")
        print("-"*50)
        print(f"المنتج: {product.name}")
        print(f"الكمية: {quantity}")
        print(f"السعر: {product.selling_price} ج.م")
        print(f"الإجمالي: {subtotal} ج.م")
        print("-"*50)
        print(f"الضريبة (14%): {tax} ج.م")
        print(f"الإجمالي النهائي: {total} ج.م")
        print(f"طريقة الدفع: {dict(Sale.PAYMENT_METHODS)[payment_method]}")
        print("="*50)
        print("شكراً لثقتكم بنا")
        print("="*50 + "\n")
        
        print(f"✅ تم البيع بنجاح!")
        return True
        
    except Product.DoesNotExist:
        print(f"❌ المنتج برقم {product_code} غير موجود")
        return False
    except Exception as e:
        print(f"❌ حدث خطأ: {str(e)}")
        return False

def main():
    print("="*50)
    print("    نظام البيع السريع - الصيدلية")
    print("="*50)
    
    # إدخال البيانات
    product_code = input("أدخل رمز المنتج: ").strip()
    quantity = Decimal(input("أدخل الكمية: ").strip())
    
    customer_phone = input("أدخل رقم هاتف العميل (اختياري): ").strip()
    if not customer_phone:
        customer_phone = None
    
    print("\nطرق الدفع:")
    print("1. نقدي (cash)")
    print("2. بطاقة ائتمان (card)")
    print("3. تأمين صحي (insurance)")
    
    payment_choice = input("اختر طريقة الدفع (1-3): ").strip()
    payment_methods = {'1': 'cash', '2': 'card', '3': 'insurance'}
    payment_method = payment_methods.get(payment_choice, 'cash')
    
    # تنفيذ البيع
    sell_product(product_code, quantity, customer_phone, payment_method)

if __name__ == "__main__":
    main()