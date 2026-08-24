from django.urls import path

from . import views

app_name = "tracker"
urlpatterns = [
    path("organizations/", views.OrganizationListView.as_view(), name="organization-list"),
    path("organizations/<int:organization_pk>/members/", views.OrganizationMemberListView.as_view(), name="member-list"),
    path("organizations/<int:organization_pk>/projects/", views.ProjectListCreateView.as_view(), name="project-list"),
    path("organizations/<int:organization_pk>/projects/<int:project_pk>/tasks/", views.TaskListCreateView.as_view(), name="task-list"),
    path("organizations/<int:organization_pk>/projects/<int:project_pk>/tasks/<int:task_pk>/", views.TaskDetailView.as_view(), name="task-detail"),
    path("organizations/<int:organization_pk>/projects/<int:project_pk>/tasks/<int:task_pk>/done/", views.TaskDoneView.as_view(), name="task-done"),
]
