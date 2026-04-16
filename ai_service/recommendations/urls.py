from django.urls import path
from .views import TrackEventView, RecommendView, SearchView, ChatView, HealthView, ETLView, TrainView

urlpatterns = [
    path("events/", TrackEventView.as_view()),
    path("recommendations/", RecommendView.as_view()),
    path("search/", SearchView.as_view()),
    path("chat/", ChatView.as_view()),
    path("health/", HealthView.as_view()),
    path("etl/", ETLView.as_view()),
    path("train/", TrainView.as_view()),
]
