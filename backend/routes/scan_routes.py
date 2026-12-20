import io
import zipfile

from flask import Blueprint, current_app, g, request

from ..models import database
from ..schemas.scan_schema import validate_new_scan
from ..security.auth import login_required
from ..services import scan_service
from ..utils.responses import fail, ok
from .helpers import require_scan

bp = Blueprint("scans", __name__, url_prefix="/api/scans")


def _read_zip_upload():
    """Return (bytes, filename, error)."""
    file = request.files.get("file")
    if file is None or not file.filename:
        return None, None, "Choose a ZIP file."
    limit = current_app.config["MAX_UPLOAD_MB"] * 1024 * 1024
    data = file.read(limit + 1)
    if len(data) > limit:
        return None, None, f"The file is bigger than {current_app.config['MAX_UPLOAD_MB']} MB."
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return None, None, "That file is not a valid ZIP."
    name = file.filename.replace("\\", "/").split("/")[-1][:80]
    return data, name, None


@bp.post("")
@login_required
def create():
    clean, error = validate_new_scan(request.get_json(silent=True) or {}, current_app.config)
    if error:
        return fail(error)
    scan_id = scan_service.start_scan(current_app.config, database.get_db(), g.user_id, **clean)
    return ok(scan_id=scan_id), 201


@bp.post("/upload")
@login_required
def upload():
    data, name, error = _read_zip_upload()
    if error:
        return fail(error)
    scan_id = scan_service.start_scan(current_app.config, database.get_db(), g.user_id, "upload", name, name, upload=data)
    return ok(scan_id=scan_id), 201


@bp.get("/<int:scan_id>")
@login_required
def detail(scan_id):
    scan = require_scan(scan_id)
    return ok(scan=scan_service.details(database.get_db(), scan))


@bp.post("/<int:scan_id>/rescan")
@login_required
def rescan(scan_id):
    scan = require_scan(scan_id)
    data = None
    if scan["kind"] == "upload":
        data, _name, error = _read_zip_upload()
        if error:
            return fail(error)
    new_id, error = scan_service.rescan(current_app.config, database.get_db(), g.user_id, scan, upload=data)
    if error:
        return fail(error)
    return ok(scan_id=new_id), 201
