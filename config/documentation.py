from pathlib import Path

from django.http import FileResponse, Http404, HttpResponse
from django.views.decorators.http import require_safe

ROOT = Path(__file__).resolve().parent


@require_safe
def schema(request):
    return FileResponse((ROOT / "openapi.json").open("rb"), content_type="application/json")


@require_safe
def asset(request, asset):
    types = {"swagger-ui.css": "text/css", "swagger-ui-bundle.js": "text/javascript"}
    if asset not in types:
        raise Http404
    return FileResponse((ROOT / "swagger" / asset).open("rb"), content_type=types[asset])


@require_safe
def swagger(request):
    return HttpResponse("""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>WhatBytes Healthcare API</title>
  <link rel="stylesheet" href="./swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="./swagger-ui-bundle.js"></script>
  <script>
    SwaggerUIBundle({
      url: "/api/schema/", dom_id: "#swagger-ui", validatorUrl: null,
      deepLinking: true, persistAuthorization: false
    });
  </script>
</body>
</html>""")
