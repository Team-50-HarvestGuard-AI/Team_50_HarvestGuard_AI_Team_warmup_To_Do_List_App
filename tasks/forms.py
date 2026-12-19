from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import EMOJIS, TaskItem, TaskList


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, max_length=254)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class TaskListForm(forms.ModelForm):
    emoji = forms.ChoiceField(choices=[(e, e) for e in EMOJIS], required=False, widget=forms.RadioSelect)

    class Meta:
        model = TaskList
        fields = ["name", "emoji"]
        widgets = {"name": forms.TextInput(attrs={"placeholder": "e.g. Product launch", "maxlength": 80})}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        value = self.cleaned_data["name"].strip()
        if not value:
            raise forms.ValidationError("Give your list a name.")
        clash = TaskList.objects.filter(owner=self.owner, name__iexact=value)
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if self.owner and clash.exists():
            raise forms.ValidationError("You already have a list with that name.")
        return value

    def clean_emoji(self):
        return self.cleaned_data.get("emoji") or "📋"


class TaskItemForm(forms.ModelForm):
    class Meta:
        model = TaskItem
        fields = ["text", "priority", "due_date"]
        widgets = {
            "text": forms.TextInput(attrs={"placeholder": "What needs to get done?", "maxlength": 240}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["priority"].required = False  # falls back to Medium

    def clean_priority(self):
        return self.cleaned_data.get("priority") or TaskItem.Priority.MEDIUM

    def clean_text(self):
        value = self.cleaned_data["text"].strip()
        if not value:
            raise forms.ValidationError("Task text cannot be empty.")
        return value
