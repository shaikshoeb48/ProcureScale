from rest_framework import serializers
from .models import PurchaseRequisition


class PurchaseRequisitionSerializer(serializers.ModelSerializer):

    class Meta:
        model = PurchaseRequisition
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
2