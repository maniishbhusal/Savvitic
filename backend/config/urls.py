from django.contrib import admin
from django.urls import path, include

from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from authentication.views import CustomTokenRefreshView

urlpatterns = [
    # Admin URL
    path("admin/", admin.site.urls),

    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'),
         name='swagger-ui'),

    # Authentication
    path('api/auth/', include('authentication.urls')),

    # JWT Token Refresh (custom view that includes expiration time)
    path('api/token/refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
]
