from rest_framework import serializers

from .models import Project


class ProjectSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    participants = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    participants_count = serializers.IntegerField(
        source="participants.count", read_only=True
    )

    class Meta:
        model = Project
        fields = (
            "id",
            "name",
            "description",
            "owner",
            "created_at",
            "github_url",
            "status",
            "participants",
            "participants_count",
        )


class ProjectCompleteSerializer(serializers.Serializer):
    status = serializers.CharField()
    project_status = serializers.ChoiceField(choices=Project.Status.choices)


class ProjectParticipationSerializer(serializers.Serializer):
    status = serializers.CharField()
    participant = serializers.BooleanField()
    participating = serializers.BooleanField()
    participants_count = serializers.IntegerField()
