from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Gestión del espectro radioeléctrico"
admin.site.site_title = "Gestión del espectro"
admin.site.index_title = "Gestión de la base de datos"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("django.contrib.auth.urls")),
    path("", include("gestion.urls")),
]
