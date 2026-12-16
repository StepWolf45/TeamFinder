import hashlib
import io
import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.files.base import ContentFile
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont


class Skill(models.Model):
    name = models.CharField("Название", max_length=124, unique=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        constraints = [
            models.UniqueConstraint(Lower("name"), name="unique_skill_name_ci")
        ]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("Адрес электронной почты обязателен.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to="avatars/")
    phone = models.CharField(
        "Телефон",
        max_length=12,
        unique=True,
        blank=True,
        null=True,
        validators=[
            RegexValidator(
                regex=r"^\+7\d{10}$",
                message="Введите телефон в формате +7XXXXXXXXXX.",
            )
        ],
    )
    github_url = models.URLField("GitHub", blank=True)
    about = models.TextField("О себе", max_length=256, blank=True)
    skills = models.ManyToManyField(
        Skill, related_name="users", blank=True, verbose_name="Навыки"
    )
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Администратор", default=False)
    date_joined = models.DateTimeField("Дата регистрации", default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ("-date_joined", "-id")
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        return f"{self.name} {self.surname}".strip()

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.name

    def _generate_avatar(self):
        palette = ("#DCE7F5", "#E7E0F3", "#DCEFE6", "#F3E5D8", "#E8E3D5")
        digest = hashlib.sha256(self.email.encode("utf-8")).digest()
        background = palette[digest[0] % len(palette)]
        image = Image.new("RGB", (256, 256), background)
        draw = ImageDraw.Draw(image)
        initial = (self.name[:1] or self.email[:1] or "?").upper()
        font = ImageFont.load_default(size=112)
        try:
            bounds = draw.textbbox((0, 0), initial, font=font)
            width = bounds[2] - bounds[0]
            height = bounds[3] - bounds[1]
            draw.text(
                ((256 - width) / 2 - bounds[0], (256 - height) / 2 - bounds[1]),
                initial,
                fill="#29344A",
                font=font,
            )
        except UnicodeEncodeError:
            draw.text((112, 88), "?", fill="#29344A", font=font)
        output = io.BytesIO()
        image.save(output, format="PNG")
        self.avatar.save(
            f"avatar_{uuid.uuid4().hex}.png",
            ContentFile(output.getvalue()),
            save=False,
        )

    def save(self, *args, **kwargs):
        self.email = self.__class__.objects.normalize_email(self.email).lower()
        if not self.avatar:
            self._generate_avatar()
        super().save(*args, **kwargs)
