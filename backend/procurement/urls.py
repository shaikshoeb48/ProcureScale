from rest_framework.routers import DefaultRouter
from .views import PurchaseOrderViewSet, PurchaseRequisitionViewSet, RequestForQuotationViewSet

router = DefaultRouter()
router.register('purchase-requisitions', PurchaseRequisitionViewSet)
router.register('rfqs', RequestForQuotationViewSet)
router.register('purchase-orders', PurchaseOrderViewSet)

urlpatterns = router.urls
