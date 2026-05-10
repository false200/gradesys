from django.db import models

from .constants import GRACE_MARKS_MULTIPLIER


class Paper(models.Model):
    CATEGORY_CHOICES = [('Conference', 'Conference'), ('Journal', 'Journal')]
    STATUS_CHOICES = [('Accepted', 'Accepted'), ('Presented', 'Presented'), ('Published', 'Published')]

    title = models.CharField(max_length=255)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    publication_name = models.CharField(max_length=255)
    pub_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    scopus_proof = models.CharField(max_length=255) # link or filename
    semester = models.CharField(max_length=20)

    class Meta:
        unique_together = ('title', 'publication_name') # Rule 4: No reuse

    def __str__(self):
        return self.title

class Author(models.Model):
    TYPE_CHOICES = [('Student', 'Student'), ('Faculty', 'Faculty'), ('External', 'External')]
    
    paper = models.ForeignKey(Paper, related_name='authors', on_delete=models.CASCADE)
    name = models.CharField(max_length=100) 
    category = models.CharField(max_length=20, choices=TYPE_CHOICES)
    branch = models.CharField(max_length=50)
    student_id = models.CharField(max_length=50, blank=True, null=True)
    contribution_pct = models.IntegerField(default=0) # Rule 3

    @property
    def grace_marks(self):
        """Rule 5: marks = (contribution %) × 10 / 100 — only student rows carry grace marks."""
        return (self.contribution_pct * GRACE_MARKS_MULTIPLIER) / 100

    def __str__(self):
        return f"{self.name} ({self.category})"
