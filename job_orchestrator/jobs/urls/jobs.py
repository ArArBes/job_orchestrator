from django.urls import path

from approvals.views import ApproveJobAPIView, RejectJobAPIView
from executions.views import JobExecutionsListView

from ..views import JobAggregateStatusView, CancelJobAPIView

urlpatterns = [
    path('<uuid:job_id>', JobAggregateStatusView.as_view(), name='job-status'),
    path('<uuid:job_id>/executions', JobExecutionsListView.as_view(), name='job-executions'),
    path('<uuid:job_id>/cancel', CancelJobAPIView.as_view(), name='cancel-job'),
    path('<uuid:job_id>/approve', ApproveJobAPIView.as_view(), name='approve-job'),
    path('<uuid:job_id>/reject', RejectJobAPIView.as_view(), name='reject-job'),
]
