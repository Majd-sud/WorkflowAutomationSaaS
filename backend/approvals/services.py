from django.utils import timezone
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from .models import Approval
from requests_app.services import (
    log_audit_event,
    advance_workflow,
    get_user_role_in_org,
    create_notification,
)
from requests_app.models import Request


@transaction.atomic
def process_approval_decision(
    request_id: int, user, decision: str, comment: str = ""
) -> Approval:
    try:
        request_obj = Request.objects.get(id=request_id)
    except Request.DoesNotExist:
        raise ValidationError("Request does not exist.")

    if (
        request_obj.status != Request.Status.PENDING_APPROVAL
        or not request_obj.current_step
    ):
        raise ValidationError("This request is not currently pending approval.")

    current_step = request_obj.current_step
    approval_obj = Approval.objects.filter(
        request=request_obj,
        workflow_step=current_step,
        status=Approval.Status.PENDING,
    ).first()

    if not approval_obj:
        approval_obj = Approval.objects.create(
            request=request_obj,
            workflow_step=current_step,
            status=Approval.Status.PENDING,
        )

    user_role = get_user_role_in_org(user, request_obj.organization)

    role_hierarchy = {
        "employee": 1,
        "agent": 2,
        "manager": 3,
        "admin": 4,
        "owner": 5,
    }

    required_role_level = role_hierarchy.get(current_step.required_role, 1)
    user_role_level = role_hierarchy.get(user_role, 0)

    if user_role_level < required_role_level:
        raise PermissionDenied(
            f"You do not have the required role ({current_step.required_role}) to approve/reject this step."
        )

    approval_obj.approver = user
    approval_obj.decided_at = timezone.now()
    approval_obj.comment = comment

    if decision == "approve":
        approval_obj.status = Approval.Status.APPROVED
        approval_obj.save()

        log_audit_event(
            request=request_obj,
            actor=user,
            action="approved",
            metadata={"step": current_step.name, "comment": comment},
        )

        create_notification(
            user=request_obj.requester,
            org=request_obj.organization,
            type_name="approval_accepted",
            title="Approval Step Accepted",
            message=f"Step '{current_step.name}' on request REQ-{request_obj.id} was approved by {user.email}.",
            related_request=request_obj,
        )

        advance_workflow(request_obj)

    elif decision == "reject":
        approval_obj.status = Approval.Status.REJECTED
        approval_obj.save()

        request_obj.status = Request.Status.REJECTED
        request_obj.save()

        log_audit_event(
            request=request_obj,
            actor=user,
            action="rejected",
            metadata={"step": current_step.name, "comment": comment},
        )

        create_notification(
            user=request_obj.requester,
            org=request_obj.organization,
            type_name="approval_rejected",
            title="Approval Step Rejected",
            message=f"Step '{current_step.name}' on request REQ-{request_obj.id} was rejected by {user.email}.",
            related_request=request_obj,
        )
    else:
        raise ValidationError("Invalid decision.")

    return approval_obj
