# ERP System Backend

A comprehensive Django-based Enterprise Resource Planning (ERP) system backend that manages Employees, Departments, and Projects with role-based access and comprehensive reporting capabilities.

## 🛠 Installation & Setup

### Prerequisites

- Python 3.8+
- pip package manager

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Database Setup

```bash
python manage.py migrate

python manage.py create_sample_data
```

### 3. Create Superuser

```bash
python manage.py createsuperuser
```

### 4. Start Development Server

```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## User Roles & Permissions

### Admin

- Full access to all resources
- Can create, read, update, delete all entities
- Access to all reports and exports

### Manager

- Can manage projects they are assigned to
- Can view all departments and employees
- Can create and manage projects
- Limited employee management

### Employee

- Can view departments and colleagues
- Can view projects they are assigned to
- Read-only access to most resources
- Can update own profile information

## Sample Data

Create sample data for testing:

```bash
python manage.py create_sample_data
```

## Testing

Run the comprehensive test suite:

```bash
python manage.py test
python manage.py test core.tests.ModelTestCase

coverage run --source='.' manage.py test
coverage report
```

## Postman Collection

Import the provided Postman collection (`ERP_API_Collection.postman_collection.json`) to test all API endpoints:

1. Import the collection into Postman
2. Set the `base_url` variable to `http://127.0.0.1:8000`
3. Obtain JWT token using the "Get JWT Token" request
4. Use the token for authenticated requests
