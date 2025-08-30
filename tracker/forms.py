from __future__ import annotations
from typing import Any
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Customer, Vehicle, Order, ServiceType


PHONE_REGEX = r"^[0-9+()\-\s]{7,20}$"


class CustomerBasicForm(forms.ModelForm):
    phone = forms.RegexField(regex=PHONE_REGEX, max_length=50, help_text="Include country code if possible.")

    class Meta:
        model = Customer
        fields = [
            'full_name', 'phone', 'email', 'address', 'customer_type', 'notes'
        ]
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_full_name(self) -> str:
        name = (self.cleaned_data.get('full_name') or '').strip()
        if not name:
            raise ValidationError('Full name is required.')
        return name

    def clean_email(self) -> str:
        email = (self.cleaned_data.get('email') or '').strip()
        return email.lower()


class IntentForm(forms.Form):
    INTENT_SERVICE = 'service'
    INTENT_QUESTION = 'question'
    INTENT_CHOICES = [
        (INTENT_SERVICE, 'I need a service'),
        (INTENT_QUESTION, 'I just have a question'),
    ]
    intent = forms.ChoiceField(choices=INTENT_CHOICES, widget=forms.RadioSelect)


class ServiceCategoryForm(forms.Form):
    CATEGORY_TIRE = 'tire_sales'
    CATEGORY_CAR = 'car_service'
    SERVICE_CHOICES = [
        (CATEGORY_TIRE, 'Tire Sales'),
        (CATEGORY_CAR, 'Car Service'),
    ]
    category = forms.ChoiceField(choices=SERVICE_CHOICES, widget=forms.RadioSelect)


class TireSalesForm(forms.Form):
    item_name = forms.CharField(max_length=128)
    brand = forms.CharField(max_length=128)
    quantity = forms.IntegerField(min_value=1)
    tire_type = forms.CharField(max_length=64)
    priority = forms.ChoiceField(choices=Order.PRIORITIES)
    description = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)

    def clean_item_name(self) -> str:
        v = (self.cleaned_data.get('item_name') or '').strip()
        if not v:
            raise ValidationError('Item name is required for tire sales.')
        return v

    def clean_brand(self) -> str:
        v = (self.cleaned_data.get('brand') or '').strip()
        if not v:
            raise ValidationError('Brand is required for tire sales.')
        return v

    def clean_tire_type(self) -> str:
        v = (self.cleaned_data.get('tire_type') or '').strip()
        if not v:
            raise ValidationError('Tire type is required for tire sales.')
        return v


class CarServiceForm(forms.Form):
    service_types = forms.ModelMultipleChoiceField(
        queryset=ServiceType.objects.none(), required=False, widget=forms.CheckboxSelectMultiple
    )
    plate_number = forms.CharField(max_length=32)
    make = forms.CharField(max_length=64, required=False)
    model = forms.CharField(max_length=64, required=False)
    vehicle_type = forms.ChoiceField(choices=Vehicle.VEHICLE_TYPES)
    problem_description = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}))
    estimated_duration = forms.DurationField(help_text="e.g. 2:00:00 for 2 hours")
    priority = forms.ChoiceField(choices=Order.PRIORITIES)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields['service_types'].queryset = ServiceType.objects.order_by('name')

    def clean_plate_number(self) -> str:
        v = (self.cleaned_data.get('plate_number') or '').strip().upper()
        if not v:
            raise ValidationError('Vehicle plate number is required.')
        return v

    def clean_estimated_duration(self):
        d = self.cleaned_data.get('estimated_duration')
        if d is None:
            raise ValidationError('Estimated duration is required.')
        if d.total_seconds() <= 0:
            raise ValidationError('Estimated duration must be positive.')
        return d

    def clean(self) -> dict:
        data = super().clean()
        services = data.get('service_types')
        if not services or len(services) == 0:
            self.add_error('service_types', 'Select at least one service type.')
        desc = (data.get('problem_description') or '').strip()
        if not desc:
            self.add_error('problem_description', 'Problem description is required.')
        return data


class StatusUpdateForm(forms.ModelForm):
    status = forms.ChoiceField(choices=Order.STATUSES)

    class Meta:
        model = Order
        fields = ['status']


class OrderQuickCreateForm(forms.Form):
    full_name = forms.CharField(max_length=255)
    phone = forms.RegexField(regex=PHONE_REGEX, max_length=50)
    order_type = forms.ChoiceField(choices=Order.ORDER_TYPES)

    def clean_full_name(self) -> str:
        return (self.cleaned_data.get('full_name') or '').strip()


class SearchForm(forms.Form):
    q = forms.CharField(max_length=128, required=False, label='Search')


class InventoryItemForm(forms.ModelForm):
    class Meta:
        from .models import InventoryItem
        model = InventoryItem
        fields = ["name", "sku", "quantity", "unit_price"]

    def clean_q(self) -> str:
        return (self.cleaned_data.get('q') or '').strip()
