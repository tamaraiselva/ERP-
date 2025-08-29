from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import Department, Employee, Project
from datetime import date, timedelta
from decimal import Decimal


class Command(BaseCommand):
    help = 'Create sample data for ERP system'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')

        # Create departments
        departments_data = [
            {'name': 'Human Resources', 'description': 'Manages employee relations and policies'},
            {'name': 'Engineering', 'description': 'Software development and technical operations'},
            {'name': 'Marketing', 'description': 'Brand promotion and customer acquisition'},
            {'name': 'Finance', 'description': 'Financial planning and accounting'},
            {'name': 'Sales', 'description': 'Customer relations and revenue generation'},
        ]

        departments = {}
        for dept_data in departments_data:
            dept, created = Department.objects.get_or_create(
                name=dept_data['name'],
                defaults={'description': dept_data['description']}
            )
            departments[dept.name] = dept
            if created:
                self.stdout.write(f'Created department: {dept.name}')

        # Create users and employees
        employees_data = [
            # Admin
            {
                'username': 'admin', 'email': 'admin@company.com', 'first_name': 'Admin', 'last_name': 'User',
                'employee_id': 'EMP001', 'department': 'Human Resources', 'role': 'admin',
                'salary': Decimal('80000'), 'phone': '+1234567890'
            },
            # Managers
            {
                'username': 'john_manager', 'email': 'john@company.com', 'first_name': 'John', 'last_name': 'Smith',
                'employee_id': 'EMP002', 'department': 'Engineering', 'role': 'manager',
                'salary': Decimal('75000'), 'phone': '+1234567891'
            },
            {
                'username': 'sarah_manager', 'email': 'sarah@company.com', 'first_name': 'Sarah', 'last_name': 'Johnson',
                'employee_id': 'EMP003', 'department': 'Marketing', 'role': 'manager',
                'salary': Decimal('70000'), 'phone': '+1234567892'
            },
            # Regular employees
            {
                'username': 'alice_dev', 'email': 'alice@company.com', 'first_name': 'Alice', 'last_name': 'Brown',
                'employee_id': 'EMP004', 'department': 'Engineering', 'role': 'employee',
                'salary': Decimal('65000'), 'phone': '+1234567893'
            },
            {
                'username': 'bob_dev', 'email': 'bob@company.com', 'first_name': 'Bob', 'last_name': 'Wilson',
                'employee_id': 'EMP005', 'department': 'Engineering', 'role': 'employee',
                'salary': Decimal('62000'), 'phone': '+1234567894'
            },
            {
                'username': 'carol_marketing', 'email': 'carol@company.com', 'first_name': 'Carol', 'last_name': 'Davis',
                'employee_id': 'EMP006', 'department': 'Marketing', 'role': 'employee',
                'salary': Decimal('55000'), 'phone': '+1234567895'
            },
            {
                'username': 'david_finance', 'email': 'david@company.com', 'first_name': 'David', 'last_name': 'Miller',
                'employee_id': 'EMP007', 'department': 'Finance', 'role': 'employee',
                'salary': Decimal('58000'), 'phone': '+1234567896'
            },
            {
                'username': 'eve_sales', 'email': 'eve@company.com', 'first_name': 'Eve', 'last_name': 'Garcia',
                'employee_id': 'EMP008', 'department': 'Sales', 'role': 'employee',
                'salary': Decimal('52000'), 'phone': '+1234567897'
            },
        ]

        employees = {}
        for emp_data in employees_data:
            user, user_created = User.objects.get_or_create(
                username=emp_data['username'],
                defaults={
                    'email': emp_data['email'],
                    'first_name': emp_data['first_name'],
                    'last_name': emp_data['last_name'],
                }
            )
            if user_created:
                user.set_password('password123')  # Default password
                user.save()

            employee, emp_created = Employee.objects.get_or_create(
                employee_id=emp_data['employee_id'],
                defaults={
                    'user': user,
                    'department': departments[emp_data['department']],
                    'role': emp_data['role'],
                    'salary': emp_data['salary'],
                    'hire_date': date.today() - timedelta(days=365),
                    'phone': emp_data['phone'],
                }
            )
            employees[emp_data['employee_id']] = employee
            if emp_created:
                self.stdout.write(f'Created employee: {employee.user.get_full_name()} ({employee.employee_id})')

        # Create projects
        projects_data = [
            {
                'name': 'ERP System Development',
                'description': 'Development of comprehensive ERP system for internal use',
                'status': 'active',
                'budget': Decimal('150000'),
                'manager': 'EMP002',  # John Smith
                'assigned_employees': ['EMP004', 'EMP005']  # Alice, Bob
            },
            {
                'name': 'Marketing Campaign Q1',
                'description': 'Digital marketing campaign for Q1 product launch',
                'status': 'active',
                'budget': Decimal('75000'),
                'manager': 'EMP003',  # Sarah Johnson
                'assigned_employees': ['EMP006']  # Carol
            },
            {
                'name': 'Financial System Upgrade',
                'description': 'Upgrade existing financial management system',
                'status': 'planning',
                'budget': Decimal('100000'),
                'manager': 'EMP002',  # John Smith
                'assigned_employees': ['EMP007']  # David
            },
            {
                'name': 'Sales Process Optimization',
                'description': 'Optimize sales processes and CRM integration',
                'status': 'completed',
                'budget': Decimal('50000'),
                'manager': 'EMP003',  # Sarah Johnson
                'assigned_employees': ['EMP008']  # Eve
            },
        ]

        for proj_data in projects_data:
            project, created = Project.objects.get_or_create(
                name=proj_data['name'],
                defaults={
                    'description': proj_data['description'],
                    'status': proj_data['status'],
                    'start_date': date.today() - timedelta(days=30),
                    'end_date': date.today() + timedelta(days=90) if proj_data['status'] != 'completed' else date.today() - timedelta(days=5),
                    'budget': proj_data['budget'],
                    'manager': employees[proj_data['manager']],
                }
            )
            
            if created:
                # Assign employees to project
                for emp_id in proj_data['assigned_employees']:
                    project.assigned_employees.add(employees[emp_id])
                
                self.stdout.write(f'Created project: {project.name}')

        self.stdout.write(self.style.SUCCESS('Sample data created successfully!'))
        self.stdout.write('Default password for all users: password123')