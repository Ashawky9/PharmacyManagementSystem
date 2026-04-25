# pharmacy/code_generator.py
import random
import string
from datetime import datetime

class ProductCodeGenerator:
    """
    نظام متكامل لتوليد أكواد المنتجات
    """
    
    @staticmethod
    def generate_simple_code(category_code, sequence):
        """
        توليد كود بسيط: CAT001, CAT002
        """
        return f"{category_code}{sequence:04d}"
    
    @staticmethod
    def generate_hierarchical_code(category_code, subcategory_code, sequence):
        """
        توليد كود هرمي: CAT-SUB-001
        """
        return f"{category_code}-{subcategory_code}-{sequence:04d}"
    
    @staticmethod
    def generate_smart_code(product_type, category_id, supplier_id, sequence):
        """
        توليد كود ذكي يحتوي على معلومات المنتج
        """
        type_map = {
            'medicine': 'MED',
            'medical_supply': 'SUP',
            'cosmetic': 'COS',
            'other': 'OTH'
        }
        product_code = type_map.get(product_type, 'PRD')
        return f"{product_code}-{category_id:02d}-{supplier_id:02d}-{sequence:04d}"
    
    @staticmethod
    def generate_ean13(country_code="628", manufacturer_code=None, product_code=None):
        """
        توليد كود EAN-13 (باركود)
        """
        if not manufacturer_code:
            manufacturer_code = str(random.randint(10000, 99999))
        if not product_code:
            product_code = str(random.randint(10000, 99999))
        
        base = f"{country_code}{manufacturer_code}{product_code}"
        
        # حساب الرقم الاختباري
        def calculate_check_digit(code):
            total = 0
            for i, digit in enumerate(code):
                weight = 3 if (i % 2 == 1) else 1
                total += int(digit) * weight
            check = (10 - (total % 10)) % 10
            return str(check)
        
        check_digit = calculate_check_digit(base)
        return f"{base}{check_digit}"
    
    @staticmethod
    def generate_qr_code_data(product_id, product_code, product_name):
        """
        توليد بيانات QR Code للمنتج
        """
        return f"""
        PRODUCT DATA:
        ID: {product_id}
        Code: {product_code}
        Name: {product_name}
        Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
    
    @staticmethod
    def generate_batch_number():
        """
        توليد رقم دفعة عشوائي
        """
        date_str = datetime.now().strftime('%Y%m%d')
        random_num = random.randint(1000, 9999)
        return f"BATCH-{date_str}-{random_num}"
    
    @staticmethod
    def generate_serial_number(prefix="SN"):
        """
        توليد رقم تسلسي فريد
        """
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return f"{prefix}-{random_part}"

class BarcodeGenerator:
    """
    نظام توليد الباركود
    """
    
    @staticmethod
    def generate_ean13_with_check(product_code):
        """
        توليد EAN-13 كامل مع الرقم الاختباري
        """
        if len(product_code) != 12:
            raise ValueError("يجب أن يكون الكود 12 رقم")
        
        def calculate_check_digit(code):
            total = 0
            for i, digit in enumerate(code):
                weight = 3 if (i % 2 == 1) else 1
                total += int(digit) * weight
            check = (10 - (total % 10)) % 10
            return str(check)
        
        check_digit = calculate_check_digit(product_code)
        return f"{product_code}{check_digit}"
    
    @staticmethod
    def generate_upc(product_code):
        """
        توليد UPC
        """
        if len(product_code) != 11:
            raise ValueError("يجب أن يكون الكود 11 رقم")
        
        def calculate_check_digit(code):
            total = 0
            for i, digit in enumerate(code):
                weight = 3 if (i % 2 == 1) else 1
                total += int(digit) * weight
            check = (10 - (total % 10)) % 10
            return str(check)
        
        check_digit = calculate_check_digit(product_code)
        return f"{product_code}{check_digit}"