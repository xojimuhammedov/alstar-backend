from drf_spectacular.utils import extend_schema
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User


class MeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "is_staff",
            "is_superuser",
        ]


@extend_schema(tags=["Auth"], responses=MeSerializer)
class MeView(APIView):
    """Joriy foydalanuvchi (JWT `Authorization: Bearer <access>` bilan)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)
