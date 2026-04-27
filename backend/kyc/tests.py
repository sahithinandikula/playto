from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import KYCSubmission, User


PDF_BYTES = b"%PDF-1.4\n% test document\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


@override_settings(MEDIA_ROOT="/tmp/playtopay-test-media")
class KYCApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.merchant1 = User.objects.create_user(
            username="merchant1",
            password="password123",
            role="merchant",
        )
        self.merchant2 = User.objects.create_user(
            username="merchant2",
            password="password123",
            role="merchant",
        )
        self.reviewer = User.objects.create_user(
            username="reviewer1",
            password="password123",
            role="reviewer",
        )
        self.merchant1_token = Token.objects.create(user=self.merchant1)
        self.reviewer_token = Token.objects.create(user=self.reviewer)

    def auth_as(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def pdf_file(self, name):
        return SimpleUploadedFile(name, PDF_BYTES, content_type="application/pdf")

    def complete_submission(self, merchant, status="under_review"):
        submission = KYCSubmission.objects.create(merchant=merchant, status="draft")
        KYCSubmission.objects.filter(pk=submission.pk).update(
            status=status,
            full_name="Test Merchant",
            email="test@example.com",
            phone="+15550000000",
            business_name="Test Business",
            business_type="Gaming",
            monthly_volume_usd="10000.00",
        )
        submission.refresh_from_db()
        return submission

    def test_illegal_transition(self):
        submission = self.complete_submission(self.merchant2, status="approved")
        self.auth_as(self.reviewer_token)

        response = self.client.post(
            reverse("reviewer-transition", args=[submission.id]),
            {"status": "draft", "reviewer_note": "Trying to rewind."},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Illegal transition from approved to draft")

    def test_merchant_cannot_see_other_submission(self):
        submission = self.complete_submission(self.merchant2, status="under_review")
        self.auth_as(self.merchant1_token)

        response = self.client.get(reverse("reviewer-detail", args=[submission.id]))

        self.assertEqual(response.status_code, 403)

    def test_file_too_large(self):
        self.auth_as(self.merchant1_token)
        KYCSubmission.objects.create(merchant=self.merchant1, status="draft")
        large_file = SimpleUploadedFile(
            "large.pdf",
            b"x" * (6 * 1024 * 1024),
            content_type="application/pdf",
        )

        response = self.client.put(
            reverse("my-submission"),
            {
                "full_name": "Large File Merchant",
                "email": "large@example.com",
                "phone": "+15550000001",
                "business_name": "Large File LLC",
                "business_type": "Gaming",
                "monthly_volume_usd": "5000.00",
                "pan_document": large_file,
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "File exceeds 5MB limit.")
