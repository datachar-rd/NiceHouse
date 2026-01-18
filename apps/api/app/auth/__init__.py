"""Authentication package using NextAuth JWT."""

from .dependencies import (
    extract_user_info,
    get_admin_user,
    get_agent_user,
    get_current_active_user,
    get_current_user,
    get_current_user_optional,
    get_dev_user_or_authenticated,
    get_property_manager_user,
    get_token_payload,
    get_user_from_token,
    optional_auth,
    require_permissions,
    require_roles,
    verify_nextauth_token,
)
from .utils import create_access_token, decode_token

__all__ = [
    "get_current_user",
    "get_current_user_optional",
    "get_current_active_user",
    "get_admin_user",
    "get_agent_user",
    "get_property_manager_user",
    "get_token_payload",
    "get_user_from_token",
    "get_dev_user_or_authenticated",
    "require_roles",
    "require_permissions",
    "optional_auth",
    "extract_user_info",
    "verify_nextauth_token",
    "create_access_token",
    "decode_token",
]
