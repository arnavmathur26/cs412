# urls.py defines the url routing for the project app
# It maps the root path to RecipeListView, and provides detail views
# for individual Recipes and Ingredients.

from django.urls import path
from . import views

urlpatterns = [
    path('', views.RecipeListView.as_view(), name='show_all_recipes'),
    path('recipe/<int:pk>', views.RecipeDetailView.as_view(), name='show_recipe'),
    path('ingredients/', views.IngredientListView.as_view(), name='show_all_ingredients'),
    path('ingredient/<int:pk>', views.IngredientDetailView.as_view(), name='show_ingredient'),
]
