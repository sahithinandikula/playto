from datetime import timedelta

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import KYCSubmission
from .permissions import IsMerchant, IsReviewer
from .serializers import (
    AuthResponseSerializer,
    KYCSubmissionSerializer,
    LoginSerializer,
    RegisterSerializer,
    ReviewerQueueSerializer,
    TransitionSerializer,
)


def error_response(message, code="VALIDATION_ERROR", status_code=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message, "code": code}, status=status_code)


def token_payload(user):
    token, _ = Token.objects.get_or_create(user=user)
    return AuthResponseSerializer({"token": token.key, "role": user.role, "username": user.username}).data


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(token_payload(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(token_payload(serializer.validated_data["user"]))


class MySubmissionView(APIView):
    permission_classes = [IsMerchant]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return KYCSubmission.objects.filter(merchant=self.request.user)

    def get_object(self):
        submission, _ = self.get_queryset().get_or_create(merchant=self.request.user)
        return submission

    def get(self, request):
        serializer = KYCSubmissionSerializer(self.get_object(), context={"request": request})
        return Response(serializer.data)

    def put(self, request):
        submission = self.get_object()
        if submission.status not in ["draft", "more_info_requested"]:
            return error_response("Only draft or more-info submissions can be edited.", "SUBMISSION_LOCKED")

        serializer = KYCSubmissionSerializer(
            submission,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except DjangoValidationError as exc:
            message = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            return error_response(message)
        return Response(serializer.data)


class SubmitMySubmissionView(APIView):
    permission_classes = [IsMerchant]

    def post(self, request):
        submission = KYCSubmission.objects.filter(merchant=request.user).first()
        if not submission:
            return error_response("No KYC submission found.", "NOT_FOUND", status.HTTP_404_NOT_FOUND)

        try:
            submission.status = "submitted"
            submission.save()
        except DjangoValidationError as exc:
            message = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            return error_response(message)

        serializer = KYCSubmissionSerializer(submission, context={"request": request})
        return Response(serializer.data)


class ReviewerQueueView(generics.ListAPIView):
    permission_classes = [IsReviewer]
    serializer_class = ReviewerQueueSerializer

    def get_queryset(self):
        return KYCSubmission.objects.exclude(status="draft").select_related("merchant").order_by("submitted_at", "created_at")


class ReviewerSubmissionDetailView(generics.RetrieveAPIView):
    permission_classes = [IsReviewer]
    serializer_class = ReviewerQueueSerializer
    queryset = KYCSubmission.objects.exclude(status="draft").select_related("merchant")


class ReviewerTransitionView(APIView):
    permission_classes = [IsReviewer]

    def post(self, request, pk):
        submission = KYCSubmission.objects.exclude(status="draft").filter(pk=pk).first()
        if not submission:
            return error_response("Submission not found.", "NOT_FOUND", status.HTTP_404_NOT_FOUND)

        serializer = TransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        submission.status = serializer.validated_data["status"]
        submission.reviewer_note = serializer.validated_data.get("reviewer_note", "")

        try:
            submission.save()
        except DjangoValidationError as exc:
            message = exc.messages[0] if hasattr(exc, "messages") else str(exc)
            return error_response(message)

        return Response(ReviewerQueueSerializer(submission, context={"request": request}).data)


class ReviewerMetricsView(APIView):
    permission_classes = [IsReviewer]

    def get(self, request):
        active = KYCSubmission.objects.exclude(status__in=["draft", "approved", "rejected"])
        submitted_active = active.filter(submitted_at__isnull=False)
        now = timezone.now()

        total_hours = 0
        count = 0
        for submission in submitted_active:
            total_hours += (now - submission.submitted_at).total_seconds() / 3600
            count += 1

        seven_days_ago = now - timedelta(days=7)
        final_7d = KYCSubmission.objects.filter(
            status__in=["approved", "rejected"],
            updated_at__gte=seven_days_ago,
        )
        final_count = final_7d.count()
        approved_count = final_7d.filter(status="approved").count()
        approval_rate = (approved_count / final_count * 100) if final_count else 0

        return Response(
            {
                "in_queue": active.count(),
                "avg_time_in_queue_hours": round(total_hours / count, 2) if count else 0,
                "approval_rate_7d": round(approval_rate, 2),
            }
        )
