from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum, Count, Avg, Q
from django.db import models
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import views as auth_views, authenticate, login
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.contrib import messages
from django.http import JsonResponse
from django.views import View
import csv
import openpyxl
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font, PatternFill, Alignment
import pandas as pd
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.utils import timezone
from datetime import datetime

from .models import Department, Employee, Project
from .forms import EmployeeForm, EmployeeCreateForm, DepartmentForm, ProjectForm
from .serializers import (
    DepartmentSerializer, EmployeeSerializer, EmployeeCreateSerializer,
    ProjectSerializer, DepartmentReportSerializer, SalaryCostReportSerializer
)
from .permissions import IsAdminOrReadOnly, IsAdminOrManager, CanManageProjects, IsOwnerOrAdminOrManager


# Web Views
@login_required
def dashboard_view(request):
    """Dashboard view with statistics"""
    # Calculate total budget
    total_budget = Project.objects.aggregate(
        total=Sum('budget')
    )['total'] or 0
    
    # Get departments with employee counts and calculate progress percentages
    departments = Department.objects.annotate(
        employee_count=Count('employees', filter=Q(employees__is_active=True))
    )[:5]
    
    # Calculate max employees for progress bar scaling
    max_employees = max([dept.employee_count for dept in departments]) if departments else 1
    
    # Add progress percentage to each department
    departments_with_progress = []
    for dept in departments:
        progress_percentage = min((dept.employee_count / max_employees) * 100, 100) if max_employees > 0 else 0
        dept.progress_percentage = progress_percentage
        departments_with_progress.append(dept)
    
    context = {
        'total_employees': Employee.objects.filter(is_active=True).count(),
        'total_departments': Department.objects.count(),
        'total_projects': Project.objects.count(),
        'active_projects': Project.objects.filter(status='active').count(),
        'total_budget': total_budget,
        'recent_projects': Project.objects.select_related('manager__user').order_by('-created_at')[:5],
        'departments': departments_with_progress
    }
    return render(request, 'dashboard.html', context)


class EmployeeListView(LoginRequiredMixin, ListView):
    model = Employee
    template_name = 'employees/employee_list.html'
    context_object_name = 'employees'
    paginate_by = 15

    def get_queryset(self):
        queryset = Employee.objects.select_related('user', 'department').all()
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = Employee.search(search)
        
        # Department filter
        department = self.request.GET.get('department')
        if department:
            queryset = queryset.filter(department_id=department)
        
        # Role filter
        role = self.request.GET.get('role')
        if role:
            queryset = queryset.filter(role=role)
        
        # Status filter
        status = self.request.GET.get('status')
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)
        
        # Sorting
        sort_by = self.request.GET.get('sort', 'employee_id')
        if sort_by in ['employee_id', 'user__first_name', 'user__last_name', 'department__name', 'role', 'hire_date', 'salary']:
            queryset = queryset.order_by(sort_by)
        
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments'] = Department.objects.all()
        context['roles'] = Employee.ROLE_CHOICES
        context['search_query'] = self.request.GET.get('search', '')
        context['selected_department'] = self.request.GET.get('department', '')
        context['selected_role'] = self.request.GET.get('role', '')
        context['selected_status'] = self.request.GET.get('status', '')
        context['sort_by'] = self.request.GET.get('sort', 'employee_id')
        return context


class DepartmentListView(LoginRequiredMixin, ListView):
    model = Department
    template_name = 'departments/department_list.html'
    context_object_name = 'departments'
    paginate_by = 12


class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'
    paginate_by = 12

    def get_queryset(self):
        queryset = Project.objects.select_related('manager__user').prefetch_related('assigned_employees').all()
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = Project.search(search)
        
        # Status filter
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Manager filter
        manager = self.request.GET.get('manager')
        if manager:
            queryset = queryset.filter(manager_id=manager)
        
        # Date range filter
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        if start_date:
            queryset = queryset.filter(start_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(start_date__lte=end_date)
        
        # Sorting
        sort_by = self.request.GET.get('sort', '-created_at')
        if sort_by in ['name', 'status', 'start_date', 'budget', 'manager__user__first_name', '-created_at']:
            queryset = queryset.order_by(sort_by)
            
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = Project.STATUS_CHOICES
        context['managers'] = Employee.objects.filter(role__in=['admin', 'manager'])
        context['search_query'] = self.request.GET.get('search', '')
        context['selected_status'] = self.request.GET.get('status', '')
        context['selected_manager'] = self.request.GET.get('manager', '')
        context['start_date'] = self.request.GET.get('start_date', '')
        context['end_date'] = self.request.GET.get('end_date', '')
        context['sort_by'] = self.request.GET.get('sort', '-created_at')
        return context


# Placeholder views for CRUD operations
class EmployeeDetailView(LoginRequiredMixin, DetailView):
    model = Employee
    template_name = 'employees/employee_detail.html'


class EmployeeCreateView(LoginRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeCreateForm
    template_name = 'employees/employee_create.html'
    success_url = reverse_lazy('employee_list')

    def form_valid(self, form):
        messages.success(self.request, 'Employee created successfully!')
        return super().form_valid(form)


class EmployeeUpdateView(LoginRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/employee_form.html'
    success_url = reverse_lazy('employee_list')


class EmployeeDeleteView(LoginRequiredMixin, DeleteView):
    model = Employee
    template_name = 'employees/employee_confirm_delete.html'
    success_url = reverse_lazy('employee_list')


class DepartmentDetailView(LoginRequiredMixin, DetailView):
    model = Department
    template_name = 'departments/department_detail.html'


class DepartmentCreateView(LoginRequiredMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'departments/department_form.html'
    success_url = reverse_lazy('department_list')


class DepartmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'departments/department_form.html'
    success_url = reverse_lazy('department_list')


class DepartmentDeleteView(LoginRequiredMixin, DeleteView):
    model = Department
    template_name = 'departments/department_confirm_delete.html'
    success_url = reverse_lazy('department_list')


class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = 'projects/project_detail.html'


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'
    success_url = reverse_lazy('project_list')


class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'
    success_url = reverse_lazy('project_list')


class ProjectDeleteView(LoginRequiredMixin, DeleteView):
    model = Project
    template_name = 'projects/project_confirm_delete.html'
    success_url = reverse_lazy('project_list')


@login_required
def get_employees_by_department(request):
    """AJAX endpoint to get employees filtered by department"""
    department_id = request.GET.get('department_id')
    
    if department_id:
        employees = Employee.objects.filter(
            department_id=department_id, 
            is_active=True
        ).select_related('user', 'department')
    else:
        employees = Employee.objects.filter(is_active=True).select_related('user', 'department')
    
    employees_data = []
    for employee in employees:
        employees_data.append({
            'id': employee.id,
            'name': employee.user.get_full_name(),
            'employee_id': employee.employee_id,
            'department': employee.department.name,
            'role': employee.get_role_display(),
            'role_class': employee.role,
            'initials': f"{employee.user.first_name[:1].upper()}{employee.user.last_name[:1].upper()}"
        })
    
    return JsonResponse({'employees': employees_data})


class AdminLoginView(View):
    """Custom login view for admin users"""
    template_name = 'auth/admin_login.html'
    
    def get(self, request):
        if request.user.is_authenticated:
            return self.redirect_authenticated_user(request)
        return render(request, self.template_name)
    
    def post(self, request):
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please provide both username and password.')
            return render(request, self.template_name)
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if user has admin role
            if hasattr(user, 'employee') and user.employee.role == 'admin':
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name()}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Access denied. Admin privileges required.')
        else:
            messages.error(request, 'Invalid username or password.')
        
        return render(request, self.template_name)
    
    def redirect_authenticated_user(self, request):
        if hasattr(request.user, 'employee'):
            if request.user.employee.role == 'admin':
                return redirect('dashboard')
            else:
                messages.info(request, 'You are already logged in as a regular user.')
                return redirect('user_dashboard')
        return redirect('dashboard')


class UserLoginView(View):
    """Custom login view for regular users"""
    template_name = 'auth/user_login.html'
    
    def get(self, request):
        if request.user.is_authenticated:
            return self.redirect_authenticated_user(request)
        return render(request, self.template_name)
    
    def post(self, request):
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please provide both username and password.')
            return render(request, self.template_name)
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if user is not admin (regular user or manager)
            if hasattr(user, 'employee') and user.employee.role in ['employee', 'manager']:
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name()}!')
                return redirect('user_dashboard')
            else:
                messages.error(request, 'Please use the admin login portal.')
        else:
            messages.error(request, 'Invalid username or password.')
        
        return render(request, self.template_name)
    
    def redirect_authenticated_user(self, request):
        if hasattr(request.user, 'employee'):
            if request.user.employee.role == 'admin':
                messages.info(request, 'You are logged in as admin. Use admin portal.')
                return redirect('dashboard')
            else:
                return redirect('user_dashboard')
        return redirect('user_dashboard')


@login_required
def user_dashboard_view(request):
    """Dashboard view for regular users (employees and managers)"""
    if not hasattr(request.user, 'employee'):
        messages.error(request, 'Employee profile not found.')
        return redirect('login')
    
    employee = request.user.employee
    
    # Different context based on role
    if employee.role == 'manager':
        context = {
            'user_type': 'manager',
            'employee': employee,
            'managed_projects': Project.objects.filter(manager=employee).count(),
            'active_projects': Project.objects.filter(
                manager=employee, 
                status='active'
            ).count(),
            'assigned_projects': employee.projects.count(),
            'department_employees': Employee.objects.filter(
                department=employee.department,
                is_active=True
            ).count(),
            'recent_projects': Project.objects.filter(
                Q(manager=employee) | Q(assigned_employees=employee)
            ).distinct().order_by('-created_at')[:5]
        }
    else:
        context = {
            'user_type': 'employee',
            'employee': employee,
            'assigned_projects': employee.projects.count(),
            'active_projects': employee.projects.filter(status='active').count(),
            'completed_projects': employee.projects.filter(status='completed').count(),
            'recent_projects': employee.projects.order_by('-created_at')[:5]
        }
    
    return render(request, 'auth/user_dashboard.html', context)


def login_choice_view(request):
    """Landing page for choosing login type"""
    if request.user.is_authenticated:
        if hasattr(request.user, 'employee'):
            if request.user.employee.role == 'admin':
                return redirect('dashboard')
            else:
                return redirect('user_dashboard')
        return redirect('dashboard')
    
    return render(request, 'auth/login_choice.html')



@login_required
def export_employees(request):
    """Export employees to CSV or Excel"""
    format_type = request.GET.get('format', 'csv')
    
    # Get filtered queryset based on current filters
    queryset = Employee.objects.select_related('user', 'department').all()
    
    # Apply same filters as list view
    search = request.GET.get('search')
    if search:
        queryset = Employee.search(search)
    
    department = request.GET.get('department')
    if department:
        queryset = queryset.filter(department_id=department)
    
    role = request.GET.get('role')
    if role:
        queryset = queryset.filter(role=role)
    
    status = request.GET.get('status')
    if status == 'active':
        queryset = queryset.filter(is_active=True)
    elif status == 'inactive':
        queryset = queryset.filter(is_active=False)
    
    # Prepare data
    data = [employee.get_export_data() for employee in queryset]
    
    if format_type == 'excel':
        return _export_excel(data, 'employees_export.xlsx', 'Employees')
    else:
        return _export_csv(data, 'employees_export.csv')


@login_required
def export_projects(request):
    """Export projects to CSV or Excel"""
    format_type = request.GET.get('format', 'csv')
    
    # Get filtered queryset based on current filters
    queryset = Project.objects.select_related('manager__user').prefetch_related('assigned_employees').all()
    
    # Apply same filters as list view
    search = request.GET.get('search')
    if search:
        queryset = Project.search(search)
    
    status_filter = request.GET.get('status')
    if status_filter:
        queryset = queryset.filter(status=status_filter)
    
    manager = request.GET.get('manager')
    if manager:
        queryset = queryset.filter(manager_id=manager)
    
    # Prepare data
    data = [project.get_export_data() for project in queryset]
    
    if format_type == 'excel':
        return _export_excel(data, 'projects_export.xlsx', 'Projects')
    else:
        return _export_csv(data, 'projects_export.csv')


@login_required
def export_departments(request):
    """Export departments with employee statistics"""
    format_type = request.GET.get('format', 'csv')
    
    departments = Department.objects.annotate(
        total_employees=Count('employees', filter=Q(employees__is_active=True)),
        total_salary_cost=Sum('employees__salary', filter=Q(employees__is_active=True)),
        avg_salary=Avg('employees__salary', filter=Q(employees__is_active=True))
    )
    
    data = []
    for dept in departments:
        data.append({
            'Department Name': dept.name,
            'Description': dept.description,
            'Total Employees': dept.total_employees or 0,
            'Total Salary Cost': float(dept.total_salary_cost or 0),
            'Average Salary': float(dept.avg_salary or 0),
            'Created Date': dept.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    if format_type == 'excel':
        return _export_excel(data, 'departments_export.xlsx', 'Departments')
    else:
        return _export_csv(data, 'departments_export.csv')


def _export_csv(data, filename):
    """Export data to CSV format"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    if data:
        writer = csv.DictWriter(response, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    
    return response


def _export_excel(data, filename, sheet_name):
    """Export data to Excel format with styling"""
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Create workbook and worksheet
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_name
    
    if data:
        # Add headers with styling
        headers = list(data[0].keys())
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")
        
        # Add data
        for row, item in enumerate(data, 2):
            for col, value in enumerate(item.values(), 1):
                cell = ws.cell(row=row, column=col, value=value)
                if row % 2 == 0:
                    cell.fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
    
    wb.save(response)
    return response


@login_required
def advanced_search_api(request):
    """Advanced search API for AJAX requests"""
    query = request.GET.get('q', '')
    search_type = request.GET.get('type', 'all')
    
    results = {
        'employees': [],
        'projects': [],
        'departments': []
    }
    
    if query and len(query) >= 2:
        if search_type in ['all', 'employees']:
            employees = Employee.search(query)[:5]
            results['employees'] = [
                {
                    'id': emp.id,
                    'name': emp.user.get_full_name(),
                    'employee_id': emp.employee_id,
                    'department': emp.department.name,
                    'role': emp.get_role_display()
                }
                for emp in employees
            ]
        
        if search_type in ['all', 'projects']:
            projects = Project.search(query)[:5]
            results['projects'] = [
                {
                    'id': proj.id,
                    'name': proj.name,
                    'status': proj.get_status_display(),
                    'manager': proj.manager.user.get_full_name()
                }
                for proj in projects
            ]
        
        if search_type in ['all', 'departments']:
            departments = Department.objects.filter(
                Q(name__icontains=query) | Q(description__icontains=query)
            )[:5]
            results['departments'] = [
                {
                    'id': dept.id,
                    'name': dept.name,
                    'description': dept.description
                }
                for dept in departments
            ]
    
    return JsonResponse(results)


@login_required
def api_docs_view(request):
    """API Documentation view"""
    return render(request, 'api_docs.html')


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']

    @action(detail=False, methods=['get'])
    def salary_costs(self, request):
        """Get salary costs per department"""
        departments = Department.objects.annotate(
            total_salary_cost=Sum('employees__salary'),
            employee_count=Count('employees', filter=Q(employees__is_active=True)),
            average_salary=Avg('employees__salary')
        ).filter(employee_count__gt=0)
        
        data = []
        for dept in departments:
            data.append({
                'department_name': dept.name,
                'total_salary_cost': dept.total_salary_cost or 0,
                'employee_count': dept.employee_count,
                'average_salary': dept.average_salary or 0
            })
        
        serializer = SalaryCostReportSerializer(data, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def employees(self, request, pk=None):
        """Get all employees in a department"""
        department = self.get_object()
        employees = department.employees.filter(is_active=True)
        serializer = EmployeeSerializer(employees, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def export_salary_report(self, request):
        """Export salary cost report as CSV or Excel"""
        format_type = request.query_params.get('format', 'csv')
        
        departments = Department.objects.annotate(
            total_salary_cost=Sum('employees__salary'),
            employee_count=Count('employees', filter=Q(employees__is_active=True)),
            average_salary=Avg('employees__salary')
        ).filter(employee_count__gt=0)
        
        data = []
        for dept in departments:
            data.append({
                'Department': dept.name,
                'Total Salary Cost': float(dept.total_salary_cost or 0),
                'Employee Count': dept.employee_count,
                'Average Salary': float(dept.average_salary or 0)
            })
        
        if format_type == 'excel':
            return self._export_excel(data, 'salary_report.xlsx')
        else:
            return self._export_csv(data, 'salary_report.csv')

    def _export_csv(self, data, filename):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        if data:
            writer = csv.DictWriter(response, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        
        return response

    def _export_excel(self, data, filename):
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        df = pd.DataFrame(data)
        wb = openpyxl.Workbook()
        ws = wb.active
        
        for r in dataframe_to_rows(df, index=False, header=True):
            ws.append(r)
        
        wb.save(response)
        return response


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related('user', 'department').all()
    permission_classes = [IsAuthenticated, IsOwnerOrAdminOrManager]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'role', 'is_active']
    search_fields = ['user__first_name', 'user__last_name', 'employee_id', 'user__email']
    ordering_fields = ['employee_id', 'hire_date', 'salary']
    ordering = ['employee_id']

    def get_serializer_class(self):
        if self.action == 'create':
            return EmployeeCreateSerializer
        return EmployeeSerializer

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'employee'):
            if user.employee.role == 'admin':
                return Employee.objects.select_related('user', 'department').all()
            elif user.employee.role == 'manager':
                # Managers can see employees in their department
                return Employee.objects.select_related('user', 'department').filter(
                    department=user.employee.department
                )
        
        # Regular employees can only see their own record
        return Employee.objects.filter(user=user)

    @action(detail=False, methods=['get'])
    def by_department(self, request):
        """Get employees grouped by department"""
        departments = Department.objects.prefetch_related('employees__user').all()
        serializer = DepartmentReportSerializer(departments, many=True)
        return Response(serializer.data)


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.select_related('manager__user').prefetch_related('assigned_employees__user').all()
    serializer_class = ProjectSerializer
    permission_classes = [CanManageProjects]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'manager']
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'start_date', 'created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'employee'):
            if user.employee.role == 'admin':
                return Project.objects.select_related('manager__user').prefetch_related('assigned_employees__user').all()
            elif user.employee.role == 'manager':
                # Managers can see projects they manage or are assigned to
                return Project.objects.select_related('manager__user').prefetch_related('assigned_employees__user').filter(
                    Q(manager=user.employee) | Q(assigned_employees=user.employee)
                ).distinct()
        
        # Regular employees can see projects they're assigned to
        return Project.objects.filter(assigned_employees__user=user).distinct()

    @action(detail=False, methods=['get'])
    def active_projects(self, request):
        """Get list of active projects"""
        active_projects = self.get_queryset().filter(status='active')
        serializer = self.get_serializer(active_projects, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def assign_employee(self, request, pk=None):
        """Assign an employee to a project"""
        project = self.get_object()
        employee_id = request.data.get('employee_id')
        
        try:
            employee = Employee.objects.get(id=employee_id)
            project.assigned_employees.add(employee)
            return Response({'message': 'Employee assigned successfully'})
        except Employee.DoesNotExist:
            return Response({'error': 'Employee not found'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'])
    def remove_employee(self, request, pk=None):
        """Remove an employee from a project"""
        project = self.get_object()
        employee_id = request.data.get('employee_id')
        
        try:
            employee = Employee.objects.get(id=employee_id)
            project.assigned_employees.remove(employee)
            return Response({'message': 'Employee removed successfully'})
        except Employee.DoesNotExist:
            return Response({'error': 'Employee not found'}, status=status.HTTP_404_NOT_FOUND)