from __future__ import annotations

from flask import Blueprint, Response, render_template, request

from xeonlive.config import AppConfig
from xeonlive.models import ActivityLogger, NetworkInfoProvider


class WebController:
    """MVC Controller responsible for rendering HTML views."""

    def __init__(
        self,
        config: AppConfig,
        network_provider: NetworkInfoProvider,
        activity_logger: ActivityLogger | None = None,
    ) -> None:
        self._config = config
        self._network_provider = network_provider
        self._activity_logger = activity_logger

    def create_blueprint(self) -> Blueprint:
        bp = Blueprint("web", __name__)
        bp.add_url_rule("/", view_func=self.index, methods=["GET"])
        return bp

    def index(self) -> str | Response:
        if self._activity_logger is not None:
            self._activity_logger.log(
                event="access",
                client_ip=request.remote_addr or "unknown",
                method=request.method,
                path=request.path,
                detail="Membuka halaman utama XeonLive",
                status_code=200,
                user_agent=request.headers.get("User-Agent", ""),
            )

        endpoints = self._network_provider.get_endpoints(self._config.port)
        primary_url = next((ep.url for ep in endpoints if ep.is_primary), f"http://127.0.0.1:{self._config.port}")
        return render_template(
            "index.html",
            app_name=self._config.app_name,
            share_path=str(self._config.share_path),
            max_upload_mb=self._config.max_upload_mb,
            primary_url=primary_url,
            endpoints=[{"ip": ep.ip, "url": ep.url, "is_primary": ep.is_primary} for ep in endpoints],
        )
