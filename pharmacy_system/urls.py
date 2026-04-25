# pharmacy_system/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from pharmacy.views import export_products_excel, export_sales_excel

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('pharmacy.urls')),  # جميع مسارات API تحت api/
    path('export/products/', export_products_excel, name='export_products'),
    path('export/sales/', export_sales_excel, name='export_sales'),
    path('pos/', TemplateView.as_view(template_name='pharmacy/pos.html'), name='pos'),  # أضف هذا السطر
    path('', TemplateView.as_view(template_name='pharmacy/dashboard.html'), name='dashboard'),
    path('codes/', TemplateView.as_view(template_name='pharmacy/code_manager.html'), name='code_manager'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)