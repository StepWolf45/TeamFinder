from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from teamfinder.forms import StyledFormMixin
from teamfinder.validators import validate_github_url

from .models import User


class RegistrationForm(StyledFormMixin, forms.ModelForm):
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Пользователь с таким email уже существует.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        if password:
            candidate = User(
                email=cleaned_data.get("email", ""),
                name=cleaned_data.get("name", ""),
                surname=cleaned_data.get("surname", ""),
            )
            try:
                validate_password(password, candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(StyledFormMixin, forms.Form):
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")
        if email and password:
            self.user_cache = authenticate(
                self.request, username=email.lower(), password=password
            )
            if self.user_cache is None:
                self.add_error(None, "Неверный имейл или пароль")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class ProfileForm(StyledFormMixin, forms.ModelForm):
    phone = forms.CharField(
        label="Телефон",
        max_length=12,
        help_text="Формат: 8XXXXXXXXXX или +7XXXXXXXXXX",
    )

    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")
        widgets = {
            "about": forms.Textarea(attrs={"rows": 4}),
            "avatar": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if phone.startswith("8") and len(phone) == 11 and phone[1:].isdigit():
            phone = f"+7{phone[1:]}"
        if not phone.startswith("+7") or len(phone) != 12 or not phone[2:].isdigit():
            raise ValidationError("Введите телефон в формате 8XXXXXXXXXX или +7XXXXXXXXXX.")
        users = User.objects.filter(phone=phone)
        if self.instance.pk:
            users = users.exclude(pk=self.instance.pk)
        if users.exists():
            raise ValidationError("Этот номер телефона уже используется.")
        return phone

    def clean_github_url(self):
        return validate_github_url(self.cleaned_data.get("github_url", ""))


class StyledPasswordChangeForm(StyledFormMixin, PasswordChangeForm):
    pass
