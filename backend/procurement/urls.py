from rest_framework.routers import DefaultRouter
from .views import PurchaseRequisitionViewSet

router = DefaultRouter()
router.register('purchase-requisitions', PurchaseRequisitionViewSet)

urlpatterns = router.urls
