from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView
from .views import (
    # API ViewSets
    DepartmentViewSet, EmployeeViewSet, ProjectViewSet,
    # Web Views
    dashboard_view, get_employees_by_department, AdminLoginView, UserLoginView, user_dashboard_view, login_choice_view,
    api_docs_view, export_employees, export_projects, export_departments, advanced_search_api,
    EmployeeListView, EmployeeDetailView, EmployeeCreateView, EmployeeUpdateView, EmployeeDeleteView,
    DepartmentListView, DepartmentDetailView, DepartmentCreateView, DepartmentUpdateView, DepartmentDeleteView,
    ProjectListView, ProjectDetailView, ProjectCreateView, ProjectUpdateView, ProjectDeleteView,
)

# API Router
router = DefaultRouter()
router.register(r'departments', DepartmentViewSet)
router.register(r'employees', EmployeeViewSet)
router.register(r'projects', ProjectViewSet)

urlpatterns = [
    # Web Interface URLs
    path('', dashboard_view, name='dashboard'),
    
    # Authentication
    path('login/', login_choice_view, name='login'),
    path('admin-login/', AdminLoginView.as_view(), name='admin_login'),
    path('user-login/', UserLoginView.as_view(), name='user_login'),
    path('user-dashboard/', user_dashboard_view, name='user_dashboard'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    
    # Employee URLs
    path('employees/', EmployeeListView.as_view(), name='employee_list'),
    path('employees/<int:pk>/', EmployeeDetailView.as_view(), name='employee_detail'),
    path('employees/create/', EmployeeCreateView.as_view(), name='employee_create'),
    path('employees/<int:pk>/edit/', EmployeeUpdateView.as_view(), name='employee_update'),
    path('employees/<int:pk>/delete/', EmployeeDeleteView.as_view(), name='employee_delete'),
    
    # Department URLs
    path('departments/', DepartmentListView.as_view(), name='department_list'),
    path('departments/<int:pk>/', DepartmentDetailView.as_view(), name='department_detail'),
    path('departments/create/', DepartmentCreateView.as_view(), name='department_create'),
    path('departments/<int:pk>/edit/', DepartmentUpdateView.as_view(), name='department_update'),
    path('departments/<int:pk>/delete/', DepartmentDeleteView.as_view(), name='department_delete'),
    
    # Project URLs
    path('projects/', ProjectListView.as_view(), name='project_list'),
    path('projects/<int:pk>/', ProjectDetailView.as_view(), name='project_detail'),
    path('projects/create/', ProjectCreateView.as_view(), name='project_create'),
    path('projects/<int:pk>/edit/', ProjectUpdateView.as_view(), name='project_update'),
    path('projects/<int:pk>/delete/', ProjectDeleteView.as_view(), name='project_delete'),
    

    
    # API Documentation
    path('api-docs/', api_docs_view, name='api_docs'),
    
    # Export URLs
    path('export/employees/', export_employees, name='export_employees'),
    path('export/projects/', export_projects, name='export_projects'),
    path('export/departments/', export_departments, name='export_departments'),
    
    # AJAX URLs
    path('ajax/employees-by-department/', get_employees_by_department, name='employees_by_department'),
    path('ajax/search/', advanced_search_api, name='advanced_search_api'),
    
    # API URLs
    path('api/', include(router.urls)),
    path('api/auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/verify/', TokenVerifyView.as_view(), name='token_verify'),
]