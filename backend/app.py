import re
import os
from math import atan2, cos, radians, sin, sqrt
from datetime import datetime, timezone
from time import time

import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
CORS(app)

# -------------------- CONFIG --------------------

DATA_GOV_RESOURCE_URL = "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"

DATA_GOV_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (compatible; AirWatch/1.0)",
}

FEATURES = ["NO2", "SO2", "CO", "O3", "NH3"]

_pm25_model = None
_pm10_model = None

# ✅ CACHE — keyed by "<limit>:<offset>" so pagination is cached independently
_cache = {}

# -------------------- BASIC ROUTES --------------------

@app.route("/")
def home():
    return {
        "status": "running",
        "service": "AirWatch Backend",
        "endpoints": ["/health", "/predict-pm", "/analyze-pollutants", "/cpcb-records", "/nearest-city"]
    }

@app.route("/health")
def health():
    return jsonify({
        "status": "UP",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })

# -------------------- ERROR HANDLER --------------------

@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        return jsonify({
            "status": "error",
            "message": error.description
        }), error.code

    app.logger.exception("Unhandled error")
    return jsonify({
        "status": "error",
        "message": "Internal backend error",
        "details": str(error)
    }), 500

# -------------------- MODEL LOADING --------------------

def load_pm_models():
    global _pm25_model, _pm10_model

    if _pm25_model is None or _pm10_model is None:
        import joblib
        here = os.path.dirname(os.path.abspath(__file__))
        _pm25_model = joblib.load(os.path.join(here, "pm25_model.pkl"))
        _pm10_model = joblib.load(os.path.join(here, "pm10_model.pkl"))

    return _pm25_model, _pm10_model

# -------------------- ROUTES --------------------

@app.route("/predict-pm", methods=["POST"])
def predict_pm():
    import pandas as pd

    data = request.json or {}
    pm25_model, pm10_model = load_pm_models()

    row = pd.DataFrame([{
        "NO2": data.get("NO2", 0),
        "SO2": data.get("SO2", 0),
        "CO": data.get("CO", 0),
        "O3": data.get("O3", 0),
        "NH3": data.get("NH3", 0),
    }])[FEATURES]

    pm25 = pm25_model.predict(row)[0]
    pm10 = pm10_model.predict(row)[0]

    return jsonify({
        "PM25": round(float(pm25)),
        "PM10": round(float(pm10))
    })

@app.route("/cpcb-records")
def cpcb_records():
    """Transparent proxy for the data.gov.in CPCB resource.

    Returns the upstream payload unchanged ({"records": [...], "total": N, ...})
    so the frontend can parse it exactly like the Vercel proxy (api/cpcb-records.js).
    The API key stays server-side.
    """
    api_key = os.environ.get("DATA_GOV_API_KEY")

    if not api_key:
        return jsonify({"status": "error", "message": "API key missing"}), 500

    limit = request.args.get("limit", "1000")
    offset = request.args.get("offset", "0")
    cache_key = f"{limit}:{offset}"

    # ✅ CACHE
    hit = _cache.get(cache_key)
    if hit and time() - hit["timestamp"] < 300:
        return jsonify(hit["data"])

    params = {
        "api-key": api_key,
        "format": "json",
        "limit": limit,
        "offset": offset,
    }

    try:
        res = requests.get(
            DATA_GOV_RESOURCE_URL,
            params=params,
            headers=DATA_GOV_HEADERS,
            timeout=20
        )

        if res.status_code != 200:
            return jsonify({
                "status": "error",
                "message": f"data.gov.in API failed: {res.status_code}",
            }), 502

        raw = res.json()

        _cache[cache_key] = {"data": raw, "timestamp": time()}

        return jsonify(raw)

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": "Could not reach data.gov.in API",
            "details": re.sub(r"api-key=[^&\s'\"]+", "api-key=REDACTED", str(e)),
        }), 502

@app.route("/nearest-city")
def nearest_city():
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except:
        return jsonify({"status": "error", "message": "invalid coords"}), 400

    cities = {
        "Delhi": (28.6139, 77.2090),
        "Mumbai": (19.0760, 72.8777),
        "Bengaluru": (12.9716, 77.5946),
    }

    best = None
    best_dist = float("inf")

    for name, (clat, clon) in cities.items():
        d = haversine_km(lat, lon, clat, clon)
        if d < best_dist:
            best = name
            best_dist = d

    return jsonify({"city": best, "distance": round(best_dist, 1)})



# -------------------- POLLUTANT ANALYSIS --------------------

# CPCB-style concentration breakpoints used by the frontend's AQI calculation.
# These produce pollutant sub-indices; they do not identify emission sources.
def _linear_sub_index(value, c_low, c_high, i_low, i_high):
    return round(((i_high - i_low) / (c_high - c_low)) * (value - c_low) + i_low)


def _pollutant_sub_index(name, value):
    if value is None or value <= 0:
        return None

    if name == "PM25":
        bands = [(30, 0, 50), (60, 50, 100), (90, 100, 200),
                 (120, 200, 300), (250, 300, 400), (500, 400, 500)]
    elif name == "PM10":
        bands = [(50, 0, 50), (100, 50, 100), (250, 100, 200),
                 (350, 200, 300), (430, 300, 400), (600, 400, 500)]
    elif name == "NO2":
        bands = [(40, 0, 50), (80, 50, 100), (180, 100, 200),
                 (280, 200, 300), (400, 300, 400), (800, 400, 500)]
    elif name == "SO2":
        bands = [(40, 0, 50), (80, 50, 100), (380, 100, 200),
                 (800, 200, 300), (1600, 300, 400)]
    elif name == "O3":
        bands = [(50, 0, 50), (100, 50, 100), (168, 100, 200),
                 (208, 200, 300), (748, 300, 400)]
    else:
        return None

    lower_concentration = 0
    lower_index = 0
    for upper_concentration, upper_index, next_index in bands:
        if value <= upper_concentration:
            return max(0, min(500, _linear_sub_index(
                value, lower_concentration, upper_concentration,
                lower_index, next_index
            )))
        lower_concentration = upper_concentration
        lower_index = next_index

    return 500


@app.route("/analyze-pollutants", methods=["POST"])
def analyze_pollutants():
    """Summarize measured station pollutants and identify the dominant AQI sub-index.

    Expected JSON:
      {"pollutants": {"PM25": 42, "PM10": 75, "NO2": 18, ...}}

    This endpoint describes observations only. It does not infer local emission
    sources or claim that weather or a particular activity caused the readings.
    """
    data = request.get_json(silent=True) or {}
    raw_pollutants = data.get("pollutants", data.get("p", {}))

    if not isinstance(raw_pollutants, dict):
        return jsonify({
            "status": "error",
            "message": "'pollutants' must be an object of pollutant names and numeric values."
        }), 400

    supported = ("PM25", "PM10", "NO2", "SO2", "CO", "O3", "NH3")
    labels = {
        "PM25": "PM2.5",
        "PM10": "PM10",
        "NO2": "NO₂",
        "SO2": "SO₂",
        "CO": "CO",
        "O3": "O₃",
        "NH3": "NH₃",
    }
    # CO is conventionally reported in mg/m³; the other listed pollutants
    # are reported in µg/m³ in the dashboard's CPCB feed.
    units = {key: ("mg/m³" if key == "CO" else "µg/m³") for key in supported}

    observed = {}
    missing = []
    for key in supported:
        value = raw_pollutants.get(key)
        if value is None or value == "":
            missing.append(key)
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            return jsonify({
                "status": "error",
                "message": f"Pollutant '{key}' must have a numeric value."
            }), 400
        if not (number >= 0 and number < float("inf")):
            return jsonify({
                "status": "error",
                "message": f"Pollutant '{key}' must be a finite, non-negative value."
            }), 400
        if number == 0:
            # Zero can mean a real zero or a missing-value placeholder in the
            # upstream feed; keep it visible but don't use it as an AQI input.
            observed[key] = {
                "label": labels[key],
                "value": 0,
                "unit": units[key],
                "sub_index": None,
                "note": "Zero reported; confirm whether this is a measured zero or a missing-value placeholder."
            }
        else:
            observed[key] = {
                "label": labels[key],
                "value": round(number, 3),
                "unit": units[key],
                "sub_index": _pollutant_sub_index(key, number),
                "note": None
            }

    scored = [
        (key, item["sub_index"])
        for key, item in observed.items()
        if item["sub_index"] is not None
    ]
    dominant = max(scored, key=lambda pair: pair[1]) if scored else None

    return jsonify({
        "status": "success",
        "analysis_type": "observed_pollutant_summary",
        "observed_count": len(observed),
        "missing_pollutants": missing,
        "pollutants": observed,
        "aqi_sub_indices": {
            key: value for key, value in scored
        },
        "dominant_aqi_pollutant": (
            {
                "key": dominant[0],
                "label": labels[dominant[0]],
                "sub_index": dominant[1]
            } if dominant else None
        ),
        "interpretation": (
            "The dominant pollutant is the pollutant with the highest calculated AQI sub-index among supported pollutants with positive readings. "
            "This is not proof of the pollution source."
        ),
        "data_limitations": [
            "The API summarizes the values supplied for one station and one observation period.",
            "A zero value may be a missing-value placeholder in the source feed.",
            "CO and NH3 are reported but are not included in this project's current frontend AQI sub-index calculation.",
            "Pollutant readings alone cannot identify whether traffic, industry, construction, or burning caused the pollution."
        ]
    })


# -------------------- UTILS --------------------

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return r * (2 * atan2(sqrt(a), sqrt(1 - a)))

# -------------------- RUN --------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)