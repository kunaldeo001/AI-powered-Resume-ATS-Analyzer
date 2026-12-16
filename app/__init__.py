from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv
import os
import tempfile

load_dotenv()


def create_app():
	app = Flask(
		__name__,
		template_folder="templates",
		static_folder="static"
	)

	app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")
	try:
		max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "5"))
	except ValueError:
		max_file_size_mb = 5
	app.config["MAX_CONTENT_LENGTH"] = max_file_size_mb * 1024 * 1024

	default_upload_folder = os.path.join(
		tempfile.gettempdir(), "resume_analyser_uploads"
	) if os.getenv("VERCEL") else os.path.join(
		os.path.dirname(__file__), "static", "uploads"
	)
	app.config["UPLOAD_FOLDER"] = os.getenv(
		"UPLOAD_FOLDER", default_upload_folder
	)

	try:
		os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
	except OSError:
		fallback_upload_folder = os.path.join(
			tempfile.gettempdir(), "resume_analyser_uploads"
		)
		os.makedirs(fallback_upload_folder, exist_ok=True)
		app.config["UPLOAD_FOLDER"] = fallback_upload_folder

	from app.routes.main import main_bp
	app.register_blueprint(main_bp)

	from app.routes.auth import auth_bp, init_oauth
	init_oauth(app)
	app.register_blueprint(auth_bp)

	from app.models.db import init_db
	init_db(app)

	@app.after_request
	def add_security_headers(response):
		response.headers.setdefault("X-Content-Type-Options", "nosniff")
		response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
		response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
		return response

	@app.errorhandler(413)
	def request_entity_too_large(_err):
		if request.path.startswith("/api/"):
			return jsonify({"error": "Payload exceeds maximum allowed size (5MB)."}), 413
		return render_template("index.html", error="Uploaded file exceeds the 5MB limit."), 413

	@app.errorhandler(404)
	def not_found(_err):
		if request.path.startswith("/api/"):
			return jsonify({"error": "Endpoint not found."}), 404
		return render_template("index.html", error="The requested page was not found."), 404

	@app.errorhandler(500)
	def internal_error(_err):
		if request.path.startswith("/api/"):
			return jsonify({"error": "Internal server error."}), 500
		return render_template("index.html", error="An unexpected error occurred. Please try again."), 500

	return app
