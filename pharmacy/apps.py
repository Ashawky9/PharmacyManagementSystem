# pharmacy/apps.py
from django.apps import AppConfig

class PharmacyConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'pharmacy'
    verbose_name = 'نظام الصيدلية'
    
    def ready(self):
        import pharmacy.signals