from rest_framework import viewsets
from .models import PurchaseRequisition
from .serializers import PurchaseRequisitionSerializer


class PurchaseRequisitionViewSet(viewsets.ModelViewSet):
    queryset = PurchaseRequisition.objects.all()
    serializer_class = PurchaseRequisitionSerializer
