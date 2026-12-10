# urls.py defines the url routing for the project app
# It maps the root path to RecipeListView, and provides CRUD, search and
# report views for Recipes, Ingredients, Users, PantryItems, RecipeIngredients,
# Ratings, and the weekly MealPlan.

from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('signup/', views.SignUpView.as_view(), name='signup'),

    path('', views.RecipeListView.as_view(), name='show_all_recipes'),
    path('recipe/<int:pk>', views.RecipeDetailView.as_view(), name='show_recipe'),
    path('recipe/create/', views.create_recipe, name='create_recipe'),
    path('recipe/<int:pk>/edit/', views.RecipeUpdateView.as_view(), name='update_recipe'),
    path('recipe/<int:pk>/delete/', views.RecipeDeleteView.as_view(), name='delete_recipe'),
    path('recipe/<int:pk>/add-ingredient/', views.RecipeIngredientCreateView.as_view(),
         name='add_recipe_ingredient'),
    path('recipe/<int:recipe_pk>/rate/', views.add_rating, name='add_rating'),
    path('recipe-ingredient/<int:pk>/delete/', views.RecipeIngredientDeleteView.as_view(),
         name='delete_recipe_ingredient'),
    path('recipes/top-rated/', views.TopRatedRecipesView.as_view(), name='top_rated_recipes'),

    path('ingredients/', views.IngredientListView.as_view(), name='show_all_ingredients'),
    path('ingredient/<int:pk>', views.IngredientDetailView.as_view(), name='show_ingredient'),
    path('ingredient/create/', views.IngredientCreateView.as_view(), name='create_ingredient'),
    path('ingredient/<int:pk>/edit/', views.IngredientUpdateView.as_view(), name='update_ingredient'),
    path('ingredient/<int:pk>/delete/', views.IngredientDeleteView.as_view(), name='delete_ingredient'),

    path('pantry/', views.pantry_list, name='pantry_list'),
    path('pantry/add/', views.add_pantry_item, name='add_pantry_item'),
    path('can-cook/', views.can_cook_report, name='can_cook_report'),

    path('account/edit/', views.ProfileUpdateView.as_view(), name='edit_profile'),

    path('pantry-item/<int:pk>/edit/', views.PantryItemUpdateView.as_view(), name='update_pantry_item'),
    path('pantry-item/<int:pk>/delete/', views.PantryItemDeleteView.as_view(), name='delete_pantry_item'),

    path('rating/<int:pk>/edit/', views.RatingUpdateView.as_view(), name='update_rating'),
    path('rating/<int:pk>/delete/', views.RatingDeleteView.as_view(), name='delete_rating'),

    path('meal-plan/', views.show_meal_plan, name='show_meal_plan'),
    path('meal-plan/add/', views.MealPlanEntryCreateView.as_view(), name='add_meal_plan_entry'),
    path('meal-plan-entry/<int:pk>/delete/', views.MealPlanEntryDeleteView.as_view(),
         name='delete_meal_plan_entry'),
    path('grocery-list/', views.grocery_list, name='grocery_list'),
]
