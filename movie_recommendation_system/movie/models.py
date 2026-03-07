from django.db import models
from django.contrib.auth.models import User

class Tag(models.Model):
    name = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name

class Movie(models.Model):
    rank = models.IntegerField()
    title = models.CharField(max_length=255)
    imdb_rating = models.FloatField()
    votes = models.CharField(max_length=50)
    poster_url = models.URLField(max_length=500)
    video_url = models.URLField(max_length=500)
    meta_score = models.FloatField(null=True, blank=True)
    tags = models.ManyToManyField(Tag, related_name='movies')
    director = models.CharField(max_length=255)
    description = models.TextField()
    writers = models.TextField()
    stars = models.TextField()
    summary = models.TextField()
    worldwide_gross = models.CharField(max_length=50, null=True, blank=True)
    
    def __str__(self):
        return self.title

class UserRating(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    rating = models.FloatField()
    
    class Meta:
        unique_together = ('user', 'movie')
    
    def __str__(self):
        return f"{self.user.username} - {self.movie.title}: {self.rating}"
