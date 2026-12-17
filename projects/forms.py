from django import forms

from team_finder.forms import StyledFormMixin
from team_finder.validators import validate_github_url

from .models import Project


class ProjectForm(StyledFormMixin, forms.ModelForm):
    status = forms.ChoiceField(
        label="Статус",
        choices=(("open", "Открыт"), ("closed", "Закрыт")),
    )

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Опишите ваш проект…"}
            ),
            "github_url": forms.URLInput(
                attrs={"placeholder": "https://github.com/username/repository"}
            ),
        }

    def clean_github_url(self):
        return validate_github_url(self.cleaned_data.get("github_url", ""))
