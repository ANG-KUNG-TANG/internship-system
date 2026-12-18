from django.urls import path
from .views import InternshipRequestDetailView, InternshipRequestListCreateView

urlpatterns = [
    path('v1/internships/', InternshipRequestListCreateView.as_view(), name='internship-list-create'),
    path('v1/internships/<int:pk>/', InternshipRequestDetailView.as_view(), name='internship-detail'),
]