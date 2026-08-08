from django.db import models
from django.conf import settings
from organizations.models import Organization, OrganizationMembership


class Workflow(models.Model):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="workflows",
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_workflows",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.organization.name})"


class WorkflowStep(models.Model):

    class StepType(models.TextChoices):
        APPROVAL = "approval", "Approval"
        TASK = "task", "Task"
        REVIEW = "review", "Review"
        COMPLETION = "completion", "Completion"

    workflow = models.ForeignKey(
        Workflow,
        on_delete=models.CASCADE,
        related_name="steps",
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    order = models.IntegerField()
    step_type = models.CharField(
        max_length=20,
        choices=StepType.choices,
        default=StepType.TASK,
    )
    required_role = models.CharField(
        max_length=20,
        choices=OrganizationMembership.Role.choices,
        default=OrganizationMembership.Role.EMPLOYEE,
    )
    is_required = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["workflow", "order"],
                name="unique_workflow_step_order",
            )
        ]

    def __str__(self):
        return f"{self.workflow.name} - Step {self.order}: {self.name} ({self.step_type})"
