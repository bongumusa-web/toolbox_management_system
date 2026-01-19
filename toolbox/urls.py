from django.urls import path, include

urlpatterns = [
    # Frontend pages (no prefix)
    path('', include('toolbox.frontend_urls')),

    # API endpoints (prefixed with 'api/')
    path('api/', include('toolbox.api_urls')),
]
