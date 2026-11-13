from django.contrib import admin
from .models import PurchaseRequisition


@admin.register(PurchaseRequisition)
class PurchaseRequisitionAdmin(admin.ModelAdmin):
    list_display = ['requisition_number', 'title', 'department', 'amount', 'status', 'created_at']
    list_filter = ['status', 'department']
    search_fields = ['requisition_number', 'title']
