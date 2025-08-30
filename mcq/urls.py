from django.urls import path
from .views import mcq_view, ask_questions_view, upload_pdf_view


urlpatterns = [
    path('mcq/', mcq_view, name='mcq_view'),
    path('ask/', ask_questions_view, name='ask_questions_view'),
    path('upload/', upload_pdf_view, name='upload_pdf_view'),
]