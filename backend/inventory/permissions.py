from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission
from .models import Profile


def get_profile(user):
    """Return the user's profile, or block the request if they have none."""
    try:
        return user.profile
    except Profile.DoesNotExist:
        raise PermissionDenied("Your account has no role or branch yet.")


def is_super_admin(user):
    return get_profile(user).role == Profile.SUPER_ADMIN


def is_customer(user):
    """STEP 19: online shop customers have the role "customer" and no branch."""
    profile = getattr(user, "profile", None)
    return profile is not None and profile.role == Profile.CUSTOMER


class StaffOnly(BasePermission):
    """STEP 19: used for EVERY API by default (settings.py). A customer account can't open
    staff pages like products, users or backups, even by typing the address by hand."""
    message = "This page is for staff only."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and not is_customer(request.user))


class CustomerOnly(BasePermission):
    """STEP 19: shop pages (profile, addresses, cart, orders) for customers."""
    message = "This page is for customers only."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_customer(request.user))
