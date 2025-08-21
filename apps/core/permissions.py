from rest_framework import permissions
from apps.accounts.models import User


class IsSuperAdmin(permissions.BasePermission):
    """
    Custom permission to only allow SuperAdmins to access.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == User.SUPER_ADMIN
        )


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission to allow Admins full access, others read-only.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
            
        if request.user.role in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
            return True
            
        return request.method in permissions.SAFE_METHODS


class IsTeacherOfGroup(permissions.BasePermission):
    """
    Custom permission for teachers to access only their groups.
    """
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
            
        if request.user.role in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
            return True
            
        if request.user.role == User.TEACHER:
            # Check if teacher is assigned to this group
            if hasattr(obj, 'teacher'):
                return obj.teacher == request.user
            elif hasattr(obj, 'group'):
                return obj.group.teacher == request.user
                
        return False


class IsAccountant(permissions.BasePermission):
    """
    Custom permission for accountants.
    """
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role in [User.SUPER_ADMIN, User.ADMINISTRATOR, User.ACCOUNTANT]
        )


class IsSelfOrAdmin(permissions.BasePermission):
    """
    Custom permission to allow users to edit their own profile or admins to edit any.
    """
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
            
        if request.user.role in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
            return True
            
        # Check if user is accessing their own profile
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'id'):
            return obj.id == request.user.id
            
        return False


class IsGroupMember(permissions.BasePermission):
    """
    Custom permission for group members (students).
    """
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
            
        if request.user.role in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
            return True
            
        if request.user.role == User.STUDENT:
            # Check if student is member of the group
            if hasattr(obj, 'group'):
                return obj.group.students.filter(id=request.user.id).exists()
                
        return False
