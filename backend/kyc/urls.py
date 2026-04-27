from django.urls import path

from .views import (
    LoginView,
    MySubmissionView,
    RegisterView,
    ReviewerMetricsView,
    ReviewerQueueView,
    ReviewerSubmissionDetailView,
    ReviewerTransitionView,
    SubmitMySubmissionView,
)

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("kyc/my-submission/", MySubmissionView.as_view(), name="my-submission"),
    path("kyc/my-submission/submit/", SubmitMySubmissionView.as_view(), name="my-submission-submit"),
    path("reviewer/queue/", ReviewerQueueView.as_view(), name="reviewer-queue"),
    path("reviewer/queue/<int:pk>/", ReviewerSubmissionDetailView.as_view(), name="reviewer-detail"),
    path("reviewer/queue/<int:pk>/transition/", ReviewerTransitionView.as_view(), name="reviewer-transition"),
    path("reviewer/metrics/", ReviewerMetricsView.as_view(), name="reviewer-metrics"),
]
