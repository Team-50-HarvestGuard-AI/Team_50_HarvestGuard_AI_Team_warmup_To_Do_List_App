import csv
import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Case, Count, F, IntegerField, Max, Q, When
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import SignUpForm, TaskItemForm, TaskListForm
from .models import EMOJIS, TaskItem, TaskList
from .samples import load_samples

MAX_BULK = 50


# ---------- helpers ----------
def progress_message(percent, total):
    if total == 0:
        return "Add your first task to get started."
    if percent == 100:
        return "All done. Take a bow! 🎉"
    if percent >= 75:
        return "Almost there. Finish strong!"
    if percent >= 50:
        return "Over halfway. Keep the momentum."
    if percent >= 25:
        return "Nice start. Keep going."
    return "Every journey starts with one tick."


def list_stats(task_list):
    open_, done, total = task_list.counts()
    percent = round(done * 100 / total) if total else 0
    overdue = task_list.items.filter(is_done=False, due_date__lt=timezone.localdate()).count()
    return {"open": open_, "done": done, "total": total, "percent": percent,
            "overdue": overdue, "message": progress_message(percent, total)}


def is_ajax(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest"


def owned_list(request, pk):
    return get_object_or_404(TaskList, pk=pk, owner=request.user)


def owned_item(request, pk, item_pk):
    task_list = owned_list(request, pk)
    return task_list, get_object_or_404(TaskItem, pk=item_pk, task_list=task_list)


def back(request, pk):
    """Return to the list page, keeping the user's filter/search/sort if `next` is safe."""
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(target, {request.get_host()}, request.is_secure()):
        return redirect(target)
    return redirect("list_detail", pk=pk)


def flash_errors(request, form, fallback):
    errors = [e for errs in form.errors.values() for e in errs]
    messages.error(request, errors[0] if errors else fallback)


def touch(task_list):
    task_list.save(update_fields=["updated_at"])


def next_position(task_list):
    return (task_list.items.aggregate(m=Max("position"))["m"] or 0) + 1


# ---------- auth ----------
def home(request):
    return redirect("dashboard" if request.user.is_authenticated else "login")


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome to Taskflow. Your workspace is ready.")
        return redirect("dashboard")
    return render(request, "registration/signup.html", {"form": form})


# ---------- dashboard & lists ----------
@login_required
def dashboard(request):
    today = timezone.localdate()
    lists = list(
        TaskList.objects.filter(owner=request.user).annotate(
            item_total=Count("items"),
            done_total=Count("items", filter=Q(items__is_done=True)),
            overdue_total=Count("items", filter=Q(items__is_done=False, items__due_date__lt=today)),
        )
    )
    for l in lists:
        l.open_total = l.item_total - l.done_total
        l.percent = round(l.done_total * 100 / l.item_total) if l.item_total else 0
    total = sum(l.item_total for l in lists)
    done = sum(l.done_total for l in lists)
    percent = round(done * 100 / total) if total else 0
    attention = (
        TaskItem.objects.filter(task_list__owner=request.user, is_done=False, due_date__lte=today + timedelta(days=3))
        .select_related("task_list").order_by("due_date", "id")[:6]
    )
    return render(request, "tasks/dashboard.html", {
        "lists": lists, "emojis": EMOJIS, "attention": attention,
        "total_lists": len(lists), "total_open": total - done, "total_done": done, "percent": percent,
        "message": progress_message(percent, total),
        "overdue": sum(l.overdue_total for l in lists),
        "done_today": TaskItem.objects.filter(task_list__owner=request.user, completed_at__date=today).count(),
    })


@login_required
@require_POST
def create_list(request):
    form = TaskListForm(request.POST, owner=request.user)
    if form.is_valid():
        obj = form.save(commit=False)
        obj.owner = request.user
        obj.save()
        messages.success(request, "Your list was created. Add some tasks!")
        return redirect("list_detail", pk=obj.pk)
    flash_errors(request, form, "Please enter a valid list name.")
    return redirect("dashboard")


@login_required
@require_POST
def add_samples(request):
    created = load_samples(request.user)
    if created:
        messages.success(request, f"Added {created} sample list{'s' if created != 1 else ''} to explore.")
    else:
        messages.info(request, "You already have all the sample lists.")
    return redirect("dashboard")


@login_required
def list_detail(request, pk):
    obj = owned_list(request, pk)
    mode = request.GET.get("filter", "all")
    mode = mode if mode in ("all", "open", "done") else "all"
    sort = request.GET.get("sort", "manual")
    sort = sort if sort in ("manual", "due", "priority", "newest") else "manual"
    q = request.GET.get("q", "").strip()

    items = obj.items.all()
    if mode == "open":
        items = items.filter(is_done=False)
    elif mode == "done":
        items = items.filter(is_done=True)
    if q:
        items = items.filter(text__icontains=q)
    if sort == "due":
        items = items.order_by("is_done", F("due_date").asc(nulls_last=True), "position")
    elif sort == "priority":
        rank = Case(When(priority="high", then=0), When(priority="medium", then=1), default=2, output_field=IntegerField())
        items = items.order_by("is_done", rank, "position")
    elif sort == "newest":
        items = items.order_by("is_done", "-id")

    return render(request, "tasks/list_detail.html", {
        "task_list": obj, "items": items, "filter_value": mode, "sort": sort, "q": q,
        "stats": list_stats(obj), "emojis": EMOJIS, "form": TaskItemForm(),
        "sortable": mode == "all" and sort == "manual" and not q,
        "priorities": TaskItem.Priority.choices,
    })


@login_required
@require_POST
def rename_list(request, pk):
    obj = owned_list(request, pk)
    form = TaskListForm(request.POST, instance=obj, owner=request.user)
    if form.is_valid():
        form.save()
        messages.success(request, "List updated.")
    else:
        flash_errors(request, form, "Please provide a valid list name.")
    return redirect("list_detail", pk=pk)


@login_required
@require_POST
def delete_list(request, pk):
    owned_list(request, pk).delete()
    messages.success(request, "List deleted.")
    return redirect("dashboard")


@login_required
def export_list(request, pk):
    obj = owned_list(request, pk)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="taskflow-list-{obj.pk}.csv"'
    writer = csv.writer(response)
    writer.writerow(["Task", "Status", "Priority", "Due date"])
    for item in obj.items.all():
        writer.writerow([item.text, "done" if item.is_done else "open", item.priority, item.due_date or ""])
    return response


# ---------- tasks ----------
@login_required
@require_POST
def create_item(request, pk):
    obj = owned_list(request, pk)
    form = TaskItemForm(request.POST)
    if form.is_valid():
        item = form.save(commit=False)
        item.task_list = obj
        item.position = next_position(obj)
        item.save()
        touch(obj)
        messages.success(request, "Task added.")
    else:
        flash_errors(request, form, "Enter a task before adding it.")
    return back(request, pk)


@login_required
@require_POST
def bulk_create_items(request, pk):
    obj = owned_list(request, pk)
    lines = [ln.strip()[:240] for ln in request.POST.get("lines", "").splitlines() if ln.strip()][:MAX_BULK]
    if not lines:
        messages.error(request, "Type one task per line.")
        return back(request, pk)
    start = next_position(obj)
    TaskItem.objects.bulk_create([TaskItem(task_list=obj, text=t, position=start + i) for i, t in enumerate(lines)])
    touch(obj)
    messages.success(request, f"Added {len(lines)} task{'s' if len(lines) != 1 else ''}.")
    return back(request, pk)


@login_required
@require_POST
def edit_item(request, pk, item_pk):
    obj, item = owned_item(request, pk, item_pk)
    form = TaskItemForm(request.POST, instance=item)
    if form.is_valid():
        form.save()
        touch(obj)
        messages.success(request, "Task updated.")
    else:
        flash_errors(request, form, "Task text cannot be empty.")
    return back(request, pk)


@login_required
@require_POST
def toggle_item(request, pk, item_pk):
    obj, item = owned_item(request, pk, item_pk)
    item.is_done = not item.is_done
    item.completed_at = timezone.now() if item.is_done else None
    item.save(update_fields=["is_done", "completed_at", "updated_at"])
    touch(obj)
    if is_ajax(request):
        return JsonResponse({"is_done": item.is_done, "overdue": item.is_overdue, "due_today": item.is_due_today,
                             "stats": list_stats(obj)})
    return back(request, pk)


@login_required
@require_POST
def delete_item(request, pk, item_pk):
    obj, item = owned_item(request, pk, item_pk)
    item.delete()
    touch(obj)
    if is_ajax(request):
        return JsonResponse({"deleted": True, "stats": list_stats(obj)})
    messages.success(request, "Task removed.")
    return back(request, pk)


@login_required
@require_POST
def clear_completed(request, pk):
    obj = owned_list(request, pk)
    count, _ = obj.items.filter(is_done=True).delete()
    messages.success(request, f"Cleared {count} completed task{'s' if count != 1 else ''}.")
    return back(request, pk)


@login_required
@require_POST
def reorder_items(request, pk):
    obj = owned_list(request, pk)
    try:
        ids = [int(i) for i in json.loads(request.body)["order"]]
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"error": "Invalid order"}, status=400)
    items = {i.pk: i for i in obj.items.filter(pk__in=ids)}  # only this user's list items
    changed = []
    for position, item_id in enumerate(ids):
        item = items.get(item_id)
        if item and item.position != position:
            item.position = position
            changed.append(item)
    TaskItem.objects.bulk_update(changed, ["position"])
    return JsonResponse({"ok": True})
