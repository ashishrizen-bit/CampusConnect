import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client


load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

app = Flask(__name__)

supabase: Client = create_client(
    os.environ.get("SUPABASE_URL"),
    os.environ.get("SUPABASE_PUBLISHABLE_KEY"),
)


@app.after_request
def allow_all_origins(response):
    """Allow browser clients hosted at any origin to call this API."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
    return response


def api_error(error, status=500):
    """Return a consistent JSON error response for API failures."""
    message = getattr(error, "message", str(error))
    return jsonify({"error": message}), status


@app.route("/")
def index():
    """Small connectivity check that keeps the original users page working."""
    try:
        # Keep this legacy page aligned with /api/users. Selecting only the
        # fields used by the page avoids failures from unrelated columns in
        # the users table while preserving the original connectivity check.
        response = supabase.table("users").select("id,email").order("email").execute()
    except APIError as error:
        return f"<p>Error loading users: {error.message}</p>", 500

    users = response.data
    html = "<h1>users</h1><ul>"
    for user in users:
        html += f'<li>{user.get("email", "")}</li>'
    html += "</ul>"
    return html


@app.get("/api/events")
def list_events():
    """Browse all events."""
    try:
        result = supabase.table("events").select("*").execute()
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.route("/api/users", methods=["GET", "OPTIONS"])
def list_users():
    """List known users for the no-auth role and student selector."""
    if request.method == "OPTIONS":
        return "", 204
    try:
        result = supabase.table("users").select("id,email,role").order("email").execute()
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.route("/api/events", methods=["POST", "OPTIONS"])
def create_event():
    if request.method == "OPTIONS":
        return "", 204
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    organizer_id = payload.get("organizer_id")
    capacity = payload.get("capacity")
    if not title or not organizer_id:
        return jsonify({"error": "title and organizer_id are required"}), 400
    if capacity is not None and (not isinstance(capacity, int) or capacity < 1):
        return jsonify({"error": "capacity must be a positive integer or null"}), 400
    try:
        result = supabase.table("events").insert({
            "title": title, "organizer_id": organizer_id,
            "capacity": capacity, "status": "open",
        }).execute()
        return jsonify(result.data[0]), 201
    except APIError as error:
        return api_error(error, 400)


@app.route("/api/events/<event_id>", methods=["PATCH", "DELETE", "OPTIONS"])
def manage_event(event_id):
    if request.method == "OPTIONS":
        return "", 204
    try:
        current = supabase.table("events").select("*").eq("id", event_id).execute()
        if not current.data:
            return jsonify({"error": "Event not found"}), 404
        if request.method == "DELETE":
            supabase.table("registrations").delete().eq("event_id", event_id).execute()
            supabase.table("events").delete().eq("id", event_id).execute()
            return jsonify({"deleted": True}), 200

        payload = request.get_json(silent=True) or {}
        updates = {}
        if "title" in payload:
            title = str(payload["title"]).strip()
            if not title:
                return jsonify({"error": "title cannot be empty"}), 400
            updates["title"] = title
        if "status" in payload:
            if payload["status"] not in ("open", "closed"):
                return jsonify({"error": "status must be open or closed"}), 400
            updates["status"] = payload["status"]
        if "capacity" in payload:
            capacity = payload["capacity"]
            if capacity is not None and (not isinstance(capacity, int) or capacity < 1):
                return jsonify({"error": "capacity must be a positive integer or null"}), 400
            registrations = supabase.table("registrations").select("id").eq("event_id", event_id).execute()
            if capacity is not None and capacity < len(registrations.data):
                return jsonify({"error": "Capacity cannot be lower than the current registration count"}), 409
            updates["capacity"] = capacity
        if not updates:
            return jsonify(current.data[0]), 200
        result = supabase.table("events").update(updates).eq("id", event_id).execute()
        return jsonify(result.data[0]), 200
    except APIError as error:
        return api_error(error)


@app.get("/api/events/<event_id>")
def get_event(event_id):
    """Return one event by its primary-key value."""
    try:
        result = supabase.table("events").select("*").eq("id", event_id).execute()
    except APIError as error:
        return api_error(error)

    if not result.data:
        return jsonify({"error": "Event not found"}), 404
    return jsonify(result.data[0]), 200


@app.post("/api/registrations")
def create_registration():
    """Create a registration; duplicate registrations return HTTP 409."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not payload:
        return jsonify({"error": "Request body must be a non-empty JSON object"}), 400

    required_fields = {"user_id", "event_id"}
    if not required_fields.issubset(payload):
        return jsonify({"error": "user_id and event_id are required"}), 400

    # id and created_at are generated by the database. Do not allow clients to
    # override them, and keep the insert aligned with the schema.
    registration = {
        "user_id": payload["user_id"],
        "event_id": payload["event_id"],
    }

    try:
        result = supabase.rpc("register_for_event", registration).execute()
        created = result.data[0] if isinstance(result.data, list) else result.data
        return jsonify(created or registration), 201
    except APIError as error:
        message = str(getattr(error, "message", error))
        if "already registered" in message.lower() or "full" in message.lower() or "closed" in message.lower():
            return api_error(error, 409)
        return api_error(error, 400)


@app.route("/api/registrations", methods=["DELETE", "OPTIONS"])
def delete_registration():
    if request.method == "OPTIONS":
        return "", 204
    payload = request.get_json(silent=True) or {}
    if not payload.get("user_id") or not payload.get("event_id"):
        return jsonify({"error": "user_id and event_id are required"}), 400
    try:
        result = (supabase.table("registrations").delete()
                  .eq("user_id", payload["user_id"])
                  .eq("event_id", payload["event_id"]).execute())
        if not result.data:
            return jsonify({"error": "Registration not found"}), 404
        return jsonify({"deleted": True}), 200
    except APIError as error:
        return api_error(error)


@app.get("/api/me/registrations")
def my_registrations():
    """Return registrations for a supplied user_id (no authentication is used)."""
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id query parameter is required"}), 400

    try:
        result = (
            supabase.table("registrations")
            .select("*")
            .eq("user_id", user_id)
            .execute()
        )
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.get("/api/registrations/counts")
def registration_counts():
    """Return per-event registration totals for capacity and organizer views."""
    try:
        result = supabase.table("registrations").select("event_id").execute()
        counts = {}
        for row in result.data:
            key = str(row["event_id"])
            counts[key] = counts.get(key, 0) + 1
        return jsonify(counts), 200
    except APIError as error:
        return api_error(error)


@app.get("/api/events/<event_id>/registrations")
def event_registrations(event_id):
    """Return all registrations for an event; no authorization is applied."""
    try:
        result = (
            supabase.table("registrations")
            .select("id,user_id,event_id,created_at")
            .eq("event_id", event_id)
            .execute()
        )
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


if __name__ == "__main__":
    app.run(debug=True)
