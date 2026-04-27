from datetime import timedelta

from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import serializers
from rest_framework.authtoken.models import Token

from .models import KYCSubmission, User


class AuthResponseSerializer(serializers.Serializer):
    token = serializers.CharField()
    role = serializers.CharField()
    username = serializers.CharField()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["username", "password"]

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
            role="merchant",
        )
        Token.objects.create(user=user)
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(username=attrs["username"], password=attrs["password"])
        if not user:
            raise serializers.ValidationError("Invalid username or password.")
        attrs["user"] = user
        return attrs


class KYCSubmissionSerializer(serializers.ModelSerializer):
    pan_document_url = serializers.SerializerMethodField()
    aadhaar_document_url = serializers.SerializerMethodField()
    bank_statement_url = serializers.SerializerMethodField()
    sla_breached = serializers.SerializerMethodField()

    class Meta:
        model = KYCSubmission
        fields = [
            "id",
            "merchant",
            "status",
            "full_name",
            "email",
            "phone",
            "business_name",
            "business_type",
            "monthly_volume_usd",
            "pan_document",
            "aadhaar_document",
            "bank_statement",
            "pan_document_url",
            "aadhaar_document_url",
            "bank_statement_url",
            "submitted_at",
            "created_at",
            "updated_at",
            "reviewer_note",
            "sla_breached",
        ]
        read_only_fields = [
            "id",
            "merchant",
            "status",
            "submitted_at",
            "created_at",
            "updated_at",
            "reviewer_note",
            "sla_breached",
            "pan_document_url",
            "aadhaar_document_url",
            "bank_statement_url",
        ]

    def get_file_url(self, obj, field_name):
        file = getattr(obj, field_name)
        if not file:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(file.url) if request else file.url

    def get_pan_document_url(self, obj):
        return self.get_file_url(obj, "pan_document")

    def get_aadhaar_document_url(self, obj):
        return self.get_file_url(obj, "aadhaar_document")

    def get_bank_statement_url(self, obj):
        return self.get_file_url(obj, "bank_statement")

    def get_sla_breached(self, obj):
        if obj.status in ["approved", "rejected"] or not obj.submitted_at:
            return False
        return obj.submitted_at < timezone.now() - timedelta(hours=24)


class ReviewerQueueSerializer(KYCSubmissionSerializer):
    merchant_username = serializers.CharField(source="merchant.username", read_only=True)

    class Meta(KYCSubmissionSerializer.Meta):
        fields = KYCSubmissionSerializer.Meta.fields + ["merchant_username"]


class TransitionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[choice[0] for choice in KYCSubmission.STATUS_CHOICES])
    reviewer_note = serializers.CharField(required=False, allow_blank=True)
