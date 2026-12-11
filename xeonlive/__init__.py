from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

from xeonlive.config import AppConfig
from xeonlive.controllers import ApiController, WebController
from xeonlive.models import ActivityLogger, FileStorageRepository, NetworkInfoProvider
from xeonlive.paths import get_resource_path


class XeonLiveApp:
    """Application assembler wiring config, models, controllers, and views."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.repository = FileStorageRepository(
            roots={
                "share": config.share_path,
                "upload": config.upload_path,
            },
            show_hidden=config.show_hidden_files,
        )
        self.network_provider = NetworkInfoProvider()
        self.activity_logger = ActivityLogger(
            config.log_file,
            max_entries=config.max_log_entries,
        )
        self.flask_app = self._build_flask_app()

    def _build_flask_app(self) -> Flask:
        app = Flask(
            __name__,
            template_folder=str(get_resource_path("xeonlive", "views")),
            static_folder=str(get_resource_path("xeonlive", "static")),
        )
        app.config["XEONLIVE_CONFIG"] = self.config
        if self.config.max_content_length is not None:
            app.config["MAX_CONTENT_LENGTH"] = self.config.max_content_length

        web_controller = WebController(self.config, self.network_provider, self.activity_logger)
        api_controller = ApiController(
            self.config,
            self.repository,
            self.network_provider,
            self.activity_logger,
        )

        app.register_blueprint(web_controller.create_blueprint())
        app.register_blueprint(api_controller.create_blueprint())
        self._register_error_handlers(app)
        return app

    def _register_error_handlers(self, app: Flask) -> None:
        @app.errorhandler(RequestEntityTooLarge)
        def handle_too_large(_error: RequestEntityTooLarge):
            return (
                jsonify(
                    {
                        "error": f"Ukuran file melebihi batas maksimum {self.config.max_upload_mb} MB."
                    }
                ),
                413,
            )

    def run(self, *, debug: bool = False) -> None:
        endpoints = self.network_provider.get_endpoints(self.config.port)
        print(f"\n  {self.config.app_name} berjalan di jaringan lokal:")
        for ep in endpoints:
            tag = " (LAN Utama)" if ep.is_primary else ""
            print(f"    -> {ep.url}{tag}")
        print(f"  Folder Share  : {self.config.share_path}")
        print(f"  Folder Upload : {self.config.upload_path}")
        print("  Tekan Ctrl+C untuk menghentikan server.\n")

        self.flask_app.run(
            host=self.config.host,
            port=self.config.port,
            debug=debug,
            threaded=True,
        )


def create_app(config_path: Path | str | None = None) -> Flask:
    config = AppConfig.from_file(config_path)
    return XeonLiveApp(config).flask_app
