"""Scheduler URLs."""

from django.urls import path
from .views import (
    FreeSlotsView,
    ConflictsView,
    ProposeScheduleView,
    ApplyScheduleProposalView,
    PlanDayView,
    BookSlotView,
    AISuggestRescheduleView,
)

urlpatterns = [
    path('free-slots/', FreeSlotsView.as_view(), name='schedule-free-slots'),
    path('conflicts/', ConflictsView.as_view(), name='schedule-conflicts'),
    path('propose/', ProposeScheduleView.as_view(), name='schedule-propose'),
    path('apply/', ApplyScheduleProposalView.as_view(), name='schedule-apply'),
    path('plan-day/', PlanDayView.as_view(), name='schedule-plan-day'),
    path('book-slot/', BookSlotView.as_view(), name='schedule-book-slot'),
    path('ai-suggest/', AISuggestRescheduleView.as_view(), name='schedule-ai-suggest'),
]
