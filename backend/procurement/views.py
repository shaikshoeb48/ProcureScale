from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import viewsets
from .models import PurchaseOrder, PurchaseRequisition, RequestForQuotation
from .serializers import (
    PurchaseOrderSerializer,
    PurchaseRequisitionSerializer,
    RequestForQuotationSerializer,
)


class PurchaseRequisitionViewSet(viewsets.ModelViewSet):
    queryset = PurchaseRequisition.objects.all()          # keep: the router uses it for route names
    serializer_class = PurchaseRequisitionSerializer

    def get_queryset(self):                               # DRF calls this on every request
        qs = super().get_queryset()                       # starts from the queryset above (lazy, no SQL yet)
        params = self.request.query_params                # like route.queryParamMap in Angular

        department = params.get('department')             # None if it's not in the URL
        pr_status = params.get('status')

        if department:
            qs = qs.filter(department=department)         # exact match → can use the index
        if pr_status:
            qs = qs.filter(status=pr_status)

        return qs                                         # pagination adds LIMIT 20, and the SQL runs once


class RequestForQuotationViewSet(viewsets.ModelViewSet):
    queryset = RequestForQuotation.objects.select_related('requisition')
    serializer_class = RequestForQuotationSerializer
    @action(detail=True, methods=['post'])                 # → POST /api/rfqs/{id}/award/
    def award(self, request, pk=None):
        vendor_name = request.data.get('vendor_name')
        total_amount = request.data.get('total_amount')
        if not vendor_name or not total_amount:
            return Response({'detail': 'vendor_name and total_amount are required'},
                            status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():                         # all or nothing
            rfq = get_object_or_404(RequestForQuotation.objects.select_for_update(), pk=pk)   # (B) row lock
            if rfq.status != RequestForQuotation.Status.SENT:
                return Response({'detail': f'RFQ is {rfq.status}; only SENT RFQs can be awarded'},
                                status=status.HTTP_409_CONFLICT)
            if PurchaseOrder.objects.filter(rfq=rfq).exists():
                return Response({'detail': 'RFQ already awarded'}, status=status.HTTP_409_CONFLICT)

            po = PurchaseOrder.objects.create(
                rfq=rfq, po_number=f'PO-AW-{rfq.id}',
                vendor_name=vendor_name, total_amount=total_amount,
            )
            rfq.status = RequestForQuotation.Status.CLOSED
            rfq.save(update_fields=['status'])             # UPDATE only that column

        return Response(PurchaseOrderSerializer(po).data, status=status.HTTP_201_CREATED)


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related('rfq__requisition')
    serializer_class = PurchaseOrderSerializer
