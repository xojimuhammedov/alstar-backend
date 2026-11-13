from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.throttling import ScopedRateThrottle

from .models import Lead
from .notifications import notify_new_lead
from .serializers import LeadCreateSerializer


@extend_schema(tags=["Arizalar"])
class LeadCreateView(generics.CreateAPIView):
    """Saytdagi «Bog'lanish / Narx so'rash / Namuna so'rash / Texnik savol» formasi.

    `type`: general | quote | sample | technical. `product` va `finish` slug bilan
    beriladi (`a2`, `matte`). Bir IP'dan soatiga 10 tagacha ariza qabul qilinadi.
    """

    queryset = Lead.objects.all()
    serializer_class = LeadCreateSerializer
    # Public anonymous form: no session auth, so an admin's cookie on the same
    # domain can never trigger a CSRF 403 on the site.
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "leads"

    def perform_create(self, serializer):
        # Same identity the throttle keys on (honours NUM_PROXIES), so a spoofed
        # X-Forwarded-For is neither stored nor able to dodge the limit.
        ident = ScopedRateThrottle().get_ident(self.request)
        lead = serializer.save(
            ip_address=ident or None,
            user_agent=self.request.META.get("HTTP_USER_AGENT", "")[:300],
        )
        transaction.on_commit(lambda: notify_new_lead(lead))
