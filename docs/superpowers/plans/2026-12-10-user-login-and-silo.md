# User Login & Per-Account Siloing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a login/session gate to the `project` app so every page is tied to one account, and silo each account's Recipes and Pantry so no one can see or edit another account's data.

**Architecture:** Reuse the existing `project.User` model as the login identity (no `django.contrib.auth` User, which the sibling `instagram` app already uses in this same Django project — mixing them would collide). A session key (`project_user_id`) records who is logged in. A small `project/auth.py` module provides `get_current_user`, `login_user`, `logout_user`, a `login_required` decorator, and a `LoginRequiredMixin` for class-based views. Every existing view that used to take a `user_pk` from the URL or a "pick a user" dropdown switches to reading the session's current user instead, and ownership checks (`owner == current_user` / `user == current_user`) are added wherever a record is edited or deleted.

**Tech Stack:** Django 6.1, `django.contrib.auth.hashers` (`make_password`/`check_password`) for password storage only — not the rest of the `auth` app. Django's built-in session framework (already enabled). `django.test.TestCase` for tests.

**Spec:** This plan's spec is the approved conversation plan above (no separate spec file): login/signup/logout scoped to this app; built-in recipes (`owner=None`) stay visible to everyone as shared starter recipes; a user's own recipes, pantry, ratings, meal plan, and reports are visible only to that user; the Users directory is removed; existing accounts' plaintext passwords are migrated to hashed form.

## Global Constraints

- Do not touch `django.contrib.auth` session/login state — this app's login must not affect or be affected by the `instagram` app's login.
- Every page under `project/` except `/login/`, `/signup/` (and static/media) must require a logged-in session.
- Built-in recipes (`Recipe.owner is None`) remain visible to every logged-in account and are not editable or deletable through the UI by anyone.
- A user's own recipes, pantry items, ratings, meal plan, and reports are visible/editable only by that same user — enforced in the view, not just hidden in the template.
- Existing accounts' passwords are reset to the known value `"password"` (hashed) as part of the migration, rather than rehashing their current plaintext value, so they stay usable without needing to know what was typed in originally.

## Review Focus

- Visiting any gated URL directly (not just the ones with nav links) while logged out must redirect to login, not 500 or leak data — covered in Task 1's `login_required` tests and reused in every later task's "logged-out" test.
- Editing/deleting another account's Recipe, PantryItem, Rating, or MealPlanEntry by guessing its URL/pk must be refused, not silently allowed — covered in Tasks 2–4's ownership tests.
- A built-in recipe (`owner=None`) must stay visible to a logged-in user but refuse edit/delete attempts from anyone — covered in Task 2.
- Logging in to a pre-existing (migrated) account with the reset password `"password"` must work after the migration — covered manually in Task 1 (see Step 6) since Django migration execution isn't itself unit-tested here.
- Rating someone else's — or a built-in — recipe must be refused now that ratings are owner-only — covered in Task 4.

---

## File Structure

- Create `project/auth.py` — session helpers + `login_required` decorator + `LoginRequiredMixin`.
- Create `project/migrations/0004_hash_existing_passwords.py` — data migration.
- Modify `project/forms.py` — add `LoginForm`, `ProfileForm`; drop `owner` from `RecipeForm`; drop `user` from `AddRatingForm`; drop `PantrySelectForm`; drop `user` from `ShoppingForm` (make it `__init__(self, user, ...)`-scoped on `recipe`).
- Modify `project/views.py` — add `login_view`, `logout_view`, `SignUpView`, `ProfileUpdateView`; remove `UserListView`, `UserDetailView`; rewrite the user-scoping of every other view listed in Tasks 2–4.
- Modify `project/urls.py` — add `login/`, `logout/`, `signup/`, `account/edit/`; drop `users/`, `user/<pk>/`, `user/<pk>/edit/`; drop `user_pk` from pantry/meal-plan/grocery/can-cook paths.
- Modify `project/templates/project/base.html` — session-aware nav, drop the footer's "All Users" link.
- Create `project/templates/project/login.html`.
- Rename `project/templates/project/user_form.html` → `project/templates/project/signup_form.html` (signup only).
- Create `project/templates/project/profile_form.html`.
- Delete `project/templates/project/show_all_users.html`, `project/templates/project/show_user.html`.
- Modify `project/templates/project/{pantry_list,shopping_list,show_meal_plan,mealplanentry_form,grocery_list,can_cook_report,add_pantry_item,pantryitem_form,recipe_form,show_recipe,add_rating}.html` — drop user pickers / `user_pk` URL args, per Tasks 2–4.
- Modify `project/tests.py` — all new tests from Tasks 1–4.

---

### Task 1: Session login/logout/signup + password hashing

**Files:**
- Create: `project/auth.py`
- Create: `project/migrations/0004_hash_existing_passwords.py`
- Modify: `project/forms.py` (add `LoginForm`)
- Modify: `project/views.py` (add `login_view`, `logout_view`, `SignUpView`; `UserCreateView` becomes `SignUpView`)
- Modify: `project/urls.py` (add `login/`, `logout/`, `signup/`; drop `user/create/`)
- Create: `project/templates/project/login.html`
- Rename: `project/templates/project/user_form.html` → `project/templates/project/signup_form.html`
- Modify: `project/templates/project/base.html` (session-aware nav: Login/Sign Up when logged out)
- Test: `project/tests.py`

**Interfaces:**
- Produces (used by every later task):
  - `project.auth.SESSION_KEY = 'project_user_id'`
  - `project.auth.get_current_user(request) -> User | None`
  - `project.auth.login_user(request, user: User) -> None`
  - `project.auth.logout_user(request) -> None`
  - `project.auth.login_required(view_func)` — function-view decorator; redirects anonymous requests to `reverse('login')` with `?next=<path>`.
  - `project.auth.LoginRequiredMixin` — same redirect behavior for CBVs, via `dispatch()`.
  - url names: `login`, `logout`, `signup`.

- [ ] **Step 1: Write failing tests for the auth helpers and views**

```python
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.hashers import check_password, make_password
from project.models import User
from project.auth import get_current_user, SESSION_KEY

class SignUpTests(TestCase):
    def test_signup_hashes_password_and_logs_in(self):
        resp = self.client.post(reverse('signup'), {
            'first_name': 'Ada', 'last_name': 'Lovelace',
            'email': 'ada@example.com', 'password': 'hunter22',
        })
        user = User.objects.get(email='ada@example.com')
        self.assertTrue(check_password('hunter22', user.password))
        self.assertEqual(self.client.session[SESSION_KEY], user.pk)
        self.assertRedirects(resp, reverse('show_all_recipes'))

class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(
            first_name='Ada', last_name='Lovelace',
            email='ada@example.com',
            password=make_password('hunter22'),
        )

    def test_login_with_correct_password_succeeds(self):
        resp = self.client.post(reverse('login'), {'email': 'ada@example.com', 'password': 'hunter22'})
        self.assertEqual(self.client.session[SESSION_KEY], self.user.pk)
        self.assertRedirects(resp, reverse('show_all_recipes'))

    def test_login_with_wrong_password_fails(self):
        resp = self.client.post(reverse('login'), {'email': 'ada@example.com', 'password': 'nope'})
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(resp.status_code, 200)  # redisplays the form with an error

    def test_logout_clears_session(self):
        self.client.post(reverse('login'), {'email': 'ada@example.com', 'password': 'hunter22'})
        self.client.post(reverse('logout'))
        self.assertNotIn(SESSION_KEY, self.client.session)

class LoginRequiredTests(TestCase):
    def test_gated_page_redirects_when_logged_out(self):
        resp = self.client.get(reverse('show_all_recipes'))
        self.assertRedirects(resp, f"{reverse('login')}?next={reverse('show_all_recipes')}")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test project.tests.SignUpTests project.tests.LoginTests project.tests.LoginRequiredTests -v 2`
Expected: FAIL (no `login`/`signup`/`logout` urls, `project.auth` doesn't exist yet, `show_all_recipes` isn't gated yet)

- [ ] **Step 3: Implement `project/auth.py`**

`SESSION_KEY = 'project_user_id'`. `login_user` stores `user.pk` under that key; `logout_user` pops it; `get_current_user` reads the key, looks up `User.objects.filter(pk=...).first()`, returns `None` if absent or stale. `login_required` wraps a view: if `get_current_user(request)` is `None`, `redirect(f"{reverse('login')}?next={request.path}")`, else call the view. `LoginRequiredMixin.dispatch` does the same check before calling `super().dispatch(...)`.

- [ ] **Step 4: Implement `LoginForm`, `login_view`, `logout_view`, `SignUpView` in `forms.py`/`views.py`; wire `urls.py`**

`LoginForm(forms.Form)`: `email = forms.EmailField()`, `password = forms.CharField(widget=forms.PasswordInput)`. `login_view(request)`: on GET, render `login.html` with a blank `LoginForm`; on POST, validate, look up `User` by email, `check_password`, call `login_user`, redirect to `request.GET.get('next') or reverse('show_all_recipes')`; on failure re-render the form with a non-field error (so the response is `200`, not a redirect). `logout_view(request)`: `logout_user(request)`, redirect to `reverse('login')`. `SignUpView(CreateView)` (replacing `UserCreateView`): same `UserForm`/fields, but `form_valid` calls `make_password` on `form.instance.password` before saving, then `login_user(self.request, self.object)`, and `get_success_url` returns `reverse('show_all_recipes')`. Apply `login_required`/`LoginRequiredMixin` to `RecipeListView` only in this task (enough to prove the gate; the rest of the app is gated in Tasks 2–4).

- [ ] **Step 5: Add `project/migrations/0004_hash_existing_passwords.py`**

A `RunPython` data migration that loads every existing `User` and resets `password = make_password("password")` for each one — a deliberate, known placeholder for the pre-existing accounts rather than an attempt to preserve their original (plaintext) values. Reverse op is a no-op (`migrations.RunPython.noop`).

- [ ] **Step 6: Run `python manage.py migrate` and manually confirm a pre-existing account can log in with "password"**

Run: `python manage.py migrate project` then start the dev server and log in through `/project/login/` using one of the two pre-existing accounts' email with the password `password`. Expected: login succeeds and lands on the recipe list.

- [ ] **Step 7: Run the automated tests to verify they pass**

Run: `python manage.py test project.tests.SignUpTests project.tests.LoginTests project.tests.LoginRequiredTests -v 2`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add project/auth.py project/forms.py project/views.py project/urls.py project/migrations/0004_hash_existing_passwords.py project/templates/project/login.html project/templates/project/signup_form.html project/templates/project/base.html project/tests.py
git commit -m "feat: add session login/signup/logout and hash passwords"
```

---

### Task 2: Silo Recipes (and gate the Ingredient catalog)

**Files:**
- Modify: `project/forms.py` (`RecipeForm` drops `owner`)
- Modify: `project/views.py` (`RecipeListView`, `RecipeDetailView`, `RecipeCreateView`, `RecipeUpdateView`, `RecipeDeleteView`, `RecipeIngredientCreateView`, `RecipeIngredientDeleteView`, `IngredientListView`, `IngredientDetailView`, `IngredientCreateView`, `IngredientUpdateView`, `IngredientDeleteView`, `TopRatedRecipesView`)
- Modify: `project/templates/project/show_recipe.html` (hide Edit/Delete/Add-Ingredient/+Rate for recipes you don't own; show only your own rating)
- Test: `project/tests.py`

**Interfaces:**
- Consumes: `project.auth.get_current_user`, `login_required`, `LoginRequiredMixin` (Task 1).
- Produces: `RecipeListView`'s queryset rule (`Q(owner=current_user) | Q(owner__isnull=True)`) and the ownership-check pattern (`if self.object.owner_id != current_user.pk: raise PermissionDenied`) that Tasks 3–4 reuse for their own models.

- [ ] **Step 1: Write failing tests**

```python
from django.core.exceptions import PermissionDenied
from project.models import Recipe

class RecipeSiloTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create(first_name='Alice', last_name='A', email='a@x.com', password=make_password('pw'))
        self.bob = User.objects.create(first_name='Bob', last_name='B', email='b@x.com', password=make_password('pw'))
        self.alice_recipe = Recipe.objects.create(owner=self.alice, title="Alice's Soup")
        self.builtin_recipe = Recipe.objects.create(owner=None, title='Starter Pancakes')
        self.client.post(reverse('login'), {'email': 'b@x.com', 'password': 'pw'})

    def test_list_excludes_other_users_recipes(self):
        resp = self.client.get(reverse('show_all_recipes'))
        self.assertNotContains(resp, "Alice's Soup")
        self.assertContains(resp, 'Starter Pancakes')

    def test_detail_404s_for_other_users_recipe(self):
        resp = self.client.get(reverse('show_recipe', args=[self.alice_recipe.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_create_recipe_auto_owns_it_to_current_user(self):
        self.client.post(reverse('create_recipe'), {'title': 'Bob Stew', 'servings': 1})
        self.assertEqual(Recipe.objects.get(title='Bob Stew').owner, self.bob)

    def test_cannot_delete_another_users_recipe(self):
        resp = self.client.post(reverse('delete_recipe', args=[self.alice_recipe.pk]))
        self.assertEqual(resp.status_code, 404)
        self.assertTrue(Recipe.objects.filter(pk=self.alice_recipe.pk).exists())

    def test_cannot_delete_builtin_recipe(self):
        resp = self.client.post(reverse('delete_recipe', args=[self.builtin_recipe.pk]))
        self.assertEqual(resp.status_code, 404)
        self.assertTrue(Recipe.objects.filter(pk=self.builtin_recipe.pk).exists())
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test project.tests.RecipeSiloTests -v 2`
Expected: FAIL (no scoping/ownership checks yet)

- [ ] **Step 3: Implement the scoping/ownership checks**

`RecipeListView.get_queryset`: `Recipe.objects.filter(Q(owner=current_user) | Q(owner__isnull=True)).order_by('-date_created')`, class wrapped in `LoginRequiredMixin`. `RecipeDetailView.get_queryset`: same filter (so an out-of-scope pk 404s via `get_object_or_404` semantics built into `DetailView`); `get_context_data` filters ratings to `self.object.get_ratings().filter(user=current_user)`. `RecipeCreateView.form_valid`: `form.instance.owner = current_user` before `super().form_valid(form)`. `RecipeUpdateView`/`RecipeDeleteView`/`RecipeIngredientCreateView`/`RecipeIngredientDeleteView`: override `get_queryset` (or check in `dispatch`) so a recipe/ingredient-row whose `recipe.owner_id != current_user.pk` raises `Http404` — reuse the same filtered queryset as `RecipeDetailView` rather than a bare `PermissionDenied`, so probing someone else's pk looks identical to it not existing. `IngredientListView`/`IngredientDetailView`/`IngredientCreateView`/`IngredientUpdateView`/`IngredientDeleteView`: add `LoginRequiredMixin` only (no ownership scoping — shared catalog). `TopRatedRecipesView`: add the same owner filter as `RecipeListView` before the existing `Avg`/`Count` annotation.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python manage.py test project.tests.RecipeSiloTests -v 2`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add project/forms.py project/views.py project/templates/project/show_recipe.html project/tests.py
git commit -m "feat: silo recipes per account, gate ingredient catalog behind login"
```

---

### Task 3: Silo Pantry, Shopping, Meal Plan, Grocery List, Can-Cook Report

**Files:**
- Modify: `project/forms.py` (`ShoppingForm` drops `user`, takes `user` in `__init__` to scope `recipe`'s queryset; delete `PantrySelectForm`)
- Modify: `project/views.py` (`pantry_list`, `add_pantry_item`, `PantryItemUpdateView`, `PantryItemDeleteView`, `shopping_list`, `show_meal_plan`, `MealPlanEntryCreateView`, `MealPlanEntryDeleteView`, `grocery_list`, `can_cook_report`)
- Modify: `project/urls.py` (drop `user_pk` from the pantry/meal-plan/grocery/can-cook paths)
- Modify: `project/templates/project/{pantry_list,shopping_list,show_meal_plan,mealplanentry_form,grocery_list,can_cook_report,add_pantry_item,pantryitem_form}.html`
- Test: `project/tests.py`

**Interfaces:**
- Consumes: `project.auth.get_current_user`, `login_required`, `LoginRequiredMixin` (Task 1); the recipe-scoping queryset pattern from Task 2 (for `ShoppingForm`'s recipe choices).
- Produces: nothing further tasks depend on (Task 4 is independent of this one).

- [ ] **Step 1: Write failing tests**

```python
from project.models import PantryItem, Ingredient

class PantrySiloTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create(first_name='Alice', last_name='A', email='a@x.com', password=make_password('pw'))
        self.bob = User.objects.create(first_name='Bob', last_name='B', email='b@x.com', password=make_password('pw'))
        self.flour = Ingredient.objects.create(name='Flour')
        self.alice_item = PantryItem.objects.create(user=self.alice, ingredient=self.flour, quantity=2)
        self.client.post(reverse('login'), {'email': 'b@x.com', 'password': 'pw'})

    def test_pantry_list_shows_only_current_users_items(self):
        resp = self.client.get(reverse('pantry_list'))
        self.assertNotContains(resp, 'Flour')

    def test_cannot_edit_another_users_pantry_item(self):
        resp = self.client.post(reverse('update_pantry_item', args=[self.alice_item.pk]), {'ingredient': self.flour.pk, 'quantity': 99})
        self.assertEqual(resp.status_code, 404)
        self.alice_item.refresh_from_db()
        self.assertEqual(self.alice_item.quantity, 2)

    def test_meal_plan_and_grocery_list_use_session_user_without_url_param(self):
        self.assertEqual(self.client.get(reverse('show_meal_plan')).status_code, 200)
        self.assertEqual(self.client.get(reverse('grocery_list')).status_code, 200)
        self.assertEqual(self.client.get(reverse('can_cook_report')).status_code, 200)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test project.tests.PantrySiloTests -v 2`
Expected: FAIL (urls still require `user_pk`; no ownership check yet)

- [ ] **Step 3: Implement the scoping/ownership checks and URL/template changes**

`pantry_list`: drop `PantrySelectForm`/the GET form entirely; `login_required`; always `pantry_items = current_user.get_pantry_items()`. `add_pantry_item(request)`: drop `user_pk`, `login_required`, `app_user = current_user`. `PantryItemUpdateView`/`PantryItemDeleteView`: add `get_queryset` filtered to `PantryItem.objects.filter(user=current_user)` (404s on someone else's pk, same pattern as Task 2). `ShoppingForm.__init__(self, user, *args, **kwargs)`: `self.fields['recipe'].queryset = Recipe.objects.filter(Q(owner=user) | Q(owner__isnull=True))`. `shopping_list`: `login_required`, build `ShoppingForm(current_user, request.GET or None)`, use `current_user`'s pantry. `show_meal_plan`, `MealPlanEntryCreateView`, `MealPlanEntryDeleteView`, `grocery_list`, `can_cook_report`: drop `user_pk`, `login_required`, use `current_user` throughout; `MealPlanEntryDeleteView` adds the same ownership-filtered `get_queryset` pattern. Update `urls.py` paths to drop `<int:user_pk>/`. Update each listed template to drop the now-gone user-picker form and any `{% url ... app_user.pk %}`/`?user=...` argument.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python manage.py test project.tests.PantrySiloTests -v 2`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add project/forms.py project/views.py project/urls.py project/templates/project/pantry_list.html project/templates/project/shopping_list.html project/templates/project/show_meal_plan.html project/templates/project/mealplanentry_form.html project/templates/project/grocery_list.html project/templates/project/can_cook_report.html project/templates/project/add_pantry_item.html project/templates/project/pantryitem_form.html project/tests.py
git commit -m "feat: silo pantry/meal-plan/grocery/can-cook to the session user"
```

---

### Task 4: Silo Ratings, remove the Users directory, add Profile editing, finish the nav

**Files:**
- Modify: `project/forms.py` (`AddRatingForm` drops `user`; add `ProfileForm`)
- Modify: `project/views.py` (`add_rating`, `RatingUpdateView`, `RatingDeleteView`; remove `UserListView`, `UserDetailView`; add `ProfileUpdateView`)
- Modify: `project/urls.py` (drop `users/`, `user/<pk>/`, `user/<pk>/edit/`; add `account/edit/`)
- Delete: `project/templates/project/show_all_users.html`, `project/templates/project/show_user.html`
- Create: `project/templates/project/profile_form.html`
- Modify: `project/templates/project/{add_rating,rating_form,base}.html`
- Test: `project/tests.py`

**Interfaces:**
- Consumes: `project.auth.get_current_user`, `login_required`, `LoginRequiredMixin` (Task 1); the "own recipe" queryset pattern (Task 2) to gate who may rate a recipe.
- Produces: nothing further tasks depend on — this is the last task.

- [ ] **Step 1: Write failing tests**

```python
from project.models import Rating

class RatingSiloAndCleanupTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create(first_name='Alice', last_name='A', email='a@x.com', password=make_password('pw'))
        self.bob = User.objects.create(first_name='Bob', last_name='B', email='b@x.com', password=make_password('pw'))
        self.alice_recipe = Recipe.objects.create(owner=self.alice, title="Alice's Soup")
        self.bob_recipe = Recipe.objects.create(owner=self.bob, title="Bob's Stew")

    def test_cannot_rate_another_users_recipe(self):
        self.client.post(reverse('login'), {'email': 'b@x.com', 'password': 'pw'})
        resp = self.client.post(reverse('add_rating', args=[self.alice_recipe.pk]), {'score': 5, 'review': 'great'})
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(Rating.objects.filter(recipe=self.alice_recipe).exists())

    def test_rating_own_recipe_attributes_to_session_user(self):
        self.client.post(reverse('login'), {'email': 'b@x.com', 'password': 'pw'})
        self.client.post(reverse('add_rating', args=[self.bob_recipe.pk]), {'score': 4, 'review': 'good'})
        rating = Rating.objects.get(recipe=self.bob_recipe)
        self.assertEqual(rating.user, self.bob)

    def test_users_directory_is_gone(self):
        self.client.post(reverse('login'), {'email': 'b@x.com', 'password': 'pw'})
        self.assertEqual(self.client.get('/project/users/').status_code, 404)
        self.assertEqual(self.client.get(f'/project/user/{self.alice.pk}/').status_code, 404)

    def test_profile_edit_updates_only_session_user(self):
        self.client.post(reverse('login'), {'email': 'b@x.com', 'password': 'pw'})
        self.client.post(reverse('edit_profile'), {'first_name': 'Robert', 'last_name': 'B', 'email': 'b@x.com'})
        self.bob.refresh_from_db()
        self.assertEqual(self.bob.first_name, 'Robert')
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.first_name, 'Alice')
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test project.tests.RatingSiloAndCleanupTests -v 2`
Expected: FAIL (`add_rating` still takes a `user` field; `/project/users/` still resolves; `edit_profile` doesn't exist)

- [ ] **Step 3: Implement ratings siloing, directory removal, and profile editing**

`AddRatingForm`: drop the `user` field (keeps `score`, `review`). `add_rating(request, recipe_pk)`: `login_required`; `recipe = get_object_or_404(Recipe, pk=recipe_pk, owner=current_user)` (so rating someone else's or a built-in recipe 404s); `Rating.objects.update_or_create(user=current_user, recipe=recipe, defaults=...)`. `RatingUpdateView`/`RatingDeleteView`: add `get_queryset` filtered to `Rating.objects.filter(user=current_user)`. Delete `UserListView`, `UserDetailView` from `views.py` and their two templates; remove the `users/`, `user/<int:pk>/`, `user/<int:pk>/edit/` paths from `urls.py`. Add `ProfileForm(forms.ModelForm)` with `fields = ['first_name', 'last_name', 'email']`. Add `ProfileUpdateView(LoginRequiredMixin, UpdateView)` with `form_class = ProfileForm`, `template_name = 'project/profile_form.html'`, `get_object(self, queryset=None)` returning `get_current_user(self.request)`, `get_success_url` returning `reverse('show_all_recipes')`; wire it at `account/edit/` as `edit_profile`. Update `base.html`'s nav to show `My Account` (→ `edit_profile`) and `Log Out` (→ `logout`) when logged in, `Log In`/`Sign Up` when not; drop the footer's "All Users" link.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python manage.py test project.tests.RatingSiloAndCleanupTests -v 2`
Expected: PASS

- [ ] **Step 5: Run the full test suite**

Run: `python manage.py test project -v 2`
Expected: PASS (all tests from Tasks 1–4)

- [ ] **Step 6: Commit**

```bash
git add project/forms.py project/views.py project/urls.py project/templates/project/profile_form.html project/templates/project/add_rating.html project/templates/project/rating_form.html project/templates/project/base.html project/tests.py
git rm project/templates/project/show_all_users.html project/templates/project/show_user.html
git commit -m "feat: silo ratings, remove the users directory, add profile editing"
```
