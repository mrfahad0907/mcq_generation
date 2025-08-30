from django.db import models
from .helper import process_pdf
import os

class Pdf(models.Model):
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='pdfs/')

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        super().save(*args, **kwargs)

        # Now print the file information
        file_path = self.file.path
        file_name = os.path.basename(self.file.name)
        process_pdf(file_path)
        print(f"PDF saved successfully!")
        print(f"File path: {file_path}")
        print(f"File name: {file_name}")
