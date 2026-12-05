
import os
from datetime import datetime, timezone

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

from scoring import calculate_risk
from attack_simulator import simulate_attacks
from llm_advisor import generate_advice
from report_generator import generate_pdf_report
from threat_intelligence import get_cisa_threats


app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

CORS(app, resources={
    r"/assess": {"origins": "*"},
    r"/download-report": {"origins": "*"},
    r"/api/v2/*": {"origins": "*"}
})

# Temporary local-development storage.
# This will be replaced with a database and user sessions.
latest_result = {}


@app.get("/api/v2/health")
def health():
    return jsonify({
        "status": "ok",
        "application": "CyberTwin AI",
        "version": "2.0-development",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


@app.get("/api/v2/capabilities")
def capabilities():
    return jsonify({
        "application": "CyberTwin AI",
        "version": "2.0-development",
        "features": {
            "risk_assessment": True,
            "attack_simulation": True,
            "ai_advisor": True,
            "pdf_reports": True,
            "digital_twin": False,
            "live_threat_intelligence": False,
            "real_time_monitoring": False
        }
    })


@app.post("/assess")
def assess():
    global latest_result

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A JSON object is required."
        }), 400

    try:
        risk_result = calculate_risk(data)
        attack_result = simulate_attacks(data)
        advice = generate_advice(
            data, risk_result, attack_result
        )

        latest_result = {
            "business": data.get("business_name"),
            "country": data.get("country"),
            "industry": data.get("industry"),
            "risk": risk_result,
            "attacks": attack_result,
            "advice": advice
        }

        return jsonify(latest_result)

    except Exception:
        app.logger.exception("Assessment failed")
        return jsonify({
            "error": "Unable to complete the assessment."
        }), 500


@app.get("/download-report")
def download_report():
    if not latest_result:
        return jsonify({
            "error": "No assessment completed yet"
        }), 400

    try:
        file_path = generate_pdf_report(latest_result)
        return send_file(file_path, as_attachment=True)

    except Exception:
        app.logger.exception("Report generation failed")
        return jsonify({
            "error": "Unable to generate the report."
        }), 500


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({
        "error": "Request body is too large."
    }), 413



@app.get("/api/v2/threats/cisa")
def cisa_threats():
    try:
        limit = request.args.get(
            "limit", default=20, type=int
        )

        threats = get_cisa_threats(limit)
        return jsonify(threats)

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception:
        app.logger.exception("CISA feed request failed")
        return jsonify({
            "error": "Threat intelligence temporarily unavailable"
        }), 503


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG") == "1"

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=debug_mode
    )
