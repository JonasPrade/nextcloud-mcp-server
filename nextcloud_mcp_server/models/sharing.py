"""Pydantic models for Nextcloud sharing responses."""

from enum import IntEnum
from typing import Any

from pydantic import BaseModel, Field

from .base import BaseResponse


class ShareType(IntEnum):
    """OCS ``shareType`` values.

    An ``IntEnum`` so it stays interchangeable with the bare ints the OCS API
    and our tool signatures use.

    Every type addresses a named recipient except :attr:`PUBLIC_LINK`, which
    addresses nobody — see ``validate_share_with`` in the sharing client for
    why that distinction has to be enforced before the request is sent.
    """

    USER = 0
    GROUP = 1
    PUBLIC_LINK = 3
    EMAIL = 4
    FEDERATED = 6
    CIRCLE = 7
    TALK_CONVERSATION = 10
    DECK_CARD = 12


class PublicDownloadLinkResponse(BaseResponse):
    """Response for a short-lived public download link (OCS ``shareType=3``).

    Lets MCP clients fetch the original binary file out-of-band (via
    ``download_url``) instead of receiving a base64 payload inline, which can
    exceed the client response budget and get truncated.
    """

    path: str = Field(description="Path of the shared file/folder")
    share_id: int = Field(description="OCS share ID (use to delete the link early)")
    url: str = Field(description="Public share page URL (e.g. https://host/s/<token>)")
    download_url: str = Field(
        description="Direct download URL for the original file (url + '/download')"
    )
    token: str | None = Field(
        None, description="Public share token embedded in the URL"
    )
    permissions: int = Field(
        description="Granted permissions (1 = read-only for a download link)"
    )
    expires_at: str | None = Field(
        None,
        description=(
            "Advisory RFC3339 instant the link was requested to expire. NOTE: "
            "Nextcloud enforces public-link expiry at date granularity — a link "
            "expires at 00:00:00 on expireDate in the owner's timezone (the end "
            "of the day before expireDate) — so the link may remain valid until "
            "the end of that day server-side."
        ),
    )


class PublicLink(BaseModel):
    """One public link (OCS ``shareType=3``) as listed to the caller.

    The password itself is never returned: Nextcloud only stores a hash, so
    ``has_password`` says whether a visitor has to enter one.
    """

    share_id: int = Field(description="OCS share ID (use nc_share_delete to revoke)")
    path: str = Field(description="Path of the shared file/folder")
    item_type: str | None = Field(None, description="'file' or 'folder'")
    url: str | None = Field(None, description="Public share page URL")
    token: str | None = Field(None, description="Public share token")
    permissions: int = Field(description="Granted permissions (1 = read-only)")
    expiration: str | None = Field(
        None,
        description="Expiry as reported by Nextcloud, None if the link never expires",
    )
    has_password: bool = Field(description="True if the link is password-protected")

    @classmethod
    def from_api(cls, share: dict[str, Any]) -> "PublicLink":
        """Build from a raw OCS share payload."""
        return cls(
            share_id=int(share["id"]),
            path=share.get("path") or "",
            item_type=share.get("item_type"),
            url=share.get("url") or None,
            token=share.get("token"),
            permissions=int(share.get("permissions", 1)),
            expiration=share.get("expiration") or None,
            has_password=bool(share.get("password") or share.get("share_with")),
        )


class ListPublicLinksResponse(BaseResponse):
    """Response for listing the user's public links."""

    results: list[PublicLink] = Field(description="Public links, newest first")
    total_count: int = Field(description="Number of links returned")
