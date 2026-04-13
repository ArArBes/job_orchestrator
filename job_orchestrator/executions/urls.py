from django.urls import path
from .views import ExecutionLogsView

urlpatterns = [
    path('<int:execution_id>/logs', ExecutionLogsView.as_view(), name='execution-logs'),
]