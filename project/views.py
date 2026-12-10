from django.views.generic import ListView, DetailView
from .models import Ingredient, Recipe

# Create your views here.


class RecipeListView(ListView):
    '''Show all public Recipes.'''

    model = Recipe
    template_name = 'project/show_all_recipes.html'
    context_object_name = 'recipes'

    def get_queryset(self):
        return Recipe.objects.filter(is_public=True).order_by('-date_created')


class RecipeDetailView(DetailView):
    '''Show a single Recipe, its ingredients, and its ratings.'''

    model = Recipe
    template_name = 'project/show_recipe.html'
    context_object_name = 'recipe'


class IngredientListView(ListView):
    '''Show all Ingredients.'''

    model = Ingredient
    template_name = 'project/show_all_ingredients.html'
    context_object_name = 'ingredients'

    def get_queryset(self):
        return Ingredient.objects.order_by('category', 'name')


class IngredientDetailView(DetailView):
    '''Show a single Ingredient and the Recipes that use it.'''

    model = Ingredient
    template_name = 'project/show_ingredient.html'
    context_object_name = 'ingredient'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recipe_ingredients'] = self.object.recipeingredient_set.select_related('recipe')
        return context
