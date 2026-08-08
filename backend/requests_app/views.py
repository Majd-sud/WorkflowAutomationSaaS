from rest_framework import viewsets, permissions, status, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.contrib.auth import get_user_model
from .models import Request
from .serializers import RequestSerializer
from .services import submit_request, assign_request, change_status
from audit.models import AuditEvent
from audit.serializers import AuditEventSerializer
from organizations.permissions import IsOrganizationMember
from organizations.models import OrganizationMembership

User = get_user_model()


class RequestViewSet(viewsets.ModelViewSet):
    serializer_class = RequestSerializer
    queryset = Request.objects.all()
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = [
        "status",
        "priority",
        "category",
        "assignee",
        "requester",
        "workflow",
        "organization",
    ]
    search_fields = [
        "title",
        "description",
        "requester__first_name",
        "requester__last_name",
        "requester__email",
    ]
    ordering_fields = ["created_at", "updated_at", "priority", "status"]
    ordering = ["-created_at"]

    def get_permissions(self):
        return [permissions.IsAuthenticated(), IsOrganizationMember()]

    def get_queryset(self):
        user = self.request.user
        memberships = OrganizationMembership.objects.filter(user=user)

        q_filter = Q(pk__in=[])  # Empty initial queryset

        for membership in memberships:
            org = membership.organization
            if membership.role == OrganizationMembership.Role.EMPLOYEE:
                q_filter |= Q(organization=org, requester=user)
            else:
                q_filter |= Q(organization=org)

        return Request.objects.filter(q_filter).distinct()

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        request_obj = self.get_object()
        try:
            submit_request(request_obj, request.user)
            return Response(
                RequestSerializer(request_obj).data, status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        request_obj = self.get_object()
        assignee_id = request.data.get("assignee")
        assignee_user = None
        if assignee_id:
            try:
                assignee_user = User.objects.get(id=assignee_id)
            except User.DoesNotExist:
                return Response(
                    {"detail": "Assignee user not found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        try:
            assign_request(request_obj, assignee_user, request.user)
            return Response(
                RequestSerializer(request_obj).data, status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=["post"], url_path="change-status")
    def change_status_action(self, request, pk=None):
        request_obj = self.get_object()
        new_status = request.data.get("status")
        if not new_status:
            return Response(
                {"detail": "Status field is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            change_status(request_obj, new_status, request.user)
            return Response(
                RequestSerializer(request_obj).data, status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=["get"])
    def activity(self, request, pk=None):
        request_obj = self.get_object()
        events = AuditEvent.objects.filter(request=request_obj).order_by(
            "created_at"
        )
        serializer = AuditEventSerializer(events, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        request_obj = self.get_object()
        comment = request.data.get("comment", "")
        from approvals.services import process_approval_decision
        try:
            approval = process_approval_decision(
                request_obj.id, request.user, "approve", comment
            )
            from approvals.serializers import ApprovalSerializer
            return Response(
                ApprovalSerializer(approval).data, status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        request_obj = self.get_object()
        comment = request.data.get("comment", "")
        from approvals.services import process_approval_decision
        try:
            approval = process_approval_decision(
                request_obj.id, request.user, "reject", comment
            )
            from approvals.serializers import ApprovalSerializer
            return Response(
                ApprovalSerializer(approval).data, status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST
            )
