from rest_framework import viewsets, status
from rest_framework.response import Response
from django.db import transaction


class AuditableViewSetMixin:
    """
    Mixin to automatically set created_by and updated_by fields
    """
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


class BulkCreateMixin:
    """
    Mixin to support bulk creation of objects
    """
    def create_bulk(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            self.perform_bulk_create(serializer)
            
        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data, 
            status=status.HTTP_201_CREATED, 
            headers=headers
        )
    
    def perform_bulk_create(self, serializer):
        serializer.save()
