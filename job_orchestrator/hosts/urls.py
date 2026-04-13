from django.urls import path
from .views import (
    HostsListView,
    HostCommandBlockView,
    DeleteHostCommandBlock
)

urlpatterns = [
    path('', HostsListView.as_view(), name='hosts-list'),
    path('<int:host_id>/blocks', HostCommandBlockView.as_view(), name='host-blocks'),
    path('<int:host_id>/blocks/<int:command_type_id>', DeleteHostCommandBlock.as_view(), name='host-blocks-delete'),
]