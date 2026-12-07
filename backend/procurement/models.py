from django.db import models


class PurchaseRequisition(models.Model):

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    requisition_number = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    department = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['department', 'status', 'created_at'], name='pr_dept_status_created_idx'),
        ]



    def __str__(self):
        return f'{self.requisition_number} - {self.title}'



class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        ISSUED = 'ISSUED' , 'Issued'
        DELIVERED = 'DELIVERED', 'Delivered'
        CANCELLED = 'CANCELLED', 'Cancelled'

    po_number = models.CharField(max_length=20, unique=True)
    rfq = models.OneToOneField('RequestForQuotation', on_delete=models.PROTECT , related_name='purchase_order')
    vendor_name = models.CharField(max_length=200)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ISSUED,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
            ordering = ['-created_at']
    

    def __str__(self):
      return f'{self.po_number} - {self.vendor_name}'  



class RequestForQuotation(models.Model):

    class Status(models.TextChoices):
        DRAFT  = 'DRAFT', 'Draft'
        SENT = 'SENT', 'Sent'
        CLOSED = 'CLOSED', 'Closed'

    rfq_number = models.CharField(max_length=20, unique=True)
    requisition = models.ForeignKey('PurchaseRequisition', on_delete=models.PROTECT, related_name='rfqs')
    deadline = models.DateField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
            ordering = ['-created_at']
    

    def __str__(self):
     return f'{self.rfq_number} - {self.requisition.title}'        
