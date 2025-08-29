from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow admins to edit objects.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        
        return (request.user.is_authenticated and 
                hasattr(request.user, 'employee') and 
                request.user.employee.role == 'admin')


class IsAdminOrManager(permissions.BasePermission):
    """
    Custom permission to only allow admins and managers to access.
    """
    def has_permission(self, request, view):
        return (request.user.is_authenticated and 
                hasattr(request.user, 'employee') and 
                request.user.employee.role in ['admin', 'manager'])


class IsOwnerOrAdminOrManager(permissions.BasePermission):
    """
    Custom permission to allow users to view/edit their own data,
    or admins/managers to view/edit any data.
    """
    def has_object_permission(self, request, view, obj):
        # Admin and managers can access everything
        if (hasattr(request.user, 'employee') and 
            request.user.employee.role in ['admin', 'manager']):
            return True
        
        # Users can only access their own employee record
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False


class CanManageProjects(permissions.BasePermission):
    """
    Custom permission for project management.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        
        return (request.user.is_authenticated and 
                hasattr(request.user, 'employee') and 
                request.user.employee.role in ['admin', 'manager'])

    def has_object_permission(self, request, view, obj):
        # Admin can do anything
        if (hasattr(request.user, 'employee') and 
            request.user.employee.role == 'admin'):
            return True
        
        # Manager can manage their own projects
        if (hasattr(request.user, 'employee') and 
            request.user.employee.role == 'manager'):
            return obj.manager == request.user.employee
        
        # Regular employees can only view
        return request.method in permissions.SAFE_METHODS