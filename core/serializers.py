from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Department, Employee, Project


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()
    total_salary_cost = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ['id', 'name', 'description', 'employee_count', 'total_salary_cost', 'created_at', 'updated_at']

    def get_employee_count(self, obj):
        return obj.employees.filter(is_active=True).count()

    def get_total_salary_cost(self, obj):
        return sum(emp.salary for emp in obj.employees.filter(is_active=True))


class EmployeeSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)

    class Meta:
        model = Employee
        fields = [
            'id', 'user', 'employee_id', 'department', 'department_name', 
            'role', 'salary', 'hire_date', 'phone', 'address', 'is_active',
            'full_name', 'created_at', 'updated_at'
        ]


class EmployeeCreateSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Employee
        fields = [
            'employee_id', 'department', 'role', 'salary', 'hire_date', 
            'phone', 'address', 'username', 'email', 'first_name', 'last_name', 'password'
        ]

    def create(self, validated_data):
        user_data = {
            'username': validated_data.pop('username'),
            'email': validated_data.pop('email'),
            'first_name': validated_data.pop('first_name'),
            'last_name': validated_data.pop('last_name'),
            'password': validated_data.pop('password'),
        }
        
        user = User.objects.create_user(**user_data)
        employee = Employee.objects.create(user=user, **validated_data)
        return employee


class ProjectSerializer(serializers.ModelSerializer):
    manager_name = serializers.CharField(source='manager.user.get_full_name', read_only=True)
    assigned_employees_count = serializers.SerializerMethodField()
    assigned_employees_details = EmployeeSerializer(source='assigned_employees', many=True, read_only=True)

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'status', 'start_date', 'end_date',
            'budget', 'manager', 'manager_name', 'assigned_employees',
            'assigned_employees_count', 'assigned_employees_details',
            'is_active', 'created_at', 'updated_at'
        ]

    def get_assigned_employees_count(self, obj):
        return obj.assigned_employees.count()


# Report Serializers
class DepartmentReportSerializer(serializers.ModelSerializer):
    employees = EmployeeSerializer(many=True, read_only=True)
    total_employees = serializers.SerializerMethodField()
    total_salary_cost = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ['id', 'name', 'description', 'employees', 'total_employees', 'total_salary_cost']

    def get_total_employees(self, obj):
        return obj.employees.filter(is_active=True).count()

    def get_total_salary_cost(self, obj):
        return sum(emp.salary for emp in obj.employees.filter(is_active=True))


class SalaryCostReportSerializer(serializers.Serializer):
    department_name = serializers.CharField()
    total_salary_cost = serializers.DecimalField(max_digits=12, decimal_places=2)
    employee_count = serializers.IntegerField()
    average_salary = serializers.DecimalField(max_digits=10, decimal_places=2)