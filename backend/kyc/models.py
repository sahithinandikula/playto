from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .state_machine import validate_transition
from .validators import validate_document


class User(AbstractUser):
    ROLE_CHOICES = [
        ("merchant", "Merchant"),
        ("reviewer", "Reviewer"),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="merchant")


class KYCSubmission(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted"),
        ("under_review", "Under Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("more_info_requested", "More Info Requested"),
    ]

    merchant = models.ForeignKey(User, on_delete=models.CASCADE, related_name="kyc_submissions")
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="draft")
    full_name = models.CharField(max_length=255, blank=True)
    email = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    business_name = models.CharField(max_length=255, blank=True)
    business_type = models.CharField(max_length=100, blank=True)
    monthly_volume_usd = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pan_document = models.FileField(upload_to="kyc_documents/pan/", validators=[validate_document], blank=True)
    aadhaar_document = models.FileField(upload_to="kyc_documents/aadhaar/", validators=[validate_document], blank=True)
    bank_statement = models.FileField(upload_to="kyc_documents/bank/", validators=[validate_document], blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewer_note = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]

    def clean(self):
        if self.pk:
            previous = type(self).objects.get(pk=self.pk)
            if previous.status != self.status:
                validate_transition(previous.status, self.status)

        if self.status in ["submitted", "under_review", "approved", "rejected", "more_info_requested"]:
            missing = []
            for field in ["full_name", "email", "phone", "business_name", "business_type"]:
                if not getattr(self, field):
                    missing.append(field)
            for field in ["pan_document", "aadhaar_document", "bank_statement"]:
                if not getattr(self, field):
                    missing.append(field)
            if missing:
                raise ValidationError(f"Missing required fields: {', '.join(missing)}")

    def save(self, *args, **kwargs):
        previous_status = None
        if self.pk:
            previous_status = type(self).objects.only("status").get(pk=self.pk).status

        if previous_status != "submitted" and self.status == "submitted":
            self.submitted_at = timezone.now()

        self.full_clean()
        super().save(*args, **kwargs)

        if previous_status and previous_status != self.status:
            NotificationEvent.objects.create(
                merchant=self.merchant,
                event_type=f"kyc_{self.status}",
                payload={
                    "submission_id": self.id,
                    "from_status": previous_status,
                    "to_status": self.status,
                    "reviewer_note": self.reviewer_note,
                },
            )

    def __str__(self):
        return f"{self.merchant.username} - {self.status}"


class NotificationEvent(models.Model):
    merchant = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    event_type = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    payload = models.JSONField(default=dict)

    class Meta:
        ordering = ["-timestamp"]
