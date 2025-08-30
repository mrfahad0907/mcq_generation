from django.shortcuts import render, redirect
from django.contrib import messages
from .helper import generate_mcq, generate_helpful_answer_from_documents
from .models import Pdf
import os
import json


def mcq_view(request):
    pdf_objects = Pdf.objects.all()

    pdf_list = []
    for pdf in pdf_objects:
        file_name = os.path.splitext(os.path.basename(pdf.file.url))[0]
        pdf_list.append({
            "title": pdf.title,
            "file_name": file_name
        })

    mcq_result = None

    if request.method == "POST":
        selected_file_name = request.POST.get("file_name")
        count = request.POST.get("num_questions")
        if selected_file_name:
            res = generate_mcq(selected_file_name, count)
            print(res)

            if res:
                mcq_result = json.loads(res)

    context = {
        "pdf_data": pdf_list,
        "mcq_result": mcq_result
    }
    return render(request, 'mcq_create.html', context)


def ask_questions_view(request):
    if request.method == "POST":
        question = request.POST.get("question")

        answer = generate_helpful_answer_from_documents(question)
        context = {
            "question": question,
            "answer": answer,
        }
        return render(request, 'ask_questions.html', context)

    context = {
        "pdf_data": Pdf.objects.all()
    }
    return render(request, 'ask_questions.html', context)


def upload_pdf_view(request):
    if request.method == "POST":
        title = request.POST.get("title")
        file = request.FILES.get("file")

        pdf_obj = Pdf(title=title, file=file)
        pdf_obj.save()
        return redirect('mcq_view')
    return render(request, 'upload_pdf.html')
