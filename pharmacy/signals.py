# pharmacy/signals.py
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models import Product, StockMovement
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Product)
def check_low_stock(sender, instance, created, **kwargs):
    """التحقق من المخزون المنخفض وإرسال تنبيه"""
    if instance.is_low_stock and instance.quantity > 0:
        logger.warning(f'Low stock alert: {instance.name} has only {instance.quantity} units left')
        
        # يمكن إرسال بريد إلكتروني للمسؤول
        # send_mail(
        #     f'تنبيه: مخزون منخفض - {instance.name}',
        #     f'المنتج {instance.name} لديه {instance.quantity} وحدة فقط متبقية. الحد الأدنى: {instance.min_quantity}',
        #     settings.DEFAULT_FROM_EMAIL,
        #     [settings.ADMIN_EMAIL],
        #     fail_silently=True,
        # )

@receiver(post_save, sender=StockMovement)
def log_stock_movement(sender, instance, created, **kwargs):
    """تسجيل حركات المخزون في سجل النظام"""
    if created:
        logger.info(
            f'Stock movement: {instance.get_movement_type_display()} - '
            f'{instance.quantity} units of {instance.product.name} '
            f'by {instance.user.username if instance.user else "System"}'
        )