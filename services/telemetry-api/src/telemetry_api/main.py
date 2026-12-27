"""Point d'entrée serveur HTTP local / Cloud Run."""

from __future__ import annotations

from wsgiref.simple_server import make_server

from telemetry_api.app import create_app
from telemetry_api.config import Settings
from telemetry_api.logging_utils import format_cloud_log


def main() -> None:
    settings = Settings.from_env()
    app = create_app(settings)
    print(
        format_cloud_log(
            severity="INFO",
            message=f"Démarrage {settings.service_name} sur 0.0.0.0:{settings.port} (env={settings.app_env})",
            component=settings.service_name,
        ),
        flush=True,
    )
    with make_server("0.0.0.0", settings.port, app) as httpd:
        httpd.serve_forever()


if __name__ == "__main__":
    main()
