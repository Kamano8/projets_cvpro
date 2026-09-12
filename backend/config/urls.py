"""
Configuration des URLs du projet CVPro.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView


# ===== URLs API v1 =====
api_v1_urlpatterns = [
    path('auth/', include('comptes.api_urls')),
    path('cvs/', include('cv.api_urls')),
    path('formations/', include('certificats.api_urls')),
    path('templates/', include('templates_cv.api_urls')),

    # Documentation Swagger / ReDoc
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

urlpatterns = [
    path('admin/', admin.site.urls),

    # === API REST ===
    path('api/v1/', include(api_v1_urlpatterns)),

    # === Frontend Web (conservé intact) ===
    path('', include('cv.urls')),
    path('comptes/', include('comptes.urls')),
    path('templates/', include('templates_cv.urls')),
    path('export/', include('export_pdf.urls')),
    path('certificats/', include('certificats.urls')),
]

# Servir les fichiers médias et statiques en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
