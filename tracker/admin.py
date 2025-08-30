from django.contrib import admin
from .models import Customer, Vehicle, ServiceType, Order, InventoryItem

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "customer_type", "created_at")
    search_fields = ("full_name", "phone", "email")

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("plate_number", "customer", "vehicle_type", "make", "model")
    search_fields = ("plate_number",)

@admin.register(ServiceType)
class ServiceTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "order_type", "status", "priority", "arrival_time", "leave_time")
    list_filter = ("order_type", "status", "priority")
    search_fields = ("order_number", "customer__full_name", "customer__phone")
    filter_horizontal = ("service_types",)

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "quantity", "unit_price", "updated_at")
    search_fields = ("name", "sku")
