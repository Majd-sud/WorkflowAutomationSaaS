from django.utils import timezone
from django.db import transaction
from django.core.exceptions import PermissionDenied, ValidationError
from approvals.models import Approval
from audit.models import AuditEvent
from notifications.models import Notification
from workflows.models import WorkflowStep
from .models import Request
from organizations.models import OrganizationMembership


def get_user_role_in_org(user, org):
    membership = OrganizationMembership.objects.filter(
        organization=org, user=user
    ).first()
    return membership.role if membership else None


def log_audit_event(request, actor, action, metadata=None):
    AuditEvent.objects.create(
        organization=request.organization,
        actor=actor,
        request=request,
        action=action,
        metadata=metadata or {},
    )


def create_notification(
    user, org, type_name, title, message, related_request=None
):
    Notification.objects.create(
        user=user,
        organization=org,
        type=type_name,
        title=title,
        message=message,
        related_request=related_request,
    )


def notify_organization_role(
    org, role, type_name, title, message, related_request=None
):
    memberships = OrganizationMembership.objects.filter(
        organization=org, role=role
    )
    for m in memberships:
        create_notification(
            m.user, org, type_name, title, message, related_request
        )


@transaction.atomic
def submit_request(request_obj: Request, user) -> Request:
    if request_obj.requester != user:
        role = get_user_role_in_org(user, request_obj.organization)
        if role not in [
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
        ]:
            raise PermissionDenied("You can only submit your own requests.")

    if request_obj.status != Request.Status.DRAFT:
        raise ValidationError("Only draft requests can be submitted.")

    request_obj.submitted_at = timezone.now()

    if request_obj.workflow:
        first_step = (
            request_obj.workflow.steps.all().order_by("order").first()
        )
        if first_step:
            request_obj.current_step = first_step
            if first_step.step_type == WorkflowStep.StepType.APPROVAL:
                request_obj.status = Request.Status.PENDING_APPROVAL
                Approval.objects.create(
                    request=request_obj,
                    workflow_step=first_step,
                    status=Approval.Status.PENDING,
                )
                log_audit_event(
                    request=request_obj,
                    actor=user,
                    action="submitted",
                    metadata={
                        "workflow": request_obj.workflow.name,
                        "initial_step": first_step.name,
                    },
                )
                notify_organization_role(
                    org=request_obj.organization,
                    role=first_step.required_role,
                    type_name="approval_required",
                    title="Approval Required",
                    message=f"Request REQ-{request_obj.id} requires your approval.",
                    related_request=request_obj,
                )
            else:
                request_obj.status = Request.Status.SUBMITTED
                log_audit_event(
                    request=request_obj,
                    actor=user,
                    action="submitted",
                    metadata={
                        "workflow": request_obj.workflow.name,
                        "initial_step": first_step.name,
                    },
                )
        else:
            request_obj.status = Request.Status.SUBMITTED
            log_audit_event(request_obj, user, "submitted")
    else:
        request_obj.status = Request.Status.SUBMITTED
        log_audit_event(request_obj, user, "submitted")

    request_obj.save()
    return request_obj


@transaction.atomic
def assign_request(request_obj: Request, assignee_user, actor_user) -> Request:
    actor_role = get_user_role_in_org(actor_user, request_obj.organization)
    if not actor_role or actor_role not in [
        OrganizationMembership.Role.OWNER,
        OrganizationMembership.Role.ADMIN,
        OrganizationMembership.Role.MANAGER,
        OrganizationMembership.Role.AGENT,
    ]:
        raise PermissionDenied("You do not have permission to assign requests.")

    if assignee_user:
        assignee_role = get_user_role_in_org(
            assignee_user, request_obj.organization
        )
        if not assignee_role:
            raise ValidationError(
                "Assignee must be a member of the organization."
            )

    old_assignee = request_obj.assignee
    request_obj.assignee = assignee_user
    request_obj.save()

    assignee_email = assignee_user.email if assignee_user else None
    log_audit_event(
        request=request_obj,
        actor=actor_user,
        action="assigned",
        metadata={
            "assignee": assignee_email,
            "previous_assignee": (
                old_assignee.email if old_assignee else None
            ),
        },
    )

    if assignee_user and assignee_user != actor_user:
        create_notification(
            user=assignee_user,
            org=request_obj.organization,
            type_name="assigned",
            title="Request Assigned",
            message=f"Request REQ-{request_obj.id} has been assigned to you.",
            related_request=request_obj,
        )

    return request_obj


@transaction.atomic
def change_status(request_obj: Request, new_status: str, actor_user) -> Request:
    actor_role = get_user_role_in_org(actor_user, request_obj.organization)
    if not actor_role or actor_role not in [
        OrganizationMembership.Role.OWNER,
        OrganizationMembership.Role.ADMIN,
        OrganizationMembership.Role.MANAGER,
        OrganizationMembership.Role.AGENT,
    ]:
        if (
            request_obj.requester == actor_user
            and new_status == Request.Status.CANCELLED
        ):
            if request_obj.status in [
                Request.Status.COMPLETED,
                Request.Status.CANCELLED,
            ]:
                raise ValidationError(
                    "Cannot cancel a completed or already cancelled request."
                )
        else:
            raise PermissionDenied(
                "You do not have permission to change the status of this request."
            )

    old_status = request_obj.status
    request_obj.status = new_status

    if new_status == Request.Status.COMPLETED:
        request_obj.completed_at = timezone.now()
        request_obj.current_step = None
    elif new_status == Request.Status.CANCELLED:
        request_obj.current_step = None

    request_obj.save()

    log_audit_event(
        request=request_obj,
        actor=actor_user,
        action="status_changed",
        metadata={"old_status": old_status, "new_status": new_status},
    )

    if request_obj.requester != actor_user:
        create_notification(
            user=request_obj.requester,
            org=request_obj.organization,
            type_name="status_changed",
            title="Request Status Updated",
            message=f"Request REQ-{request_obj.id} status changed to {request_obj.get_status_display()}.",
            related_request=request_obj,
        )

    return request_obj


@transaction.atomic
def advance_workflow(request_obj: Request) -> Request:
    if not request_obj.workflow or not request_obj.current_step:
        return request_obj

    next_step = (
        request_obj.workflow.steps.filter(
            order__gt=request_obj.current_step.order
        )
        .order_by("order")
        .first()
    )

    old_step_name = request_obj.current_step.name

    if next_step:
        request_obj.current_step = next_step
        if next_step.step_type == WorkflowStep.StepType.APPROVAL:
            request_obj.status = Request.Status.PENDING_APPROVAL
            Approval.objects.create(
                request=request_obj,
                workflow_step=next_step,
                status=Approval.Status.PENDING,
            )
            notify_organization_role(
                org=request_obj.organization,
                role=next_step.required_role,
                type_name="approval_required",
                title="Approval Required",
                message=f"Request REQ-{request_obj.id} requires approval for step {next_step.name}.",
                related_request=request_obj,
            )
        else:
            # Let's map step types to appropriate statuses.
            # Review step defaults to SUBMITTED status (so agents can pick it up).
            # Task step defaults to IN_PROGRESS (or stays SUBMITTED until assigned).
            # Let's set request status to SUBMITTED so agents can see and assign themselves.
            # This directly supports the scenario "workflow advances to IT Review. Agent assigns and moves to In Progress."
            request_obj.status = Request.Status.SUBMITTED

        log_audit_event(
            request=request_obj,
            actor=None,
            action="workflow_advanced",
            metadata={
                "old_step": old_step_name,
                "new_step": next_step.name,
                "step_type": next_step.step_type,
            },
        )
    else:
        request_obj.status = Request.Status.COMPLETED
        request_obj.completed_at = timezone.now()
        request_obj.current_step = None

        log_audit_event(
            request=request_obj,
            actor=None,
            action="completed",
            metadata={"final_step": old_step_name},
        )

        create_notification(
            user=request_obj.requester,
            org=request_obj.organization,
            type_name="completed",
            title="Request Completed",
            message=f"Your request REQ-{request_obj.id} has been successfully completed.",
            related_request=request_obj,
        )

    request_obj.save()
    return request_obj
