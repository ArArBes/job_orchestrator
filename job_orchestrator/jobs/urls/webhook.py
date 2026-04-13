from django.urls import path

from ..views import Webhook


urlpatterns = [
    path('jobs', Webhook.as_view(), name='webhook'),
]
