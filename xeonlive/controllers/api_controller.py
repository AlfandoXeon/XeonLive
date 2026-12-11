from __future__ import annotations

import mimetypes
from typing import Any

from flask import Blueprint, Response, jsonify, request, send_file

from xeonlive.config import AppConfig
from xeonlive.models import (
    ActivityLogger,
    FileAlreadyExistsError,
    FileStorageRepository,
    NetworkInfoProvider,
    StorageError,
    format_bytes,
)


class ApiController:
    """MVC Controller exposing JSON and media endpoints for browsing, streaming, and uploading."""

    def __init__(
        self,
        config: AppConfig,
        repository: FileStorageRepository,
        network_provider: NetworkInfoProvider,
        activity_logger: ActivityLogger | None = None,
    ) -> None:
        self._config = config
        self._repository = repository
        self._network_provider = network_provider
        self._activity_logger = activity_logger

    def create_blueprint(self) -> Blueprint:
        bp = Blueprint("api", __name__, url_prefix="/api")
        bp.add_url_rule("/info", view_func=self.server_info, methods=["GET"])
        bp.add_url_rule("/files", view_func=self.list_files, methods=["GET"])
        bp.add_url_rule("/upload", view_func=self.upload_files, methods=["POST"])
        bp.add_url_rule("/preview/<workspace>/<path:relative_path>", view_func=self.preview_file, methods=["GET"])
        bp.add_url_rule("/download/<workspace>/<path:relative_path>", view_func=self.download_file, methods=["GET"])
        return bp

    def _record_activity(
        self,
        *,
        event: str,
        detail: str,
        filename: str = "",
        status_code: int = 200,
    ) -> None:
        if self._activity_logger is None:
            return
        self._activity_logger.log(
            event=event,
            client_ip=request.remote_addr or "unknown",
            method=request.method,
            path=request.path,
            detail=detail,
            filename=filename,
            status_code=status_code,
            user_agent=request.headers.get("User-Agent", ""),
        )

    def server_info(self) -> Response:
        endpoints = self._network_provider.get_endpoints(self._config.port)
        return jsonify(
            {
                "app_name": self._config.app_name,
                "port": self._config.port,
                "share_path": str(self._config.share_path),
                "upload_private": True,
                "max_upload_mb": self._config.max_upload_mb,
                "endpoints": [
                    {"ip": ep.ip, "url": ep.url, "is_primary": ep.is_primary}
                    for ep in endpoints
                ],
            }
        )

    def list_files(self) -> tuple[Response, int] | Response:
        workspace = request.args.get("workspace", "share").strip().lower()
        if workspace != "share":
            self._record_activity(
                event="blocked",
                detail=f"Percobaan melihat isi workspace privat '{workspace}' ditolak",
                status_code=403,
            )
            return jsonify({"error": "Isi folder upload bersifat privat dan tidak dapat ditampilkan."}), 403

        rel_path = request.args.get("path", "")
        query = request.args.get("q", "")
        sort_by = request.args.get("sort", "name").strip().lower()
        order = request.args.get("order", "asc").strip().lower()

        if sort_by not in {"name", "size", "modified", "type"}:
            sort_by = "name"
        if order not in {"asc", "desc"}:
            order = "asc"

        try:
            listing = self._repository.list_directory(
                workspace,
                rel_path,
                query=query,
                sort_by=sort_by,
                order=order,
            )
        except StorageError as exc:
            if exc.status_code == 403:
                self._record_activity(
                    event="blocked",
                    detail=f"Akses path ilegal ditolak: '{rel_path}'",
                    status_code=403,
                )
            return jsonify({"error": str(exc)}), exc.status_code

        folder_label = f"/{listing.current_path}" if listing.current_path else "/"
        search_suffix = f" (cari: '{query}')" if query.strip() else ""
        self._record_activity(
            event="browse",
            detail=f"Membuka folder {folder_label}{search_suffix}",
            status_code=200,
        )

        payload = listing.to_dict()
        payload["summary"]["formatted_total_size"] = format_bytes(listing.total_size_bytes)
        return jsonify(payload)

    def upload_files(self) -> tuple[Response, int]:
        files = request.files.getlist("files")
        if not files:
            single = request.files.get("file")
            if single is not None:
                files = [single]

        valid_files = [f for f in files if f and f.filename]
        if not valid_files:
            return jsonify({"error": "Pilih minimal satu file untuk diunggah."}), 400

        workspace = request.form.get("workspace", "upload").strip().lower()
        if workspace != "upload":
            self._record_activity(
                event="blocked",
                detail=f"Percobaan upload ke workspace '{workspace}' ditolak",
                status_code=403,
            )
            return jsonify({"error": "Upload hanya diizinkan ke folder upload default."}), 403

        conflict_action = request.form.get("conflict_action", "reject").strip().lower()
        if conflict_action not in {"reject", "rename"}:
            return jsonify({"error": "Opsi penanganan nama file tidak valid."}), 400

        custom_names = request.form.getlist("custom_names")
        resolved_items: list[tuple[int, Any, str]] = []
        for idx, file_storage in enumerate(valid_files):
            chosen_name = custom_names[idx].strip() if idx < len(custom_names) and custom_names[idx].strip() else file_storage.filename
            resolved_items.append((idx, file_storage, str(chosen_name)))

        if conflict_action == "reject":
            conflicts: list[dict[str, Any]] = []
            seen_names: set[str] = set()
            for idx, _file_storage, chosen_name in resolved_items:
                try:
                    exists, safe_name, suggested_name = self._repository.check_upload_conflict(
                        chosen_name,
                        workspace="upload",
                    )
                except StorageError as exc:
                    return jsonify({"error": str(exc)}), exc.status_code

                lower_name = safe_name.lower()
                if exists:
                    conflicts.append(
                        {
                            "index": idx,
                            "filename": safe_name,
                            "suggested_name": suggested_name,
                            "reason": "exists",
                        }
                    )
                elif lower_name in seen_names:
                    conflicts.append(
                        {
                            "index": idx,
                            "filename": safe_name,
                            "suggested_name": suggested_name,
                            "reason": "duplicate_in_batch",
                        }
                    )
                seen_names.add(lower_name)

            if conflicts:
                conflict_list = ", ".join(item["filename"] for item in conflicts)
                self._record_activity(
                    event="upload_conflict",
                    detail=f"Upload ditolak karena nama file sudah ada: {conflict_list}",
                    filename=conflicts[0]["filename"],
                    status_code=409,
                )
                return (
                    jsonify(
                        {
                            "error": f"File sudah ada di folder tujuan: {conflict_list}. Silakan ganti nama file atau pilih ganti nama otomatis.",
                            "code": "FILE_EXISTS",
                            "conflicts": conflicts,
                        }
                    ),
                    409,
                )

        uploaded: list[dict[str, Any]] = []
        failed: list[dict[str, str]] = []

        for _idx, file_storage, chosen_name in resolved_items:
            try:
                saved = self._repository.save_upload(
                    file_storage,
                    workspace="upload",
                    on_conflict=conflict_action,
                    custom_name=chosen_name,
                )
                uploaded.append(saved.to_dict())
                self._record_activity(
                    event="upload",
                    detail=f"Mengunggah file: {saved.name} ({saved.formatted_size})",
                    filename=saved.name,
                    status_code=201,
                )
            except FileAlreadyExistsError as exc:
                self._record_activity(
                    event="upload_conflict",
                    detail=f"Upload ditolak karena nama file sudah ada: {exc.filename}",
                    filename=exc.filename,
                    status_code=409,
                )
                return (
                    jsonify(
                        {
                            "error": str(exc),
                            "code": "FILE_EXISTS",
                            "conflicts": [
                                {
                                    "filename": exc.filename,
                                    "suggested_name": exc.suggested_name,
                                    "reason": "exists",
                                }
                            ],
                        }
                    ),
                    409,
                )
            except StorageError as exc:
                failed.append({"filename": chosen_name, "error": str(exc)})
            except OSError as exc:
                failed.append({"filename": chosen_name, "error": f"Gagal menyimpan file: {exc.strerror or exc}"})

        if not uploaded and failed:
            return jsonify({"error": failed[0]["error"], "failed": failed}), 400

        return (
            jsonify(
                {
                    "message": f"{len(uploaded)} file berhasil diunggah.",
                    "uploaded": uploaded,
                    "failed": failed,
                }
            ),
            201,
        )

    def preview_file(self, workspace: str, relative_path: str) -> Response | tuple[Response, int]:
        ws = workspace.strip().lower()
        if ws != "share":
            self._record_activity(
                event="blocked",
                detail=f"Percobaan pratinjau file privat '{relative_path}' ditolak",
                filename=relative_path,
                status_code=403,
            )
            return jsonify({"error": "Akses pratinjau ke folder upload tidak diizinkan."}), 403

        try:
            target = self._repository.resolve_file(ws, relative_path)
        except StorageError as exc:
            if exc.status_code == 403:
                self._record_activity(
                    event="blocked",
                    detail=f"Pratinjau path ilegal ditolak: '{relative_path}'",
                    status_code=403,
                )
            return jsonify({"error": str(exc)}), exc.status_code

        # Log only initial media request (avoid spamming log.json on every video seek chunk).
        range_header = request.headers.get("Range", "")
        if not range_header or range_header.startswith("bytes=0-"):
            self._record_activity(
                event="preview",
                detail=f"Melihat/memutar file: {target.name}",
                filename=target.name,
                status_code=200,
            )

        mime_type, _ = mimetypes.guess_type(target.name)
        return send_file(
            target,
            mimetype=mime_type or "application/octet-stream",
            as_attachment=False,
            conditional=True,
        )

    def download_file(self, workspace: str, relative_path: str) -> Response | tuple[Response, int]:
        ws = workspace.strip().lower()
        if ws != "share":
            self._record_activity(
                event="blocked",
                detail=f"Percobaan unduh file privat '{relative_path}' ditolak",
                filename=relative_path,
                status_code=403,
            )
            return jsonify({"error": "Akses unduh ke folder upload tidak diizinkan."}), 403

        try:
            target = self._repository.resolve_file(ws, relative_path)
        except StorageError as exc:
            if exc.status_code == 403:
                self._record_activity(
                    event="blocked",
                    detail=f"Unduh path ilegal ditolak: '{relative_path}'",
                    status_code=403,
                )
            return jsonify({"error": str(exc)}), exc.status_code

        self._record_activity(
            event="download",
            detail=f"Mengunduh file: {target.name}",
            filename=target.name,
            status_code=200,
        )

        return send_file(
            target,
            as_attachment=True,
            download_name=target.name,
            conditional=True,
        )
