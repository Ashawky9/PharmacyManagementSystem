# pharmacy/permissions.py
from rest_framework import permissions

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff

class IsPharmacist(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.has_perm('pharmacy.can_sell')

class IsAccountant(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.has_perm('pharmacy.can_view_reports')