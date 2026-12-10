from django.db import models
from django.urls import reverse

# Create your models here.


class User(models.Model):
    '''Encapsulate the idea of an account holder in the pantry/recipe app.'''

    first_name = models.TextField(blank=False)
    last_name = models.TextField(blank=False)
    email = models.TextField(blank=False)
    password = models.TextField(blank=False)
    date_joined = models.DateField(auto_now_add=True)

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_pantry_items(self):
        '''Return all PantryItems belonging to this User.'''
        return PantryItem.objects.filter(user=self)

    def get_recipes(self):
        '''Return all Recipes owned by this User.'''
        return Recipe.objects.filter(owner=self)


class Ingredient(models.Model):
    '''A single ingredient that can appear in a pantry or a recipe.'''

    name = models.TextField(blank=False)
    category = models.TextField(blank=True, default='')
    is_staple = models.BooleanField(default=False)
    default_unit = models.TextField(blank=True, default='')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('show_ingredient', kwargs={'pk': self.pk})


class PantryItem(models.Model):
    '''An Ingredient and quantity that a User currently has on hand.'''

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    quantity = models.FloatField(default=0)
    unit = models.TextField(blank=True, default='')
    expiration_date = models.DateField(blank=True, null=True)
    date_added = models.DateField(auto_now_add=True)

    def __str__(self):
        return f'{self.user}: {self.quantity} {self.unit} {self.ingredient}'


class Recipe(models.Model):
    '''A recipe, either owned by a User or built-in to the site.'''

    owner = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    title = models.TextField(blank=False)
    description = models.TextField(blank=True, default='')
    instructions = models.TextField(blank=True, default='')
    prep_time_minutes = models.IntegerField(default=0)
    cook_time_minutes = models.IntegerField(default=0)
    servings = models.IntegerField(default=1)
    image = models.ImageField(blank=True)
    is_public = models.BooleanField(default=True)
    date_created = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('show_recipe', kwargs={'pk': self.pk})

    def get_ingredients(self):
        '''Return all RecipeIngredients used by this Recipe.'''
        return RecipeIngredient.objects.filter(recipe=self)

    def get_ratings(self):
        '''Return all Ratings left on this Recipe.'''
        return Rating.objects.filter(recipe=self)

    def get_average_score(self):
        '''Return the average rating score for this Recipe, or None if unrated.'''
        ratings = self.get_ratings()
        if not ratings:
            return None
        return sum(r.score for r in ratings) / len(ratings)


class RecipeIngredient(models.Model):
    '''The quantity of a particular Ingredient required by a Recipe.'''

    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    quantity = models.FloatField(default=0)
    unit = models.TextField(blank=True, default='')
    is_optional = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.quantity} {self.unit} {self.ingredient} ({self.recipe})'


class Rating(models.Model):
    '''A User's rating and review of a Recipe.'''

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    score = models.IntegerField(default=5)
    review = models.TextField(blank=True, default='')
    date_rated = models.DateField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} rated {self.recipe}: {self.score}/5'
