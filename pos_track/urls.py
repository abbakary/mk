from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('tracker.urls')),
    path('favicon.ico', RedirectView.as_view(url='/assets/images/favicon.png', permanent=True)),
]
