from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project
from users.models import Skill, User


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей, навыки и проекты."

    @transaction.atomic
    def handle(self, *args, **options):
        demo_users = (
            {
                "email": "maria@teamfinder.local",
                "name": "Мария",
                "surname": "Иванова",
                "phone": "+79990000011",
                "about": "Backend-разработчик, работаю с Python и Django.",
                "github_url": "https://github.com/maria",
                "skills": ("Python", "Django", "PostgreSQL"),
                "project": "Сервис обмена книгами",
                "description": "Платформа для поиска и обмена книгами в своём городе.",
            },
            {
                "email": "alex@teamfinder.local",
                "name": "Алексей",
                "surname": "Смирнов",
                "phone": "+79990000012",
                "about": "Frontend-разработчик, создаю интерфейсы на React.",
                "github_url": "https://github.com/alex",
                "skills": ("JavaScript", "React", "Docker"),
                "project": "Планировщик путешествий",
                "description": "Совместное планирование маршрутов, бюджета и мест поездки.",
            },
            {
                "email": "dmitry@teamfinder.local",
                "name": "Дмитрий",
                "surname": "Петров",
                "phone": "+79990000013",
                "about": "UX/UI-дизайнер и frontend-энтузиаст.",
                "github_url": "https://github.com/dmitry",
                "skills": ("Figma", "JavaScript"),
                "project": "Трекер привычек команды",
                "description": "Небольшое приложение для общих целей и отслеживания привычек.",
            },
        )
        for data in demo_users:
            user = User.objects.filter(email=data["email"]).first()
            if user is None:
                user = User.objects.create_user(
                    email=data["email"],
                    password="TeamFinder123!",
                    name=data["name"],
                    surname=data["surname"],
                    phone=data["phone"],
                    about=data["about"],
                    github_url=data["github_url"],
                )
            skills = [
                Skill.objects.get_or_create(name=name)[0] for name in data["skills"]
            ]
            user.skills.add(*skills)
            project, _ = Project.objects.get_or_create(
                owner=user,
                name=data["project"],
                defaults={
                    "description": data["description"],
                    "github_url": "https://github.com/teamfinder/demo",
                    "status": Project.Status.OPEN,
                },
            )
            project.participants.add(user)
        self.stdout.write(
            self.style.SUCCESS(
                "Демо-данные готовы. Пароль пользователей: TeamFinder123!"
            )
        )
