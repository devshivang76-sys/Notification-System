from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse


def home(request):
    return JsonResponse({
        "project": "StarClinch Notification System",
        "status": "Running",
        "backend": "Django REST Framework",
        "database": "PostgreSQL",
        "channels": [
            "Email",
            "Web Push",
            "WhatsApp"
        ],
        "triggers": [
            "Login",
            "Logout"
        ],
        "frontend": "https://notification-system-frontend-one.vercel.app",
        "admin_dashboard": "https://notification-system-frontend-one.vercel.app/admin.html"
    }, json_dumps_params={"indent": 4})


urlpatterns = [
    path('', home, name='home'),
    path('admin/', admin.site.urls),
    path('api/', include('myapp.urls')),
]