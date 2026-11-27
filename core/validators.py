"""Shared server-side validation for uploads and phone numbers."""

import re

from django.core.exceptions import ValidationError

PHONE_REGEX = re.compile(r"^\+?\d{10,13}$")

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG"}


def validate_phone_number(value):
    """Accept 10-13 digits with an optional leading + (team addition to SRS)."""
    if not value:
        return  # blank fields are handled by blank=True
    if not PHONE_REGEX.fullmatch(str(value)):
        raise ValidationError(
            "Enter a valid phone number: 10-13 digits with an optional leading +."
        )


def validate_report_image(image):
    """Accept only JPG/PNG images up to 5 MB; reject everything else."""
    if image.content_type not in ALLOWED_CONTENT_TYPES:
        raise ValidationError("Only JPG and PNG images are allowed.")

    if image.size > MAX_IMAGE_SIZE:
        raise ValidationError("Image file too large (maximum 5 MB).")

    try:
        from PIL import Image

        image.seek(0)
        with Image.open(image) as uploaded:
            if (uploaded.format or "").upper() not in ALLOWED_PIL_FORMATS:
                raise ValidationError("Only JPG and PNG images are allowed.")
            uploaded.verify()
    except ValidationError:
        raise
    except Exception as exc:  # corrupt or not really an image
        raise ValidationError("Uploaded file is not a valid image.") from exc
    finally:
        image.seek(0)
