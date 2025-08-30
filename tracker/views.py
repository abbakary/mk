from __future__ import annotations
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.db.models import Count
from django.utils import timezone
from .models import Customer, Vehicle, Order, ServiceType, InventoryItem
from .forms import (
    CustomerBasicForm,
    IntentForm,
    ServiceCategoryForm,
    TireSalesForm,
    CarServiceForm,
    StatusUpdateForm,
    OrderQuickCreateForm,
    SearchForm,
)
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
import uuid
import random


# ---------- Utilities ----------

def _generate_order_number() -> str:
    return timezone.now().strftime('%Y%m%d') + f"-{random.randint(1000, 9999)}"


# ---------- Dashboard ----------

@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    stats = {
        'customers_total': Customer.objects.count(),
        'orders_total': Order.objects.count(),
        'orders_active': Order.objects.exclude(status=Order.COMPLETED).count(),
        'orders_completed_today': Order.objects.filter(status=Order.COMPLETED, leave_time__date=timezone.localdate()).count(),
    }
    recent_orders = Order.objects.order_by('-created_at')[:10]
    return render(request, 'dashboard-02.html', {
        'stats': stats,
        'recent_orders': recent_orders,
    })


# ---------- Registration Wizard (4 steps) ----------
WIZARD_SESSION_KEY = 'registration_wizard'

def _start_wizard_session(request: HttpRequest) -> None:
    request.session[WIZARD_SESSION_KEY] = {
        'customer': {},
        'intent': None,
        'category': None,
        'service': {},
    }
    request.session.modified = True


def _get_wizard_data(request: HttpRequest) -> dict:
    return request.session.get(WIZARD_SESSION_KEY, {})


def registration_wizard(request: HttpRequest) -> HttpResponse:
    step = int(request.GET.get('step', '1'))

    # Step 1: Basic Information
    if step == 1:
        initial = _get_wizard_data(request).get('customer', {})
        if request.method == 'POST':
            form = CustomerBasicForm(request.POST)
            if form.is_valid():
                data = form.cleaned_data
                session_data = _get_wizard_data(request)
                session_data['customer'] = data
                request.session[WIZARD_SESSION_KEY] = session_data
                return redirect(f"{request.path}?step=2")
        else:
            form = CustomerBasicForm(initial=initial)
        return render(request, 'tracker/wizard_step1.html', {'form': form, 'step': 1})

    # Step 2: Intent
    if step == 2:
        initial = {'intent': _get_wizard_data(request).get('intent')}
        if request.method == 'POST':
            form = IntentForm(request.POST)
            if form.is_valid():
                session_data = _get_wizard_data(request)
                session_data['intent'] = form.cleaned_data['intent']
                request.session[WIZARD_SESSION_KEY] = session_data
                if form.cleaned_data['intent'] == IntentForm.INTENT_SERVICE:
                    return redirect(f"{request.path}?step=3")
                else:
                    return redirect(f"{request.path}?step=4")
        else:
            form = IntentForm(initial=initial)
        return render(request, 'tracker/wizard_step2.html', {'form': form, 'step': 2})

    # Step 3: Service Type selection and details
    if step == 3:
        session_data = _get_wizard_data(request)
        category_initial = {'category': session_data.get('category')}
        category_form = ServiceCategoryForm(request.POST or None, initial=category_initial)
        tire_form = None
        car_form = None

        selected_category = session_data.get('category')
        if request.method == 'POST' and category_form.is_valid():
            selected_category = category_form.cleaned_data['category']
            session_data['category'] = selected_category
            request.session[WIZARD_SESSION_KEY] = session_data

        if selected_category == ServiceCategoryForm.CATEGORY_TIRE:
            tire_form = TireSalesForm(request.POST or None, initial=session_data.get('service'))
            if request.method == 'POST' and 'item_name' in request.POST and tire_form.is_valid():
                session_data['service'] = tire_form.cleaned_data
                request.session[WIZARD_SESSION_KEY] = session_data
                return redirect(f"{request.path}?step=4")
        elif selected_category == ServiceCategoryForm.CATEGORY_CAR:
            car_form = CarServiceForm(request.POST or None, initial=session_data.get('service'))
            if request.method == 'POST' and 'plate_number' in request.POST and car_form.is_valid():
                session_data['service'] = car_form.cleaned_data
                request.session[WIZARD_SESSION_KEY] = session_data
                return redirect(f"{request.path}?step=4")

        return render(request, 'tracker/wizard_step3.html', {
            'step': 3,
            'category_form': category_form,
            'tire_form': tire_form,
            'car_form': car_form,
        })

    # Step 4: Review & Submit
    if step == 4:
        session_data = _get_wizard_data(request)
        if request.method == 'POST':
            cust_data = session_data.get('customer', {})
            customer, _ = Customer.objects.get_or_create(
                phone=cust_data['phone'],
                defaults={
                    'full_name': cust_data['full_name'],
                    'email': cust_data.get('email', ''),
                    'address': cust_data.get('address', ''),
                    'customer_type': cust_data.get('customer_type', Customer.PERSONAL),
                    'notes': cust_data.get('notes', ''),
                }
            )

            intent = session_data.get('intent')
            category = session_data.get('category')
            service_data = session_data.get('service', {})
            order_type = Order.SERVICE
            priority = Order.NORMAL
            description = ''

            if intent == IntentForm.INTENT_SERVICE:
                if category == ServiceCategoryForm.CATEGORY_TIRE:
                    order_type = Order.SALES
                    priority = service_data.get('priority', Order.NORMAL)
                    description = service_data.get('description', '')
                    order = Order.objects.create(
                        order_number=_generate_order_number(),
                        customer=customer,
                        order_type=order_type,
                        status=Order.PENDING,
                        priority=priority,
                        description=description,
                        arrival_time=timezone.now(),
                        tire_item_name=service_data['item_name'],
                        tire_brand=service_data['brand'],
                        tire_quantity=service_data['quantity'],
                        tire_type=service_data['tire_type'],
                    )
                else:
                    # Car service
                    priority = service_data.get('priority', Order.NORMAL)
                    duration = service_data.get('estimated_duration')
                    estimated_completion = timezone.now() + duration if duration else None
                    vehicle, _ = Vehicle.objects.get_or_create(
                        customer=customer,
                        plate_number=service_data['plate_number'],
                        defaults={
                            'make': service_data.get('make', ''),
                            'model': service_data.get('model', ''),
                            'vehicle_type': service_data.get('vehicle_type', 'car'),
                        }
                    )
                    order = Order.objects.create(
                        order_number=_generate_order_number(),
                        customer=customer,
                        order_type=Order.SERVICE,
                        status=Order.PENDING,
                        priority=priority,
                        description=service_data.get('problem_description', ''),
                        arrival_time=timezone.now(),
                        estimated_completion=estimated_completion,
                        vehicle=vehicle,
                    )
                    for st in service_data.get('service_types', []):
                        order.service_types.add(st)
            else:
                # Inquiry captured as a lightweight service order
                order = Order.objects.create(
                    order_number=_generate_order_number(),
                    customer=customer,
                    order_type=Order.SERVICE,
                    status=Order.PENDING,
                    priority=Order.NORMAL,
                    description='General inquiry',
                    arrival_time=timezone.now(),
                )

            request.session.pop(WIZARD_SESSION_KEY, None)
            return redirect('tracker:order_detail', order_id=order.id)

        return render(request, 'tracker/wizard_step4.html', {
            'step': 4,
            'data': session_data,
        })

    return redirect(f"{request.path}?step=1")


# ---------- Manage / Search ----------

@login_required
def customer_list(request: HttpRequest) -> HttpResponse:
    form = SearchForm(request.GET or None)
    customers = Customer.objects.all().order_by('-created_at')
    if form.is_valid() and form.cleaned_data.get('q'):
        q = form.cleaned_data['q']
        customers = customers.filter(full_name__icontains=q) | customers.filter(phone__icontains=q)
    return render(request, 'tracker/customers.html', {'customers': customers, 'form': form})


@login_required
def order_list(request: HttpRequest) -> HttpResponse:
    form = SearchForm(request.GET or None)
    orders = Order.objects.select_related('customer').order_by('-created_at')
    if form.is_valid() and form.cleaned_data.get('q'):
        q = form.cleaned_data['q']
        orders = orders.filter(order_number__icontains=q) | orders.filter(customer__full_name__icontains=q) | orders.filter(customer__phone__icontains=q)
    return render(request, 'tracker/orders.html', {'orders': orders, 'form': form})


@login_required
def order_quick_create(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        form = OrderQuickCreateForm(request.POST)
        if form.is_valid():
            customer, _ = Customer.objects.get_or_create(
                phone=form.cleaned_data['phone'],
                defaults={'full_name': form.cleaned_data['full_name']}
            )
            order = Order.objects.create(
                order_number=_generate_order_number(),
                customer=customer,
                order_type=form.cleaned_data['order_type'],
                arrival_time=timezone.now(),
            )
            return redirect('tracker:order_detail', order_id=order.id)
    else:
        form = OrderQuickCreateForm()
    return render(request, 'tracker/order_quick_create.html', {'form': form})


@login_required
def order_detail(request: HttpRequest, order_id: uuid.UUID) -> HttpResponse:
    order = get_object_or_404(Order.objects.select_related('customer', 'vehicle'), id=order_id)
    status_form = StatusUpdateForm(instance=order)
    return render(request, 'tracker/order_detail.html', {
        'order': order,
        'status_form': status_form,
    })


@login_required
def order_update_status(request: HttpRequest, order_id: uuid.UUID) -> HttpResponse:
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        form = StatusUpdateForm(request.POST, instance=order)
        if form.is_valid():
            order = form.save()
            return redirect('tracker:order_detail', order_id=order.id)
    return redirect('tracker:order_detail', order_id=order.id)


@login_required
def search(request: HttpRequest) -> HttpResponse:
    form = SearchForm(request.GET or None)
    customers = []
    orders = []
    if form.is_valid() and form.cleaned_data.get('q'):
        q = form.cleaned_data['q']
        customers = Customer.objects.filter(full_name__icontains=q) | Customer.objects.filter(phone__icontains=q)
        orders = Order.objects.filter(order_number__icontains=q) | Order.objects.filter(customer__phone__icontains=q)
    return render(request, 'tracker/search.html', {'form': form, 'customers': customers, 'orders': orders})


# ---------- Auth ----------

def login_view(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect('tracker:admin_site_dashboard')
            return redirect('tracker:dashboard')
        return render(request, 'auth/login.html', {'error': 'Invalid credentials'})
    return render(request, 'auth/login.html')


def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)
    return redirect('tracker:login')


# ---------- Admin site (requires staff) ----------

def _is_admin(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(_is_admin)
def admin_site_dashboard(request: HttpRequest) -> HttpResponse:
    from django.contrib.auth.models import User
    stats = {
        'users_total': User.objects.count(),
        'managers_total': User.objects.filter(is_staff=False).count(),
        'admins_total': User.objects.filter(is_staff=True).count(),
        'inventory_items': InventoryItem.objects.count(),
        'orders_total': Order.objects.count(),
    }
    recent_orders = Order.objects.order_by('-created_at')[:8]
    return render(request, 'admin_site/dashboard.html', {'stats': stats, 'recent_orders': recent_orders})


@user_passes_test(_is_admin)
def admin_inventory(request: HttpRequest) -> HttpResponse:
    from .forms import InventoryItemForm
    if request.method == 'POST':
        form = InventoryItemForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('tracker:admin_inventory')
    else:
        form = InventoryItemForm()
    items = InventoryItem.objects.order_by('name')
    return render(request, 'admin_site/inventory.html', {'form': form, 'items': items})


@user_passes_test(_is_admin)
def admin_users(request: HttpRequest) -> HttpResponse:
    from django.contrib.auth.models import User
    users = User.objects.all().order_by('-is_staff', 'username')
    return render(request, 'admin_site/users.html', {'users': users})


# ---------- API for charts ----------

@login_required
def api_dashboard_metrics(request: HttpRequest) -> JsonResponse:
    data = {
        'total_customers': Customer.objects.count(),
        'total_orders': Order.objects.count(),
        'active_orders': Order.objects.exclude(status=Order.COMPLETED).count(),
        'completed_today': Order.objects.filter(status=Order.COMPLETED, leave_time__date=timezone.localdate()).count(),
    }
    return JsonResponse(data)


@login_required
def api_orders_series(request: HttpRequest) -> JsonResponse:
    from django.db.models.functions import TruncDate
    today = timezone.localdate()
    qs = (
        Order.objects.filter(created_at__date__gte=today - timezone.timedelta(days=13))
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(total=Count('id'))
        .order_by('day')
    )
    series = [{'x': str(row['day']), 'y': row['total']} for row in qs]
    return JsonResponse({'series': series})


@login_required
def api_status_breakdown(request: HttpRequest) -> JsonResponse:
    counts = {
        'pending': Order.objects.filter(status=Order.PENDING).count(),
        'in_progress': Order.objects.filter(status=Order.IN_PROGRESS).count(),
        'completed': Order.objects.filter(status=Order.COMPLETED).count(),
        'other': Order.objects.exclude(status__in=[Order.PENDING, Order.IN_PROGRESS, Order.COMPLETED]).count(),
    }
    return JsonResponse(counts)
