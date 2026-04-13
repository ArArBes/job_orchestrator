from django.contrib import admin
from django.urls import path, include

v1 = [
    path('webhook/', include('jobs.urls.webhook')),
    path('jobs/', include('jobs.urls.jobs')),
    path('hosts/', include('hosts.urls')),
    path('executions/', include('executions.urls')),
]

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include(v1))
]
