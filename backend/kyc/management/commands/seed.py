from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.core.files.storage import default_storage
from django.utils import timezone
from rest_framework.authtoken.models import Token

from kyc.models import KYCSubmission, User


PDF_BYTES = b"%PDF-1.4\n% Playto Pay seed document\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


class Command(BaseCommand):
    help = "Seed Playto Pay KYC demo users and submissions."

    def handle(self, *args, **options):
        merchant1, _ = User.objects.update_or_create(
            username="merchant1",
            defaults={"role": "merchant", "email": "merchant1@example.com"},
        )
        merchant1.set_password("password123")
        merchant1.save()

        merchant2, _ = User.objects.update_or_create(
            username="merchant2",
            defaults={"role": "merchant", "email": "merchant2@example.com"},
        )
        merchant2.set_password("password123")
        merchant2.save()

        reviewer1, _ = User.objects.update_or_create(
            username="reviewer1",
            defaults={"role": "reviewer", "email": "reviewer1@example.com"},
        )
        reviewer1.set_password("password123")
        reviewer1.save()

        for user in [merchant1, merchant2, reviewer1]:
            Token.objects.get_or_create(user=user)

        KYCSubmission.objects.filter(merchant__in=[merchant1, merchant2]).delete()
        KYCSubmission.objects.create(merchant=merchant1, status="draft")

        pan_path = default_storage.save("kyc_documents/pan/seed_pan.pdf", ContentFile(PDF_BYTES))
        aadhaar_path = default_storage.save("kyc_documents/aadhaar/seed_aadhaar.pdf", ContentFile(PDF_BYTES))
        bank_path = default_storage.save("kyc_documents/bank/seed_bank.pdf", ContentFile(PDF_BYTES))

        submission = KYCSubmission.objects.create(merchant=merchant2, status="draft")
        KYCSubmission.objects.filter(pk=submission.pk).update(
            status="under_review",
            full_name="Merchant Two",
            email="merchant2@example.com",
            phone="+15550000002",
            business_name="Merchant Two LLC",
            business_type="Gaming",
            monthly_volume_usd="25000.00",
            submitted_at=timezone.now() - timedelta(hours=30),
            reviewer_note="",
            pan_document=pan_path,
            aadhaar_document=aadhaar_path,
            bank_statement=bank_path,
        )

        self.stdout.write(self.style.SUCCESS("Seed data created."))
