from urllib.parse import urlparse

from django.core.exceptions import ValidationError


def validate_github_url(value):
    if not value:
        return value

    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {
        "github.com",
        "www.github.com",
    }:
        raise ValidationError("Введите корректную ссылку на GitHub.")
    return value
