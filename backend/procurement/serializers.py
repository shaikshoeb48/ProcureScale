from rest_framework import serializers
from .models import PurchaseOrder, PurchaseRequisition, RequestForQuotation


class PurchaseRequisitionSerializer(serializers.ModelSerializer):

    class Meta:
        model = PurchaseRequisition
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class RequestForQuotationSerializer(serializers.ModelSerializer):
    # Reads a field from the RELATED PR (one hop: rfq -> requisition)
    requisition_title = serializers.CharField(source='requisition.title', read_only=True)

    class Meta:
        model = RequestForQuotation
        fields = '__all__'
        read_only_fields = ['id', 'created_at']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    # Reads fields from related objects TWO hops away (po -> rfq -> requisition)
    rfq_number = serializers.CharField(source='rfq.rfq_number', read_only=True)
    department = serializers.CharField(source='rfq.requisition.department', read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = '__all__'
        read_only_fields = ['id', 'created_at']
