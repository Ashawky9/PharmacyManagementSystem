# pharmacy/management/commands/check_expired.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from pharmacy.models import Product, StockMovement
from datetime import timedelta

class Command(BaseCommand):
    help = 'التحقق من المنتجات منتهية الصلاحية وتحديث المخزون'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='عرض المنتجات منتهية الصلاحية دون تحديث',
        )
    
    def handle(self, *args, **options):
        today = timezone.now().date()
        dry_run = options['dry_run']
        
        # المنتجات منتهية الصلاحية
        expired_products = Product.objects.filter(
            expiry_date__lt=today,
            quantity__gt=0,
            is_active=True
        )
        
        if dry_run:
            self.stdout.write(self.style.WARNING('=== وضع المحاكاة (Dry Run) ==='))
            self.stdout.write(f'عدد المنتجات منتهية الصلاحية: {expired_products.count()}\n')
            
            for product in expired_products:
                self.stdout.write(f'- {product.name}: {product.quantity} وحدة (انتهت في {product.expiry_date})')
        else:
            for product in expired_products:
                self.stdout.write(f'معالجة المنتج: {product.name}')
                
                # تسجيل حركة المخزون
                StockMovement.objects.create(
                    product=product,
                    movement_type='expired',
                    quantity=product.quantity,
                    old_quantity=product.quantity,
                    new_quantity=0,
                    notes=f'تم إتلاف المنتج لانتهاء صلاحيته في {product.expiry_date}'
                )
                
                # تحديث الكمية
                product.quantity = 0
                product.save()
                
                self.stdout.write(self.style.SUCCESS(f'✓ تم تحديث {product.name}'))
            
            self.stdout.write(self.style.SUCCESS(f'\nتم معالجة {expired_products.count()} منتج منتهي الصلاحية'))