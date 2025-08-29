import unittest
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from datetime import date
from core.models import Department, Employee, Project


class ModelTestCase(TestCase):
    """Test cases for ERP models"""
    
    def setUp(self):
        self.department = Department.objects.create(
            name="Engineering",
            description="Software development team"
        )
        
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            first_name="Test",
            last_name="User"
        )
        
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id="EMP001",
            department=self.department,
            role="employee",
            salary=Decimal("50000.00"),
            hire_date=date.today()
        )

    def test_department_creation(self):
        """Test department model creation"""
        self.assertEqual(self.department.name, "Engineering")
        self.assertEqual(str(self.department), "Engineering")

    def test_employee_creation(self):
        """Test employee model creation"""
        self.assertEqual(self.employee.employee_id, "EMP001")
        self.assertEqual(self.employee.department, self.department)
        self.assertEqual(self.employee.role, "employee")
        self.assertTrue(self.employee.is_active)

    def test_project_creation(self):
        """Test project model creation"""
        project = Project.objects.create(
            name="Test Project",
            description="A test project",
            status="planning",
            start_date=date.today(),
            budget=Decimal("100000.00"),
            manager=self.employee
        )
        self.assertEqual(project.name, "Test Project")
        self.assertEqual(project.manager, self.employee)
        self.assertFalse(project.is_active)  # planning status is not active


class APITestCase(APITestCase):
    """Test cases for ERP API endpoints"""
    
    def setUp(self):
        self.department = Department.objects.create(
            name="Engineering",
            description="Software development team"
        )
        
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="testpass123"
        )
        
        self.admin_employee = Employee.objects.create(
            user=self.admin_user,
            employee_id="EMP001",
            department=self.department,
            role="admin",
            salary=Decimal("80000.00"),
            hire_date=date.today()
        )

    def test_department_list_api(self):
        """Test department list API endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('department-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_employee_create_api(self):
        """Test employee creation via API"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-list')
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'testpass123',
            'employee_id': 'EMP002',
            'department': self.department.id,
            'role': 'employee',
            'salary': '55000.00',
            'hire_date': date.today().isoformat()
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Employee.objects.count(), 2)

    def test_project_list_api(self):
        """Test project list API endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('project-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_salary_costs_report(self):
        """Test salary costs report API"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('department-salary-costs')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('department_name', response.data[0])
        self.assertIn('total_salary_cost', response.data[0])

    def test_active_projects_report(self):
        """Test active projects report API"""
        # Create an active project
        project = Project.objects.create(
            name="Active Project",
            description="An active project",
            status="active",
            start_date=date.today(),
            budget=Decimal("50000.00"),
            manager=self.admin_employee
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('project-active-projects')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)


class PermissionTestCase(APITestCase):
    """Test cases for role-based permissions"""
    
    def setUp(self):
        self.department = Department.objects.create(
            name="Engineering",
            description="Software development team"
        )
        
        # Create admin user
        self.admin_user = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="testpass123"
        )
        self.admin_employee = Employee.objects.create(
            user=self.admin_user,
            employee_id="EMP001",
            department=self.department,
            role="admin",
            salary=Decimal("80000.00"),
            hire_date=date.today()
        )
        
        # Create regular employee user
        self.employee_user = User.objects.create_user(
            username="employee",
            email="employee@example.com",
            password="testpass123"
        )
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id="EMP002",
            department=self.department,
            role="employee",
            salary=Decimal("50000.00"),
            hire_date=date.today()
        )

    def test_admin_can_create_department(self):
        """Test admin can create departments"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('department-list')
        data = {
            'name': 'Marketing',
            'description': 'Marketing department'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_employee_cannot_create_department(self):
        """Test regular employee cannot create departments"""
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('department-list')
        data = {
            'name': 'Marketing',
            'description': 'Marketing department'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_can_view_departments(self):
        """Test regular employee can view departments"""
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('department-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ReportTestCase(TestCase):
    """Test cases for reporting functionality"""
    
    def setUp(self):
        self.client = Client()
        
        # Create test data
        self.dept1 = Department.objects.create(name="Engineering", description="Dev team")
        self.dept2 = Department.objects.create(name="Marketing", description="Marketing team")
        
        self.user1 = User.objects.create_user(username="user1", password="test123")
        self.user2 = User.objects.create_user(username="user2", password="test123")
        self.user3 = User.objects.create_user(username="user3", password="test123")
        
        self.emp1 = Employee.objects.create(
            user=self.user1, employee_id="EMP001", department=self.dept1,
            role="admin", salary=Decimal("70000"), hire_date=date.today()
        )
        self.emp2 = Employee.objects.create(
            user=self.user2, employee_id="EMP002", department=self.dept1,
            role="employee", salary=Decimal("50000"), hire_date=date.today()
        )
        self.emp3 = Employee.objects.create(
            user=self.user3, employee_id="EMP003", department=self.dept2,
            role="employee", salary=Decimal("45000"), hire_date=date.today()
        )

    def test_employees_by_department_report(self):
        """Test employees by department functionality"""
        # Engineering department should have 2 employees
        eng_employees = self.dept1.employees.filter(is_active=True)
        self.assertEqual(eng_employees.count(), 2)
        
        # Marketing department should have 1 employee
        marketing_employees = self.dept2.employees.filter(is_active=True)
        self.assertEqual(marketing_employees.count(), 1)

    def test_salary_cost_calculation(self):
        """Test salary cost calculations"""
        from django.db.models import Sum
        
        # Engineering department total salary
        eng_total = self.dept1.employees.filter(is_active=True).aggregate(
            total=Sum('salary')
        )['total']
        self.assertEqual(eng_total, Decimal("120000"))  # 70000 + 50000
        
        # Marketing department total salary
        marketing_total = self.dept2.employees.filter(is_active=True).aggregate(
            total=Sum('salary')
        )['total']
        self.assertEqual(marketing_total, Decimal("45000"))
