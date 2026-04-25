# pharmacy/urls.py
from django.urls import path, include
from django.views.generic import TemplateView
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'products', views.ProductViewSet)
router.register(r'categories', views.CategoryViewSet)
router.register(r'suppliers', views.SupplierViewSet)
router.register(r'customers', views.CustomerViewSet)
router.register(r'sales', views.SaleViewSet)
router.register(r'prescriptions', views.PrescriptionViewSet)
router.register(r'stock-movements', views.StockMovementViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('export/products/', views.export_products_excel, name='export_products'),
    path('export/sales/', views.export_sales_excel, name='export_sales'),
    path('invoice/<int:sale_id>/pdf/', views.generate_invoice_pdf, name='invoice_pdf'),
    path('dashboard/stats/', views.dashboard_stats, name='dashboard_stats'),
    path('reports/low-stock/', views.low_stock_report, name='low_stock'),
    path('reports/expiring/', views.expiring_products_report, name='expiring_products'),
    path('reports/sales/daily/', views.daily_sales_report, name='daily_sales'),
    path('reports/sales/monthly/', views.monthly_sales_report, name='monthly_sales'),
    
    # مسارات نظام التكويد
    path('codes/generate/', views.generate_product_code, name='generate_code'),
    path('codes/batch/', views.generate_batch_number, name='generate_batch'),
    path('codes/info/<str:code>/', views.get_code_info, name='code_info'),
]