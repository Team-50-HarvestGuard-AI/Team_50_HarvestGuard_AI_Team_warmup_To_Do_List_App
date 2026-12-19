"""Starter content used by the `seed_demo` command and the 'Add sample tasks' button.
Each task: (text, priority, days from today for the due date or None, done?)"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import TaskItem, TaskList

SAMPLES = {
    ("🚀", "Launch week"): [
        ("Finalise landing page copy", "high", 1, False),
        ("Record 2-minute product demo", "high", 2, False),
        ("Set up analytics dashboard", "medium", 3, False),
        ("Email the beta testers", "medium", -1, False),
        ("Fix signup form bug", "high", -2, True),
        ("Write release notes", "low", 4, False),
        ("Schedule social posts", "low", 5, True),
        ("Book a launch-day check-in call", "medium", 0, False),
    ],
    ("🛒", "Groceries"): [
        ("Tomatoes and onions", "medium", None, True),
        ("Rice (5kg)", "medium", None, False),
        ("Fresh plantain", "low", None, False),
        ("Eggs", "high", None, True),
        ("Groundnut oil", "low", None, False),
        ("Bottled water", "medium", None, False),
    ],
    ("📚", "Study plan"): [
        ("Read chapter 4: APIs and auth", "high", 1, False),
        ("Finish Django REST exercises", "medium", 3, False),
        ("Review flashcards", "low", 0, True),
        ("Build a mini project", "high", 7, False),
        ("Summarise notes from last week", "low", -3, True),
    ],
    ("💪", "Healthy habits"): [
        ("20-minute morning walk", "medium", 0, True),
        ("Drink 2 litres of water", "medium", 0, True),
        ("Stretch before bed", "low", 0, False),
        ("Plan next week's meals", "medium", 2, False),
        ("Sleep before 11pm", "high", 0, False),
    ],
}


@transaction.atomic
def load_samples(user):
    """Create the sample lists for `user`, skipping names they already have. Returns lists created."""
    today = timezone.localdate()
    created = 0
    for (emoji, name), tasks in SAMPLES.items():
        if TaskList.objects.filter(owner=user, name__iexact=name).exists():
            continue
        todo_list = TaskList.objects.create(owner=user, name=name, emoji=emoji)
        TaskItem.objects.bulk_create([
            TaskItem(
                task_list=todo_list, text=text, priority=priority, is_done=done, position=i,
                due_date=today + timedelta(days=days) if days is not None else None,
                completed_at=timezone.now() if done else None,
            )
            for i, (text, priority, days, done) in enumerate(tasks)
        ])
        created += 1
    return created
