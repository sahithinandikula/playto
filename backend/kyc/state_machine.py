from django.core.exceptions import ValidationError


LEGAL_TRANSITIONS = {
    "draft": ["submitted"],
    "submitted": ["under_review"],
    "under_review": ["approved", "rejected", "more_info_requested"],
    "more_info_requested": ["submitted"],
}


def validate_transition(current_status, new_status):
    allowed = LEGAL_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise ValidationError(f"Illegal transition from {current_status} to {new_status}")
