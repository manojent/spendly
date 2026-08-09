---
description: Scaffold a new Spendly page — route in app.py plus a template extending base.html
argument-hint: <page-name> [url-path]
---

Scaffold a new page for Spendly: **$ARGUMENTS**

Treat the first argument as the page name (used for the route function, template
filename, and page title) and the second, if given, as the URL path. If no path is
given, derive it as `/<page-name>`.

Follow the project's existing conventions:

1. **Route** — add it to `app.py` only, no blueprints. Place it with the other
   implemented routes, above the "Placeholder routes" section. Keep the function to one
   responsibility: render the template. Use `snake_case` for the function name.
2. **Template** — create `templates/<page-name>.html` extending `base.html`, filling the
   `title` and `content` blocks. Match the markup style of the closest existing page:
   `terms.html` for a text/legal page, `login.html` for a form page, `landing.html` for a
   marketing page.
3. **Styling** — reuse the classes and `:root` tokens already in `static/css/style.css`.
   Only add a new page-specific stylesheet under `static/css/`, pulled in via
   `{% block head %}` the way `landing.html` loads `landing.css`, if the page genuinely
   needs styles the global sheet lacks. Never use inline `<style>` tags.
4. **Links** — wire up any navigation with `url_for('<route_function>')`, never a
   hardcoded URL.

Do not implement any of the stubbed Step 3–9 routes as a side effect. When done, list the
files you touched and the URL the page is served at.
