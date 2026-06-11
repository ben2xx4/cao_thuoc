from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

from .utils import normalize_text


_CANONICAL_LICENSE_URLS = {
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC-BY": "https://creativecommons.org/licenses/by/4.0/",
    "CC-BY-SA": "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC-BY-NC": "https://creativecommons.org/licenses/by-nc/4.0/",
    "CC-BY-NC-SA": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
    "CC-BY-ND": "https://creativecommons.org/licenses/by-nd/4.0/",
    "CC-BY-NC-ND": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
}


@dataclass(slots=True)
class LicenseDecision:
    license_name: str
    license_url: str
    attribution_required: bool | None
    commercial_allowed: bool | None
    reuse_status: str

    def to_metadata_fields(self) -> dict[str, str]:
        return {
            "license": self.license_name,
            "license_url": self.license_url,
            "attribution_required": _bool_to_str(self.attribution_required),
            "commercial_allowed": _bool_to_str(self.commercial_allowed),
            "reuse_status": self.reuse_status,
        }


def _bool_to_str(value: bool | None) -> str:
    if value is None:
        return ""
    return "true" if value else "false"


def normalize_license_name(raw_license: str | None) -> str:
    text = normalize_text(raw_license)
    if not text:
        return ""

    upper = text.upper().replace("_", "-")
    if "CREATIVECOMMONS.ORG" in upper:
        if "/ZERO/" in upper or "PUBLICDOMAIN/ZERO" in upper:
            return "CC0"
        if "/BY-NC-ND/" in upper:
            return "CC-BY-NC-ND"
        if "/BY-NC-SA/" in upper:
            return "CC-BY-NC-SA"
        if "/BY-NC/" in upper:
            return "CC-BY-NC"
        if "/BY-ND/" in upper:
            return "CC-BY-ND"
        if "/BY-SA/" in upper:
            return "CC-BY-SA"
        if "/BY/" in upper:
            return "CC-BY"
    if "CC0" in upper or "PUBLIC DOMAIN" in upper:
        return "CC0"
    if "BY-NC-ND" in upper:
        return "CC-BY-NC-ND"
    if "BY-NC-SA" in upper:
        return "CC-BY-NC-SA"
    if "BY-NC" in upper:
        return "CC-BY-NC"
    if "BY-ND" in upper:
        return "CC-BY-ND"
    if "BY-SA" in upper:
        return "CC-BY-SA"
    if "CC BY" in upper or "CC-BY" in upper or upper == "BY":
        return "CC-BY"
    if "ACADEMIC" in upper:
        return "ACADEMIC-ONLY"
    return text


def normalize_allowed_licenses(values: list[str] | tuple[str, ...] | set[str]) -> set[str]:
    return {normalize_license_name(value) for value in values if normalize_license_name(value)}


def classify_license(
    raw_license: str | None,
    *,
    allowed_licenses: set[str],
    source_type: str,
    image_url: str = "",
    metadata_only: bool = False,
    force_noncommercial: bool = False,
) -> LicenseDecision:
    normalized = normalize_license_name(raw_license)
    license_url = infer_license_url(raw_license, normalized)

    if metadata_only:
        return LicenseDecision(
            license_name=normalized or normalize_text(raw_license),
            license_url=license_url,
            attribution_required=None,
            commercial_allowed=False,
            reuse_status="metadata_only",
        )

    if source_type == "inaturalist" and image_url:
        host = urlparse(image_url).netloc.lower()
        if "static.inaturalist.org" in host:
            return LicenseDecision(
                license_name=normalized or normalize_text(raw_license),
                license_url=license_url,
                attribution_required=True if normalized else None,
                commercial_allowed=False,
                reuse_status="restricted",
            )

    if force_noncommercial or normalized == "ACADEMIC-ONLY":
        return LicenseDecision(
            license_name=normalized or normalize_text(raw_license),
            license_url=license_url,
            attribution_required=True if normalized else None,
            commercial_allowed=False,
            reuse_status="academic_only" if normalized == "ACADEMIC-ONLY" else "noncommercial",
        )

    if normalized in allowed_licenses:
        return LicenseDecision(
            license_name=normalized,
            license_url=license_url or _CANONICAL_LICENSE_URLS.get(normalized, ""),
            attribution_required=False if normalized == "CC0" else True,
            commercial_allowed=True,
            reuse_status="allowed",
        )

    if normalized in {"CC-BY-NC", "CC-BY-NC-SA", "CC-BY-NC-ND"}:
        return LicenseDecision(
            license_name=normalized,
            license_url=license_url or _CANONICAL_LICENSE_URLS.get(normalized, ""),
            attribution_required=True,
            commercial_allowed=False,
            reuse_status="noncommercial",
        )

    if not normalized:
        return LicenseDecision(
            license_name="",
            license_url="",
            attribution_required=None,
            commercial_allowed=None,
            reuse_status="unknown",
        )

    return LicenseDecision(
        license_name=normalized,
        license_url=license_url or _CANONICAL_LICENSE_URLS.get(normalized, ""),
        attribution_required=True,
        commercial_allowed=False,
        reuse_status="restricted",
    )


def infer_license_url(raw_license: str | None, normalized_license: str | None = None) -> str:
    raw = normalize_text(raw_license)
    if raw.startswith("http://") or raw.startswith("https://"):
        return raw
    normalized = normalized_license or normalize_license_name(raw_license)
    return _CANONICAL_LICENSE_URLS.get(normalized, "")
