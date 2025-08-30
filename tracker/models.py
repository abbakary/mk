from __future__ import annotations
from django.db import models
from django.utils import timezone
import uuid


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Customer(TimeStampedModel):
    PERSONAL = 'personal'
    BUSINESS = 'business'
    GOVERNMENT = 'government'
    NGO = 'ngo'
    BODA = 'boda_boda'
    CUSTOMER_TYPES = [
        (PERSONAL, 'Personal'),
        (BUSINESS, 'Business/Private'),
        (GOVERNMENT, 'Government'),
        (NGO, 'NGO'),
        (BODA, 'Boda-boda'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=50, db_index=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    customer_type = models.CharField(max_length=32, choices=CUSTOMER_TYPES, default=PERSONAL)
    notes = models.TextField(blank=True)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.phone})"


class Vehicle(TimeStampedModel):
    VEHICLE_TYPES = [
        ('car', 'Car'),
        ('truck', 'Truck'),
        ('motorcycle', 'Motorcycle'),
        ('van', 'Van'),
        ('other', 'Other'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='vehicles')
    plate_number = models.CharField(max_length=32)
    make = models.CharField(max_length=64, blank=True)
    model = models.CharField(max_length=64, blank=True)
    vehicle_type = models.CharField(max_length=32, choices=VEHICLE_TYPES, default='car')

    class Meta:
        unique_together = ('customer', 'plate_number')

    def __str__(self) -> str:
        return f"{self.plate_number}"


class ServiceType(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128, unique=True)

    def __str__(self) -> str:
        return self.name


class InventoryItem(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128)
    sku = models.CharField(max_length=64, unique=True)
    quantity = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self) -> str:
        return f"{self.name} ({self.sku})"


class Order(TimeStampedModel):
    SALES = 'sales'
    SERVICE = 'service'
    ORDER_TYPES = [
        (SALES, 'Tire Sales'),
        (SERVICE, 'Car Service'),
    ]

    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    ON_HOLD = 'on_hold'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    STATUSES = [
        (PENDING, 'Pending'),
        (IN_PROGRESS, 'In Progress'),
        (ON_HOLD, 'On Hold'),
        (COMPLETED, 'Completed'),
        (CANCELLED, 'Cancelled'),
    ]

    LOW = 'low'
    NORMAL = 'normal'
    HIGH = 'high'
    URGENT = 'urgent'
    PRIORITIES = [
        (LOW, 'Low'),
        (NORMAL, 'Normal'),
        (HIGH, 'High'),
        (URGENT, 'Urgent'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=20, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='orders')
    order_type = models.CharField(max_length=16, choices=ORDER_TYPES)
    status = models.CharField(max_length=16, choices=STATUSES, default=PENDING)
    priority = models.CharField(max_length=16, choices=PRIORITIES, default=NORMAL)
    description = models.TextField(blank=True)
    estimated_completion = models.DateTimeField(null=True, blank=True)

    # Arrival at office captured at creation; leave_time auto-set on completed
    arrival_time = models.DateTimeField(default=timezone.now)
    leave_time = models.DateTimeField(null=True, blank=True)

    # Tire sales fields
    tire_item_name = models.CharField(max_length=128, blank=True)
    tire_brand = models.CharField(max_length=128, blank=True)
    tire_quantity = models.PositiveIntegerField(default=0)
    tire_type = models.CharField(max_length=64, blank=True)

    # Car service fields
    service_types = models.ManyToManyField(ServiceType, blank=True, related_name='orders')
    vehicle = models.ForeignKey(Vehicle, null=True, blank=True, on_delete=models.SET_NULL, related_name='orders')

    def mark_completed(self) -> None:
        if not self.leave_time:
            self.leave_time = timezone.now()
        self.status = self.COMPLETED

    def save(self, *args, **kwargs):
        if self.status == self.COMPLETED and self.leave_time is None:
            self.leave_time = timezone.now()
        super().save(*args, **kwargs)

    def duration_minutes(self) -> int | None:
        if self.leave_time:
            delta = self.leave_time - self.arrival_time
            return int(delta.total_seconds() // 60)
        return None

    def __str__(self) -> str:
        return f"{self.order_number} - {self.customer.full_name}"
