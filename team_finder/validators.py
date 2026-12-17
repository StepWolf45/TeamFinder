from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


def validate_github_url(value):
    if not value:
        return value
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {
        "github.com",
        "www.github.com",
    }:
        raise ValidationError("Ссылка должна вести на GitHub.")
    return value
