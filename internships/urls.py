from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    StudentProfileViewSet,
    InternshipRequestViewSet,
)


router = DefaultRouter()

router.register(
    r'students',
    StudentProfileViewSet,
    basename='student',
)

router.register(
    r'requests',
    InternshipRequestViewSet,
    basename='internship-request',
)


urlpatterns = [
    path('v1/', include(router.urls)),

    # Week 6 backward compatibility
    path(
        'v1/internships/',
        InternshipRequestViewSet.as_view({
            'get': 'list',
            'post': 'create',
        }),
        name='internship-list-create',
    ),

    path(
        'v1/internships/<int:pk>/',
        InternshipRequestViewSet.as_view({
            'get': 'retrieve',
            'put': 'update',
            'patch': 'partial_update',
            'delete': 'destroy',
        }),
        name='internship-detail',
    ),
]