from django.db import transaction

from django_filters.rest_framework import DjangoFilterBackend

from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from .models import StudentProfile, InternshipRequest

from .serializers import (
    StudentProfileSerializer,
    InternshipRequestSerializer,
)

from .permissions import (
    IsStudentOrReadOnly,
    IsReviewer,
)


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related('user')
    serializer_class = StudentProfileSerializer
    permission_classes = [IsStudentOrReadOnly]

    def perform_create(self, serializer):
        if hasattr(self.request.user, 'student_profile'):
            raise ValidationError({
                'student': 'You already have a student profile.'
            })

        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        if instance.internship_requests.exists():
            raise ValidationError({
                'student': 'Remove linked internship requests first.'
            })

        instance.delete()


class InternshipRequestViewSet(viewsets.ModelViewSet):
    queryset = InternshipRequest.objects.select_related(
        'student__user'
    )

    serializer_class = InternshipRequestSerializer

    permission_classes = [IsStudentOrReadOnly]

    # Challenge B — Search and filtering
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
    ]

    filterset_fields = ['status']

    search_fields = ['company_name']

    def get_queryset(self):
        queryset = super().get_queryset()

        if self.action in ('update', 'partial_update', 'destroy'):
            return queryset.select_for_update()

        return queryset

    def get_object(self):
        internship = super().get_object()

        if (
            self.action in ('update', 'partial_update', 'destroy')
            and internship.status != 'PENDING'
        ):
            raise ValidationError({
                'status': 'Reviewed requests cannot be modified.'
            })

        return internship

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def _review(self, decision):
        internship = self.get_object()

        updated = InternshipRequest.objects.filter(
            pk=internship.pk,
            status='PENDING',
        ).update(status=decision)

        if not updated:
            raise ValidationError({
                'status': 'Only pending requests can be reviewed.'
            })

        internship.status = decision

        serializer = self.get_serializer(internship)

        return Response(
            {
                'message': (
                    f"Internship request successfully "
                    f"{decision.lower()}."
                ),
                'data': serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=['post'],
        url_path='approve',
        permission_classes=[IsReviewer],
    )
    def approve(self, request, pk=None):
        return self._review('APPROVED')

    @action(
        detail=True,
        methods=['post'],
        url_path='reject',
        permission_classes=[IsReviewer],
    )
    def reject(self, request, pk=None):
        return self._review('REJECTED')