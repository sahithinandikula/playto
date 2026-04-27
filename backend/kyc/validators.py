from django.core.exceptions import ValidationError


def _detect_mime_with_signature(header):
    if header.startswith(b"%PDF"):
        return "application/pdf"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return "application/octet-stream"


def validate_document(file):
    ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"]
    MAX_SIZE = 5 * 1024 * 1024

    if file.size > MAX_SIZE:
        raise ValidationError("File exceeds 5MB limit.")

    header = file.read(2048)
    file.seek(0)
    try:
        import magic

        mime = magic.from_buffer(header, mime=True)
    except ImportError:
        mime = _detect_mime_with_signature(header)

    if mime not in ALLOWED_TYPES:
        raise ValidationError(f"Invalid file type: {mime}. Only PDF, JPG, PNG allowed.")
