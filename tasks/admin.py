from django.contrib import admin

from .models import TaskItem, TaskList


class TaskItemInline(admin.TabularInline):
    model = TaskItem
    extra = 0


@admin.register(TaskList)
class TaskListAdmin(admin.ModelAdmin):
    list_display = ("name", "emoji", "owner", "created_at", "updated_at")
    search_fields = ("name", "owner__username", "owner__email")
    inlines = [TaskItemInline]


@admin.register(TaskItem)
class TaskItemAdmin(admin.ModelAdmin):
    list_display = ("text", "task_list", "priority", "due_date", "is_done")
    list_filter = ("is_done", "priority")
    search_fields = ("text", "task_list__name")
