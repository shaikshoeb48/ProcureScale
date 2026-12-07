from datetime import timedelta
from decimal import Decimal
import random

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from procurement.models import PurchaseOrder, PurchaseRequisition, RequestForQuotation


class Command(BaseCommand):
    help = "Seed the database with realistic purchase requisitions, RFQs, and purchase orders."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=1000,
            help="Number of purchase requisitions to create.",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing procurement data before seeding.",
        )

    def handle(self, *args, **options):
        count = options["count"]
        if count < 1:
            raise CommandError("--count must be at least 1.")
        departments = ["Engineering", "Operations", "Finance", "HR",
                       "Marketing", "Procurement", "IT", "Supply Chain"]
        titles = ["Laptop for developer team", "Office furniture refresh",
                  "Server maintenance contract", "Travel and accommodation booking",
                  "ERP software renewal", "Printer and accessories",
                  "Warehouse shelving units", "Safety equipment for site",
                  "Cloud hosting upgrade", "Marketing campaign materials"]
        vendors = ["Northwind Supply Co.", "BluePeak Procurement", "Prime Logistics Ltd.",
                   "Apex Solutions", "Zenith Distribution", "HarborTech Vendors"]
        requisition_statuses = [s for s, _ in PurchaseRequisition.Status.choices]
        rfq_statuses = [s for s, _ in RequestForQuotation.Status.choices]
        po_statuses = [s for s, _ in PurchaseOrder.Status.choices]


        with transaction.atomic():          # all-ors-nothing
            if options["clear"]:
                PurchaseOrder.objects.all().delete()
                RequestForQuotation.objects.all().delete()
                PurchaseRequisition.objects.all().delete()

            # ── Phase 1: PRs ──────────────────────────────
            requisitions = []
            for index in range(1, count + 1):
                department = departments[(index - 1) % len(departments)]
                requisitions.append(PurchaseRequisition(
                    requisition_number=f"PR-{index:05d}",
                    title=f"{titles[(index - 1) % len(titles)]} {index}",
                    description=f"Sample request for the {department} team.",
                    department=department,
                    amount=Decimal(str(500 + index * 137.25)),
                    status=requisition_statuses[(index - 1) % len(requisition_statuses)],
                ))
            PurchaseRequisition.objects.bulk_create(requisitions, batch_size=1000)
            # ↑ 10 INSERTs of 1000 rows. Postgres sends back the ids,
            #   so every object in `requisitions` now has .id

            # ── Phase 2: an RFQ for every 2nd PR ──────────────
            rfqs = []
            for index, requisition in enumerate(requisitions, start=1):
                if index % 2 == 0:
                    rfqs.append(RequestForQuotation(
                        rfq_number=f"RFQ-{index:05d}",
                        requisition=requisition,
                        deadline=timezone.now().date() + timedelta(days=7 + index % 10),
                        status=random.choice(rfq_statuses),
                    ))
            RequestForQuotation.objects.bulk_create(rfqs, batch_size=1000)

            # ── Phase 3: a PO for every 2nd RFQ ───────────────
            pos = []
            for i, rfq in enumerate(rfqs, start=1):
                if i % 2 == 0:
                    pos.append(PurchaseOrder(
                        po_number=rfq.rfq_number.replace("RFQ", "PO"),
                        rfq=rfq,
                        vendor_name=random.choice(vendors),
                        total_amount=rfq.requisition.amount * Decimal("0.92"),
                        status=random.choice(po_statuses),
                    ))
            PurchaseOrder.objects.bulk_create(pos, batch_size=1000)

            # ── Phase 4: spread created_at over the last year ──
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE procurement_purchaserequisition "
                    "SET created_at = now() - (random() * interval '365 days')"
                )

        self.stdout.write(self.style.SUCCESS(
            f"Created {len(requisitions)} PRs, {len(rfqs)} RFQs, {len(pos)} POs."
        ))
