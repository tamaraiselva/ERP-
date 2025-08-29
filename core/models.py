from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from decimal import Decimal
from django.db.models import Q


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Employee(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('manager', 'Manager'),
        ('employee', 'Employee'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    employee_id = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='employees')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='employee')
    salary = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    hire_date = models.DateField()
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.employee_id})"

    class Meta:
        ordering = ['employee_id']

    @classmethod
    def search(cls, query):
        """Search employees by name, employee_id, email, or department"""
        if not query:
            return cls.objects.all()
        
        return cls.objects.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(employee_id__icontains=query) |
            Q(user__email__icontains=query) |
            Q(department__name__icontains=query) |
            Q(phone__icontains=query)
        ).distinct()

    def get_export_data(self):
        """Get employee data for export"""
        return {
            'Employee ID': self.employee_id,
            'First Name': self.user.first_name,
            'Last Name': self.user.last_name,
            'Email': self.user.email,
            'Department': self.department.name,
            'Role': self.get_role_display(),
            'Salary': float(self.salary),
            'Hire Date': self.hire_date.strftime('%Y-%m-%d'),
            'Phone': self.phone,
            'Status': 'Active' if self.is_active else 'Inactive',
            'Created': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Project(models.Model):
    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('active', 'Active'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    name = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    assigned_employees = models.ManyToManyField(Employee, related_name='projects', blank=True)
    manager = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='managed_projects')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-created_at']

    @property
    def is_active(self):
        return self.status == 'active'

    @classmethod
    def search(cls, query):
        """Search projects by name, description, or manager"""
        if not query:
            return cls.objects.all()
        
        return cls.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(manager__user__first_name__icontains=query) |
            Q(manager__user__last_name__icontains=query) |
            Q(status__icontains=query)
        ).distinct()

    def get_export_data(self):
        """Get project data for export"""
        return {
            'Project Name': self.name,
            'Description': self.description,
            'Status': self.get_status_display(),
            'Manager': self.manager.user.get_full_name(),
            'Start Date': self.start_date.strftime('%Y-%m-%d'),
            'End Date': self.end_date.strftime('%Y-%m-%d') if self.end_date else '',
            'Budget': float(self.budget),
            'Team Size': self.assigned_employees.count(),
            'Created': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


