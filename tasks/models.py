from django.conf import settings
from django.db import models
from django.utils import timezone

EMOJIS = ["📋", "🚀", "🛒", "💼", "📚", "🏠", "💪", "🎯", "🎨", "✈️"]


class TaskList(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="task_lists")
    name = models.CharField(max_length=80)
    emoji = models.CharField(max_length=8, default="📋")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="unique_list_name_per_owner")]

    def __str__(self):
        return self.name

    def counts(self):
        """Return (open, done, total) with a single query."""
        done = self.items.filter(is_done=True).count()
        total = self.items.count()
        return total - done, done, total

    @property
    def open_count(self):
        return self.items.filter(is_done=False).count()

    @property
    def total_count(self):
        return self.items.count()


class TaskItem(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    task_list = models.ForeignKey(TaskList, on_delete=models.CASCADE, related_name="items")
    text = models.CharField(max_length=240)
    is_done = models.BooleanField(default=False)
    priority = models.CharField(max_length=6, choices=Priority.choices, default=Priority.MEDIUM)
    due_date = models.DateField(null=True, blank=True)
    position = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["is_done", "position", "id"]

    def __str__(self):
        return self.text

    @property
    def is_overdue(self):
        return bool(self.due_date and not self.is_done and self.due_date < timezone.localdate())

    @property
    def is_due_today(self):
        return bool(self.due_date and not self.is_done and self.due_date == timezone.localdate())
