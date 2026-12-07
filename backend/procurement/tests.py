from django.core.management import call_command
from django.test import TestCase

from procurement.models import PurchaseRequisition


class SeedProcurementCommandTests(TestCase):
    def test_seed_procurement_command_creates_sample_requisitions(self):
        call_command('seed_procurement', count=3)

        self.assertEqual(PurchaseRequisition.objects.count(), 3)
        self.assertTrue(PurchaseRequisition.objects.filter(requisition_number__startswith='PR-').exists())
