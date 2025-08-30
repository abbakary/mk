from django.urls import path
from . import views

app_name = 'tracker'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('site-admin/', views.admin_site_dashboard, name='admin_site_dashboard'),
    path('site-admin/inventory/', views.admin_inventory, name='admin_inventory'),
    path('site-admin/users/', views.admin_users, name='admin_users'),
    path('', views.dashboard, name='dashboard'),
    path('customers/new/', views.registration_wizard, name='customer_new'),
    path('customers/', views.customer_list, name='customers'),
    path('orders/', views.order_list, name='orders'),
    path('orders/new/', views.order_quick_create, name='order_new'),
    path('orders/<uuid:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<uuid:order_id>/update-status/', views.order_update_status, name='order_update_status'),
    path('search/', views.search, name='search'),
    # API endpoints for dashboard charts
    path('api/dashboard/metrics/', views.api_dashboard_metrics, name='api_dashboard_metrics'),
    path('api/dashboard/orders-series/', views.api_orders_series, name='api_orders_series'),
    path('api/dashboard/status-breakdown/', views.api_status_breakdown, name='api_status_breakdown'),
]
