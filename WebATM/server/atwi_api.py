import os
import json
import datetime
import tempfile
import math
import re
from pathlib import Path
from flask import jsonify, request
from .auth_manager import require_permission

TASK_INDEX_FILE = Path("FTS Server/data/atwi_task_index.json")
MODELS_FILE = Path("FTS Server/data/atwi_models.json")
POSITIONS_FILE = Path("FTS Server/data/atwi_positions.json")

# Ensure parent directory exists
os.makedirs(TASK_INDEX_FILE.parent, exist_ok=True)


def safe_atomic_write(file_path: Path, data: list):
    """Write data to a file atomically by using a temporary file and renaming it."""
    temp_dir = file_path.parent
    with tempfile.NamedTemporaryFile("w", dir=temp_dir, delete=False, encoding="utf-8") as temp_file:
        json.dump(data, temp_file, indent=2, ensure_ascii=False)
        temp_file_name = temp_file.name
    try:
        if os.path.exists(file_path):
            os.replace(temp_file_name, file_path)
        else:
            os.rename(temp_file_name, file_path)
    except Exception as e:
        if os.path.exists(temp_file_name):
            os.remove(temp_file_name)
        raise e


def read_task_index() -> list:
    """Read ATWI task definitions from file or return seed."""
    if not TASK_INDEX_FILE.exists():
        return []
    try:
        with open(TASK_INDEX_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def read_models() -> list:
    """Read ATWI models from file or return empty."""
    if not MODELS_FILE.exists():
        return []
    try:
        with open(MODELS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def read_positions() -> list:
    """Read ATWI controller-position definitions from file or return the
    real seed positions (see _seed_positions) if the file doesn't exist yet."""
    if not POSITIONS_FILE.exists():
        seeded = _seed_positions()
        safe_atomic_write(POSITIONS_FILE, seeded)
        return seeded
    try:
        with open(POSITIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _seed_positions() -> list:
    """Real controller-position structure for VVPQ (from CONOPS APP Phu Quoc
    muc 5.5 org chart) plus a generic EC/PLC/GCU/TWR template applied to the
    4 airports with compliance rulesets (VVDN/VVCR/VVTS/VVNB). The VVPQ set
    is a real, cited org chart; the VVDN/VVCR/VVTS/VVNB sets are an honestly
    labeled generic template (each position's `description` says so) built
    from two real, cited sources: the ICAO/EUROCONTROL 2-controller EC
    (Executive, tactical) / PLC (Planning, coordination) sector-team model
    (SkyBrary, "Executive and Planner Controller") and Vietnam's 4-facility
    ATC taxonomy ACC/APP/TWR/GCU (accgroup.vn, skylead.vn) -- NOT a verified
    real org chart for those 4 airports, since no such document has been
    sourced yet. taskCodes reference WebATM/server/atwi_task_index.json's
    `code` field -- an empty list (e.g. TWR PLC) means the current 14-task
    seed model has no task that maps to this position yet, not that the
    position has zero real work; evaluate-scenario/analyze-recording report
    that honestly instead of inventing a number."""
    now = datetime.datetime.now().isoformat() + "Z"

    def pos(pid, icao, name, name_en, desc, codes, atco=1):
        return {
            "id": pid, "icao": icao, "name": name, "nameEn": name_en,
            "description": desc, "taskCodes": codes, "atcoCount": atco,
            "source": "system_seed", "createdAt": now, "updatedAt": now,
        }

    positions = [
        pos(
            "pos-vvpq-gcu", "VVPQ", "Trực điều hành GCU", "GCU (Ground Control)",
            "Phụ trách từ vị trí đỗ tàu bay đến các điểm chờ trước đường CHC 10R/28L "
            "(CONOPS APP Phú Quốc, mục 3.1.2 -- di chuyển mặt đất). Kịch bản hiện tại "
            "chưa mô phỏng giai đoạn lăn bánh nên workload đo được ở đây sẽ luôn gần 0 "
            "cho tới khi engine sinh kịch bản có dữ liệu taxi/gate thật.",
            ["AIRPORT_SURFACE_FEEDBACK"],
        ),
        pos(
            "pos-vvpq-twr", "VVPQ", "Trực điều hành TWR", "TWR (Local/Runway Control)",
            "Điều hành đường CHC 10R/28L (song song phụ thuộc) -- sắp xếp thứ tự "
            "cất/hạ cánh. Chưa đếm huấn lệnh cất/hạ cánh, băng qua CHC theo từng "
            "chuyến (mô hình 14-task hiện tại chưa có task này), nên số liệu ở đây "
            "có thể thấp hơn workload TWR thực tế.",
            ["RUNWAY_SEQUENCE"],
        ),
        pos(
            "pos-vvpq-twr-gcu-coord", "VVPQ", "Trực hiệp đồng TWR/GCU", "TWR/GCU Coordination",
            "Hiệp đồng giữa TWR và GCU (CONOPS APP Phú Quốc, mục 5.5.2). Chưa có "
            "task nào trong mô hình 14-task hiện tại ánh xạ đúng vai trò này -- "
            "workload báo cáo sẽ là 0/không xác định cho tới khi bổ sung task.",
            [],
        ),
        pos(
            "pos-vvpq-app-exec", "VVPQ", "Trực điều hành APP", "APP Executive (Tactical)",
            "Điều hành chiến thuật tiếp cận Phú Quốc (CONOPS APP Phú Quốc, mục 5.5.1) "
            "-- giám sát, huấn lệnh tốc độ/độ cao/hướng bay, phát hiện xung đột.",
            [
                "SURV_SCAN", "TRAFFIC_COUNT_MONITOR", "CONFLICT_CHECK", "STCA_RESPONSE",
                "VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL",
                "WEATHER_DEVIATION", "MILITARY_COORD", "SYSTEM_DEGRADED",
            ],
        ),
        pos(
            "pos-vvpq-app-coord", "VVPQ", "Trực hiệp đồng APP", "APP Coordination/Handoff",
            "Phối hợp/chuyển giao của APP Phú Quốc (CONOPS APP Phú Quốc, mục 5.5.1) "
            "-- chuyển giao với ACC HCM, ACC Phnom Penh, TWR và các phân khu lân cận.",
            ["HANDOFF_COORD", "CROSS_SECTOR_COORD"],
        ),
    ]

    template_note = (
        "Đây là mẫu vị trí kiểm soát viên mang tính đại diện (generic template), xây dựng "
        "theo mô hình 2 kiểm soát viên EC (Executive Controller -- điều hành chiến thuật) / "
        "PLC (Planning Controller -- lập kế hoạch, hiệp đồng) theo tài liệu quốc tế "
        "ICAO/EUROCONTROL (nguồn: SkyBrary, \"Executive and Planner Controller\") kết hợp "
        "phân loại 4 loại cơ sở kiểm soát không lưu tại Việt Nam: ACC/APP/TWR/GCU (nguồn: "
        "accgroup.vn, skylead.vn). CHƯA phải sơ đồ tổ chức đã được xác thực thực tế cho cơ "
        "sở này -- cần chuyên gia vận hành xác nhận trước khi dùng cho mục đích chính thức."
    )
    app_ec_tasks = [
        "SURV_SCAN", "TRAFFIC_COUNT_MONITOR", "CONFLICT_CHECK", "STCA_RESPONSE",
        "VECTOR_OR_DIRECT", "ALTITUDE_CHANGE", "SPEED_CONTROL",
        "WEATHER_DEVIATION", "MILITARY_COORD", "SYSTEM_DEGRADED",
    ]
    app_plc_tasks = ["HANDOFF_COORD", "CROSS_SECTOR_COORD"]
    twr_ec_tasks = ["RUNWAY_SEQUENCE"]
    gcu_tasks = ["AIRPORT_SURFACE_FEEDBACK"]
    runway_label = {
        "VVDN": "35L/35R (và 17L/17R) song song phụ thuộc",
        "VVCR": "02L/02R và 20L/20R song song phụ thuộc",
        "VVTS": "07L/25R và 07R/25L song song phụ thuộc",
        "VVNB": "11L/11R và 29L/29R song song phụ thuộc (8 chế độ khai thác)",
    }
    airport_name = {
        "VVDN": "Đà Nẵng", "VVCR": "Cam Ranh", "VVTS": "Tân Sơn Nhất", "VVNB": "Nội Bài",
    }

    for icao in ("VVDN", "VVCR", "VVTS", "VVNB"):
        city = airport_name[icao]
        rwy = runway_label[icao]
        icao_l = icao.lower()
        positions.append(pos(
            f"pos-{icao_l}-gcu", icao, "Trực điều hành GCU", "GCU (Ground Control)",
            f"Phụ trách di chuyển mặt đất tại {city} -- từ vị trí đỗ tàu bay đến điểm chờ "
            f"trước đường CHC {rwy}. Kịch bản hiện tại chưa mô phỏng giai đoạn lăn bánh nên "
            f"workload đo được ở đây sẽ luôn gần 0 cho tới khi engine sinh kịch bản có dữ "
            f"liệu taxi/gate thật. {template_note}",
            list(gcu_tasks),
        ))
        positions.append(pos(
            f"pos-{icao_l}-twr-ec", icao, "Trực điều hành TWR (EC)", "TWR Executive Controller (EC)",
            f"Điều hành chiến thuật đường CHC {rwy} tại {city} -- sắp xếp thứ tự cất/hạ "
            f"cánh, huấn lệnh cất/hạ cánh trên CHC. Mô hình 14-task hiện tại chưa có task "
            f"riêng cho huấn lệnh cất/hạ cánh theo từng chuyến nên số liệu ở đây có thể "
            f"thấp hơn workload TWR thực tế. {template_note}",
            list(twr_ec_tasks),
        ))
        positions.append(pos(
            f"pos-{icao_l}-twr-plc", icao, "Trực hiệp đồng TWR (PLC)", "TWR Planning Controller (PLC)",
            f"Lập kế hoạch/hiệp đồng của TWR {city} -- hiệp đồng với GCU và chuẩn bị chuyển "
            f"giao cho APP. Chưa có task nào trong mô hình 14-task hiện tại ánh xạ đúng vai "
            f"trò này -- workload báo cáo sẽ là 0/không xác định cho tới khi bổ sung task. "
            f"{template_note}",
            [],
        ))
        positions.append(pos(
            f"pos-{icao_l}-app-ec", icao, "Trực điều hành APP (EC)", "APP Executive Controller (EC)",
            f"Điều hành chiến thuật tiếp cận {city} -- giám sát, huấn lệnh tốc độ/độ "
            f"cao/hướng bay, phát hiện và xử lý xung đột trong TMA. {template_note}",
            list(app_ec_tasks),
        ))
        positions.append(pos(
            f"pos-{icao_l}-app-plc", icao, "Trực hiệp đồng APP (PLC)", "APP Planning Controller (PLC)",
            f"Lập kế hoạch/hiệp đồng của APP {city} -- chuyển giao với ACC, TWR và các phân "
            f"khu lân cận. {template_note}",
            list(app_plc_tasks),
        ))

    return positions


def clamp_number(value, min_val, max_val, fallback):
    """Clamp a numeric value between min_val and max_val."""
    try:
        val = float(value)
        return max(min_val, min(max_val, val))
    except (ValueError, TypeError):
        return fallback


def get_atwi_band(atwi_percent, thresholds) -> str:
    """Classify ATWI percent into workload bands."""
    normal_max = thresholds.get("normalMax", 60)
    watch_max = thresholds.get("watchMax", 75)
    high_max = thresholds.get("highMax", 90)

    if atwi_percent < normal_max:
        return "normal"
    elif atwi_percent < watch_max:
        return "watch"
    elif atwi_percent < high_max:
        return "high"
    else:
        return "critical"


def register_atwi_routes(app):
    """Register all ATWI routes in the Flask application."""

    @app.route("/api/atwi/task-index", methods=["GET"])
    @require_permission("atwi.read")
    def get_task_index():
        try:
            tasks = read_task_index()
            return jsonify(tasks), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/task-index", methods=["PUT"])
    @require_permission("atwi.model_update")
    def update_task_index():
        try:
            body = request.json
            if not isinstance(body, list):
                return jsonify({"error": "Task definitions must be a list"}), 400

            # Validate each task definition
            valid_categories = {
                "surveillance", "conflict_monitoring", "coordination", "communication",
                "planning", "procedure", "system", "airport_surface", "weather", "military_sua", "other"
            }
            valid_evidence_levels = {"assumed", "local_expert", "measured", "validated"}

            validated_tasks = []
            for item in body:
                code = item.get("code")
                name = item.get("name")
                category = item.get("category")
                evidence_level = item.get("evidenceLevel")
                base_effort = item.get("baseEffortSec")

                if not code or not isinstance(code, str):
                    return jsonify({"error": "Task 'code' is required and must be a string."}), 400
                if not name or not isinstance(name, str):
                    return jsonify({"error": "Task 'name' is required and must be a string."}), 400
                if category not in valid_categories:
                    return jsonify({"error": f"Invalid category '{category}' in task {code}."}), 400
                if evidence_level not in valid_evidence_levels:
                    return jsonify({"error": f"Invalid evidence level '{evidence_level}' in task {code}."}), 400
                
                try:
                    base_effort_sec = float(base_effort)
                    if base_effort_sec < 0:
                        raise ValueError()
                except (ValueError, TypeError):
                    return jsonify({"error": f"Invalid 'baseEffortSec' for task {code}. Must be a non-negative number."}), 400

                validated_tasks.append({
                    "id": item.get("id") or f"task-{code.lower().replace('_', '-')}",
                    "code": code.upper().strip(),
                    "name": name.strip(),
                    "category": category,
                    "baseEffortSec": base_effort_sec,
                    "description": item.get("description", "") or "",
                    "evidenceLevel": evidence_level,
                    "source": item.get("source", "manual") or "manual",
                    "notes": item.get("notes", "") or ""
                })

            safe_atomic_write(TASK_INDEX_FILE, validated_tasks)
            return jsonify(validated_tasks), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models", methods=["GET"])
    @require_permission("atwi.read")
    def get_models():
        try:
            models = read_models()
            # To keep it lightweight, we don't necessarily need to return taskDefinitions in list view
            # But we will include basic details
            list_view = []
            for m in models:
                list_view.append({
                    "id": m["id"],
                    "name": m["name"],
                    "description": m["description"],
                    "atcoOnPosition": m.get("atcoOnPosition", 1),
                    "availableSecondsPerAtcoPerHour": m.get("availableSecondsPerAtcoPerHour", 3600),
                    "coefficients": m.get("coefficients"),
                    "thresholds": m.get("thresholds"),
                    "metadata": m.get("metadata")
                })
            return jsonify(list_view), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>", methods=["GET"])
    @require_permission("atwi.read")
    def get_model_detail(model_id):
        try:
            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Model not found"}), 404

            # If taskDefinitions is empty, load from task-index seed
            if not model.get("taskDefinitions"):
                model["taskDefinitions"] = read_task_index()

            return jsonify(model), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models", methods=["POST"])
    @require_permission("atwi.model_create")
    def create_model():
        try:
            body = request.json or {}
            name = body.get("name")
            description = body.get("description", "")

            if not name:
                return jsonify({"error": "Model name is required"}), 400

            models = read_models()
            
            # Generate unique ID
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            model_id = f"atwi-model-{timestamp}"

            default_coefficients = {
                "complexityCoeff": 0.12,
                "weatherCoeff": 0.18,
                "militaryCoeff": 0.22,
                "coordinationCoeff": 0.16,
                "airportCoeff": 0.14,
                "degradedCoeff": 0.30
            }

            default_thresholds = {
                "normalMax": 60,
                "watchMax": 75,
                "highMax": 85
            }

            now_iso = datetime.datetime.now().isoformat() + "Z"

            new_model = {
                "id": model_id,
                "name": name.strip(),
                "description": description.strip(),
                "atcoOnPosition": int(body.get("atcoOnPosition", 1)),
                "availableSecondsPerAtcoPerHour": int(body.get("availableSecondsPerAtcoPerHour", 3600)),
                "coefficients": body.get("coefficients") or default_coefficients,
                "thresholds": body.get("thresholds") or default_thresholds,
                "taskDefinitions": body.get("taskDefinitions") or [],
                "metadata": {
                    "version": body.get("version") or "1.0-draft",
                    "status": "draft",
                    "source": "manual",
                    "reviewStatus": "not_reviewed",
                    "approvedForKpi": False,
                    "createdBy": body.get("createdBy") or "VATM FTS Team",
                    "reviewedBy": None,
                    "approvedBy": None,
                    "createdAt": now_iso,
                    "updatedAt": now_iso,
                    "reviewedAt": None,
                    "approvedAt": None,
                    "notes": body.get("notes", "") or ""
                }
            }

            models.append(new_model)
            safe_atomic_write(MODELS_FILE, models)

            return jsonify(new_model), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>", methods=["PUT"])
    @require_permission("atwi.model_update")
    def update_model(model_id):
        try:
            body = request.json or {}
            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Model not found"}), 404

            # Guard approved models
            if model["metadata"].get("status") == "approved":
                return jsonify({"error": "Approved models are locked. Please Clone as Draft to modify parameters."}), 409

            # Update core parameters
            if "name" in body:
                model["name"] = body["name"].strip()
            if "description" in body:
                model["description"] = body["description"].strip()
            if "atcoOnPosition" in body:
                model["atcoOnPosition"] = int(body["atcoOnPosition"])
            if "availableSecondsPerAtcoPerHour" in body:
                model["availableSecondsPerAtcoPerHour"] = int(body["availableSecondsPerAtcoPerHour"])
            
            if "coefficients" in body:
                model["coefficients"] = body["coefficients"]
            if "thresholds" in body:
                model["thresholds"] = body["thresholds"]
            if "taskDefinitions" in body:
                model["taskDefinitions"] = body["taskDefinitions"]

            # Update metadata
            now_iso = datetime.datetime.now().isoformat() + "Z"
            model["metadata"]["updatedAt"] = now_iso
            if "version" in body:
                model["metadata"]["version"] = body["version"]
            if "notes" in body:
                model["metadata"]["notes"] = body["notes"]

            safe_atomic_write(MODELS_FILE, models)
            return jsonify(model), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>/clone", methods=["POST"])
    @require_permission("atwi.model_create")
    def clone_model(model_id):
        try:
            body = request.json or {}
            new_name = body.get("name")

            models = read_models()
            source_model = next((m for m in models if m["id"] == model_id), None)
            if not source_model:
                return jsonify({"error": "Source model not found"}), 404

            if not new_name:
                new_name = f"Clone of {source_model['name']}"

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            cloned_id = f"atwi-model-clone-{timestamp}"
            now_iso = datetime.datetime.now().isoformat() + "Z"

            # Create deep copy
            cloned_model = {
                "id": cloned_id,
                "name": new_name.strip(),
                "description": source_model.get("description", ""),
                "atcoOnPosition": source_model.get("atcoOnPosition", 1),
                "availableSecondsPerAtcoPerHour": source_model.get("availableSecondsPerAtcoPerHour", 3600),
                "coefficients": source_model.get("coefficients").copy(),
                "thresholds": source_model.get("thresholds").copy(),
                "taskDefinitions": source_model.get("taskDefinitions", []).copy(),
                "metadata": {
                    "version": f"{source_model['metadata'].get('version', '1.0')}-cloned",
                    "status": "draft",
                    "source": "expert_review",
                    "reviewStatus": "not_reviewed",
                    "approvedForKpi": False,
                    "createdBy": body.get("createdBy") or "VATM FTS Team",
                    "reviewedBy": None,
                    "approvedBy": None,
                    "createdAt": now_iso,
                    "updatedAt": now_iso,
                    "reviewedAt": None,
                    "approvedAt": None,
                    "notes": f"Cloned from {source_model['name']} (ID: {model_id})"
                }
            }

            models.append(cloned_model)
            safe_atomic_write(MODELS_FILE, models)

            return jsonify(cloned_model), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>/status", methods=["POST"])
    @require_permission("atwi.model_update")
    def update_model_status(model_id):
        try:
            body = request.json or {}
            target_status = body.get("status")
            user = body.get("user") or "VATM FTS Team"
            notes = body.get("notes") or ""

            valid_statuses = {"draft", "imported", "under_review", "reviewed", "approved", "retired"}
            if target_status not in valid_statuses:
                return jsonify({"error": f"Invalid status '{target_status}'"}), 400

            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Model not found"}), 404

            current_status = model["metadata"].get("status")

            # Validate transitions
            allowed = False
            if target_status == "under_review" and current_status in ("draft", "imported"):
                allowed = True
            elif target_status == "reviewed" and current_status == "under_review":
                allowed = True
                model["metadata"]["reviewedBy"] = user
                model["metadata"]["reviewedAt"] = datetime.datetime.now().isoformat() + "Z"
                model["metadata"]["reviewStatus"] = "reviewed"
            elif target_status == "approved" and current_status == "reviewed":
                allowed = True
                model["metadata"]["approvedBy"] = user
                model["metadata"]["approvedAt"] = datetime.datetime.now().isoformat() + "Z"
                model["metadata"]["reviewStatus"] = "approved"
                model["metadata"]["approvedForKpi"] = True
            elif target_status == "retired":
                allowed = True
                model["metadata"]["approvedForKpi"] = False
            elif target_status == "draft" and current_status == "reviewed": # Rework transition
                allowed = True
                model["metadata"]["reviewStatus"] = "not_reviewed"

            if not allowed:
                return jsonify({"error": f"Transition from '{current_status}' to '{target_status}' is not allowed."}), 400

            model["metadata"]["status"] = target_status
            model["metadata"]["updatedAt"] = datetime.datetime.now().isoformat() + "Z"
            if notes:
                model["metadata"]["notes"] = f"{model['metadata'].get('notes', '')}\n[{target_status.upper()}] {notes}".strip()

            safe_atomic_write(MODELS_FILE, models)
            return jsonify(model), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>/approve", methods=["POST"])
    @require_permission("atwi.model_approve")
    def approve_model(model_id):
        try:
            body = request.json or {}
            user = body.get("user") or "VATM FTS Team"
            notes = body.get("notes") or ""

            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Model not found"}), 404

            now_iso = datetime.datetime.now().isoformat() + "Z"
            model["metadata"]["status"] = "approved"
            model["metadata"]["reviewStatus"] = "approved"
            model["metadata"]["approvedForKpi"] = True
            model["metadata"]["approvedBy"] = user
            model["metadata"]["approvedAt"] = now_iso
            model["metadata"]["updatedAt"] = now_iso
            if notes:
                model["metadata"]["notes"] = f"{model['metadata'].get('notes', '')}\n[APPROVED] {notes}".strip()

            safe_atomic_write(MODELS_FILE, models)
            return jsonify(model), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>/retire", methods=["POST"])
    @require_permission("atwi.model_retire")
    def retire_model(model_id):
        try:
            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Model not found"}), 404

            now_iso = datetime.datetime.now().isoformat() + "Z"
            model["metadata"]["status"] = "retired"
            model["metadata"]["approvedForKpi"] = False
            model["metadata"]["updatedAt"] = now_iso

            safe_atomic_write(MODELS_FILE, models)
            return jsonify(model), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/models/<model_id>/export-json", methods=["GET"])
    @require_permission("atwi.read")
    def export_model_json(model_id):
        try:
            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Model not found"}), 404

            # If taskDefinitions is empty, load from task-index seed
            if not model.get("taskDefinitions"):
                model["taskDefinitions"] = read_task_index()

            response = jsonify(model)
            response.headers.set("Content-Disposition", f"attachment; filename={model_id}_export.json")
            return response, 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/import-json", methods=["POST"])
    @require_permission("atwi.model_create")
    def import_model_json():
        try:
            body = request.json or {}
            imported_model = body.get("model")
            source_file_name = body.get("sourceFileName") or "imported_model.json"
            created_by = body.get("createdBy") or "VATM FTS Team"

            if not imported_model or not isinstance(imported_model, dict):
                return jsonify({"error": "Invalid JSON format. Expected a 'model' object."}), 400

            name = imported_model.get("name")
            if not name:
                return jsonify({"error": "Imported model must have a 'name'."}), 400

            models = read_models()
            
            # Resolve ID clash
            orig_id = imported_model.get("id") or "imported-model"
            new_id = orig_id
            counter = 1
            while any(m["id"] == new_id for m in models):
                new_id = f"{orig_id}-{counter}"
                counter += 1

            now_iso = datetime.datetime.now().isoformat() + "Z"

            new_model = {
                "id": new_id,
                "name": name.strip(),
                "description": imported_model.get("description", "Imported via JSON interface."),
                "atcoOnPosition": int(imported_model.get("atcoOnPosition", 1)),
                "availableSecondsPerAtcoPerHour": int(imported_model.get("availableSecondsPerAtcoPerHour", 3600)),
                "coefficients": imported_model.get("coefficients") or {
                    "complexityCoeff": 0.12,
                    "weatherCoeff": 0.18,
                    "militaryCoeff": 0.22,
                    "coordinationCoeff": 0.16,
                    "airportCoeff": 0.14,
                    "degradedCoeff": 0.30
                },
                "thresholds": imported_model.get("thresholds") or {
                    "normalMax": 60,
                    "watchMax": 75,
                    "highMax": 85
                },
                "taskDefinitions": imported_model.get("taskDefinitions") or [],
                "metadata": {
                    "version": imported_model.get("metadata", {}).get("version") or "1.0-imported",
                    "status": "imported",
                    "source": "json_import",
                    "sourceFileName": source_file_name,
                    "reviewStatus": "not_reviewed",
                    "approvedForKpi": False,
                    "createdBy": created_by,
                    "reviewedBy": None,
                    "approvedBy": None,
                    "createdAt": now_iso,
                    "updatedAt": now_iso,
                    "reviewedAt": None,
                    "approvedAt": None,
                    "notes": imported_model.get("metadata", {}).get("notes", "") or "Imported JSON metadata."
                }
            }

            models.append(new_model)
            safe_atomic_write(MODELS_FILE, models)

            return jsonify(new_model), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/positions", methods=["GET"])
    @require_permission("atwi.read")
    def get_atwi_positions():
        try:
            positions = read_positions()
            icao = (request.args.get("icao") or "").strip().upper()
            if icao:
                positions = [p for p in positions if p.get("icao", "").upper() == icao]
            return jsonify(positions), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/positions", methods=["POST"])
    @require_permission("atwi.model_update")
    def create_atwi_position():
        try:
            body = request.json or {}
            icao = (body.get("icao") or "").strip().upper()
            name = (body.get("name") or "").strip()
            if not icao or not name:
                return jsonify({"error": "'icao' and 'name' are required."}), 400

            task_codes = body.get("taskCodes")
            if task_codes is None:
                task_codes = []
            if not isinstance(task_codes, list) or not all(isinstance(c, str) for c in task_codes):
                return jsonify({"error": "'taskCodes' must be a list of strings."}), 400

            positions = read_positions()
            new_id = body.get("id") or f"pos-{icao.lower()}-{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}"
            if any(p["id"] == new_id for p in positions):
                return jsonify({"error": f"Position id '{new_id}' already exists."}), 400

            now_iso = datetime.datetime.now().isoformat() + "Z"
            new_position = {
                "id": new_id,
                "icao": icao,
                "name": name,
                "nameEn": body.get("nameEn") or name,
                "description": body.get("description") or "",
                "taskCodes": task_codes,
                "atcoCount": max(1, int(body.get("atcoCount", 1))),
                "source": "user_defined",
                "createdAt": now_iso,
                "updatedAt": now_iso,
            }
            positions.append(new_position)
            safe_atomic_write(POSITIONS_FILE, positions)
            return jsonify(new_position), 201
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/positions/<position_id>", methods=["PUT"])
    @require_permission("atwi.model_update")
    def update_atwi_position(position_id):
        try:
            body = request.json or {}
            positions = read_positions()
            index = next((i for i, p in enumerate(positions) if p["id"] == position_id), -1)
            if index == -1:
                return jsonify({"error": "Position not found"}), 404

            position = positions[index]
            for field in ["name", "nameEn", "description", "icao"]:
                if field in body and body[field]:
                    position[field] = body[field].strip() if field == "icao" else body[field]
                    if field == "icao":
                        position[field] = position[field].upper()
            if "taskCodes" in body:
                task_codes = body["taskCodes"]
                if not isinstance(task_codes, list) or not all(isinstance(c, str) for c in task_codes):
                    return jsonify({"error": "'taskCodes' must be a list of strings."}), 400
                position["taskCodes"] = task_codes
            if "atcoCount" in body:
                position["atcoCount"] = max(1, int(body["atcoCount"]))
            position["updatedAt"] = datetime.datetime.now().isoformat() + "Z"

            positions[index] = position
            safe_atomic_write(POSITIONS_FILE, positions)
            return jsonify(position), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/positions/<position_id>", methods=["DELETE"])
    @require_permission("atwi.model_update")
    def delete_atwi_position(position_id):
        try:
            positions = read_positions()
            filtered = [p for p in positions if p["id"] != position_id]
            if len(filtered) == len(positions):
                return jsonify({"error": "Position not found"}), 404
            safe_atomic_write(POSITIONS_FILE, filtered)
            return jsonify({"success": True}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/calculate", methods=["POST"])
    @require_permission("atwi.calculate")
    def calculate_manual_atwi():
        try:
            body = request.json or {}
            model_id = body.get("modelId")
            task_instances = body.get("taskInstances") or []

            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": "Workload Model not found."}), 404

            # Resolve definitions
            task_definitions = model.get("taskDefinitions")
            if not task_definitions:
                task_definitions = read_task_index()

            coefficients = model.get("coefficients", {})
            warnings = []

            if not model["metadata"].get("approvedForKpi"):
                warnings.append("This ATWI model is not approved for official KPI reporting.")
            if model["metadata"].get("status") in ("draft", "imported"):
                warnings.append("Draft/imported ATWI model is for preview and calibration only.")

            task_results = []
            total_localized_load_sec = 0.0

            for instance in task_instances:
                def_id = instance.get("taskDefinitionId")
                count = int(instance.get("count", 0))
                if count < 0:
                    count = 0

                # Find task definition
                task_def = next((t for t in task_definitions if t["id"] == def_id), None)
                if not task_def:
                    warnings.append(f"Task definition with ID '{def_id}' not found in model.")
                    continue

                # Clamp context factors
                ctx = instance.get("contextFactors") or {}
                complexity = clamp_number(ctx.get("complexity", 0), 0, 3, 0)
                weather = clamp_number(ctx.get("weather", 0), 0, 3, 0)
                military = clamp_number(ctx.get("military", 0), 0, 3, 0)
                coordination = clamp_number(ctx.get("coordination", 0), 0, 3, 0)
                airport = clamp_number(ctx.get("airport", 0), 0, 3, 0)
                degraded = clamp_number(ctx.get("degraded", 0), 0, 3, 0)
                evidence_factor = clamp_number(ctx.get("evidenceFactor", 1.0), 0.5, 2.0, 1.0)

                base_effort = float(task_def.get("baseEffortSec", 0))
                if base_effort < 0:
                    base_effort = 0

                # Formula for localized task effort
                localized_single = base_effort * (
                    1.0
                    + float(coefficients.get("complexityCoeff", 0.15)) * complexity
                    + float(coefficients.get("weatherCoeff", 0.10)) * weather
                    + float(coefficients.get("militaryCoeff", 0.10)) * military
                    + float(coefficients.get("coordinationCoeff", 0.12)) * coordination
                    + float(coefficients.get("airportCoeff", 0.10)) * airport
                    + float(coefficients.get("degradedCoeff", 0.20)) * degraded
                ) * evidence_factor

                total_sec = localized_single * count
                total_localized_load_sec += total_sec

                task_results.append({
                    "taskDefinitionId": def_id,
                    "taskCode": task_def["code"],
                    "taskName": task_def["name"],
                    "category": task_def["category"],
                    "count": count,
                    "baseEffortSec": base_effort,
                    "localizedSingleTaskSec": round(localized_single, 2),
                    "totalSeconds": round(total_sec, 2),
                    "workloadSharePercent": 0.0 # will calculate below
                })

            # Calculate shares
            for tr in task_results:
                if total_localized_load_sec > 0:
                    tr["workloadSharePercent"] = round((tr["totalSeconds"] / total_localized_load_sec) * 100, 2)

            # Parse start and end times to scale available capacity by the window duration
            start_str = body.get("timeWindowStart", "00:00:00")
            end_str = body.get("timeWindowEnd", "01:00:00")
            
            def parse_time_str(t_str):
                if not t_str:
                    return 0.0
                parts = t_str.split(":")
                try:
                    if len(parts) == 3:
                        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
                    elif len(parts) == 2:
                        return float(parts[0]) * 60 + float(parts[1])
                    else:
                        return float(parts[0])
                except ValueError:
                    return 0.0

            duration_sec = parse_time_str(end_str) - parse_time_str(start_str)
            if duration_sec <= 0.0:
                duration_sec = 3600.0 # fallback to 1 hour

            atco_on_pos = max(1, int(model.get("atcoOnPosition", 1)))
            avail_sec_per_hour = max(1, int(model.get("availableSecondsPerAtcoPerHour", 3600)))
            # Scale capacity by the ratio of the time window duration to 1 hour (3600 seconds)
            available_capacity_sec = (duration_sec / 3600.0) * atco_on_pos * avail_sec_per_hour

            atwi_percent = (total_localized_load_sec / available_capacity_sec) * 100
            band = get_atwi_band(atwi_percent, model.get("thresholds", {}))

            disclaimer = (
                "ATWI is a simulation workload indicator for decision-support only. It is not an operational "
                "ATC tool, not a training simulator, not a safety approval, and not for individual controller "
                "performance assessment."
            )

            controller_position_id = body.get("controllerPositionId", "COMBINED_TMA")
            controller_position_name = body.get("controllerPositionName", "Combined TSN & LT TMA")
            calculation_mode = body.get("calculationMode", "By Controller Position")

            if controller_position_id == "COMBINED_TMA":
                warnings.append("This result represents combined scenario workload, not a single operational controller position.")

            result = {
                "id": f"atwi-calc-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')}",
                "input": {
                    "modelId": model_id,
                    "studyId": body.get("studyId", ""),
                    "scenarioId": body.get("scenarioId", ""),
                    "recordingId": body.get("recordingId", ""),
                    "timeWindowStart": body.get("timeWindowStart", "00:00:00"),
                    "timeWindowEnd": body.get("timeWindowEnd", "01:00:00"),
                    "taskInstances": task_instances,
                    "controllerPositionId": controller_position_id,
                    "controllerPositionName": controller_position_name,
                    "calculationMode": calculation_mode
                },
                "modelId": model_id,
                "modelName": model["name"],
                "modelVersion": model["metadata"]["version"],
                "modelStatus": model["metadata"]["status"],
                "approvedForKpi": model["metadata"]["approvedForKpi"],
                "totalLocalizedLoadSec": round(total_localized_load_sec, 2),
                "availableCapacitySec": round(available_capacity_sec, 2),
                "atwiPercent": round(atwi_percent, 2),
                "band": band,
                "taskResults": task_results,
                "generatedAt": datetime.datetime.now().isoformat() + "Z",
                "disclaimer": disclaimer,
                "warnings": warnings,
                "controllerPositionId": controller_position_id,
                "controllerPositionName": controller_position_name,
                "calculationMode": calculation_mode,
                "durationSec": round(duration_sec, 2),
                "capacityScalingMethod": "window_duration" if duration_sec != 3600.0 else "none"
            }

            return jsonify(result), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/analyze-recording", methods=["POST"])
    @require_permission("atwi.calculate")
    def analyze_recording():
        try:
            try:
                from server.atwi_analyzer import analyze_recording_atwi
            except (ImportError, ModuleNotFoundError):
                from .atwi_analyzer import analyze_recording_atwi

            body = request.json or {}
            recording_id = body.get("recordingId")
            model_id = body.get("modelId")
            window_duration_sec = float(body.get("windowDurationSec", 300.0))

            if not recording_id:
                return jsonify({"error": "recordingId is required"}), 400
            if not model_id:
                return jsonify({"error": "modelId is required"}), 400

            result = analyze_recording_atwi(recording_id, model_id, window_duration_sec)
            if "error" in result:
                return jsonify(result), 400
            return jsonify(result), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/recordings/<recording_id>/result", methods=["GET"])
    @require_permission("atwi.read")
    def get_recording_atwi_result(recording_id):
        try:
            try:
                from server.recordings_api import safe_resolve_recording_path
            except (ImportError, ModuleNotFoundError):
                from .recordings_api import safe_resolve_recording_path

            try:
                target_dir = safe_resolve_recording_path(recording_id)
            except ValueError as ve:
                return jsonify({"error": str(ve)}), 400

            result_file = target_dir / "atwi_result.json"
            if not result_file.exists():
                return jsonify({"status": "not_analyzed", "message": "No ATWI analysis result found for this recording."}), 404

            with open(result_file, "r", encoding="utf-8") as f:
                result = json.load(f)
            return jsonify(result), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/atwi/evaluate-scenario", methods=["POST"])
    @require_permission("atwi.calculate")
    def evaluate_scenario_file():
        try:
            body = request.json or {}
            scenario_file_name = body.get("scenarioFileName")
            model_id = body.get("modelId")
            window_duration_sec = float(body.get("windowDurationSec", 300.0))

            if not scenario_file_name:
                return jsonify({"error": "scenarioFileName is required"}), 400
            if not model_id:
                return jsonify({"error": "modelId is required"}), 400

            # Safe resolve scenario path: `resolve()` roi doi chieu voi thu muc
            # goc, neu khong `../../` trong `scenarioFileName` doc duoc tep bat
            # ky tren dia.
            root_dir = Path(__file__).parent.parent.parent
            scn_root = (root_dir / "FTS Server" / "scenario").resolve()
            scn_path = (scn_root / scenario_file_name).resolve()
            if not scn_path.is_relative_to(scn_root) or scn_path.suffix.lower() != ".scn":
                return jsonify({"error": "scenarioFileName khong hop le"}), 400
            if not scn_path.exists():
                return jsonify({"error": f"Scenario file not found: {scenario_file_name}"}), 404

            # Read scn file content
            with open(scn_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Read the model
            models = read_models()
            model = next((m for m in models if m["id"] == model_id), None)
            if not model:
                return jsonify({"error": f"Model {model_id} not found"}), 404

            # Tinh toan da chuyen sang WebATM/server/atwi_scenario.py: than
            # route truoc day dai 640 dong nen khong goi duoc tu script, va bo
            # phan tich cu phap trong do BO HET waypoint dang `ADDWPT <lat>,<lon>`
            # lan dang co tien to callsign (`<acid> ADDWPT ...`) -- tuc moi kich
            # ban viet tay cua du an deu bi tinh tai thieu. Xem docstring cua
            # module va tests/test_atwi_tep_kich_ban.py.
            try:
                from .atwi_scenario import danh_gia_tep_kich_ban
            except (ImportError, ModuleNotFoundError):
                from server.atwi_scenario import danh_gia_tep_kich_ban
            try:
                from .compliance_airport_detector import detect_airport
            except (ImportError, ModuleNotFoundError):
                from server.compliance_airport_detector import detect_airport

            task_definitions = model.get("taskDefinitions") or read_task_index()
            scenario_icao, _ = detect_airport({
                "scenarioBaseName": scn_path.stem,
                "scenarioFileName": scenario_file_name,
            })
            positions = ([p for p in read_positions() if p.get("icao") == scenario_icao]
                         if scenario_icao else [])
            result = danh_gia_tep_kich_ban(
                content, model, task_definitions, positions, scenario_icao,
                window_duration_sec=window_duration_sec,
                muc_boi_canh=body.get("contextLevels"),
                moc_goc_s=body.get("windowOriginSec"),
            )
            if scenario_icao and not positions:
                result["warnings"].append(
                    f"Chua dinh nghia vi tri KSVKL cho san bay {scenario_icao} "
                    f"-- khong co bang tai theo vi tri.")
            return jsonify(result), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500


