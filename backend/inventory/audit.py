from contextvars import ContextVar

from .models import AuditLog

# STEP 21: True while the Security Center self-check sends its test requests.
# Those log rows are marked "[self-check]" and do not ring the bell, so nobody is blamed by mistake.
SELF_CHECK = ContextVar("self_check", default=False)


def get_client_ip(request):
    """The IP address of the computer that sent the request.

    We use REMOTE_ADDR only. It comes from the network connection itself, so the
    browser cannot fake it. (The old version also read the X-Forwarded-For header,
    but any attacker can type that header and write a fake IP into our logs.)
    """
    return request.META.get("REMOTE_ADDR")


def log_action(request, action, details="", user=None, username=None, branch=None):
    """Write one row to the audit log: date/time, user, branch, action, details, IP.

    branch: the branch the action is about. If not given, we use the user's own branch.
    (Super Admin has no branch, so for their actions we pass the branch they changed.)
    """
    user = user or (request.user if request.user.is_authenticated else None)
    if branch is None and user is not None and hasattr(user, "profile"):
        branch = user.profile.branch
    if SELF_CHECK.get():
        details = "[self-check test] " + details
    row = AuditLog.objects.create(
        user=user,
        username=username or (user.username if user else "anonymous"),
        branch=branch,
        action=action,
        details=details,
        ip_address=get_client_ip(request),
    )
    if SELF_CHECK.get():
        return
    from .notify import on_audit  # STEP 21: some actions also ring the bell
    on_audit(action, details, row.username, row.ip_address, actor=user)
