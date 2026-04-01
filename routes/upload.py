import logging
from flask import render_template, request, redirect, url_for, jsonify
from pathlib import Path
from utils.files import allowed_file, parse_filename, get_next_incident_suffix
from core.processing import TranscriptProcessor
from config import Config
from core.auth import validate_session, session_store, has_role
from core.database import db_client

regions_accounts_collection = db_client.region_accounts
logger = logging.getLogger(__name__)

def register_routes(app):
    @app.route('/upload', methods=['GET'])
    def upload_page():
        """Handle the initial GET request to show the upload form with regions"""
        session_data = validate_session(request)
        if not session_data:
            logger.warning("Unauthorized access attempt - redirecting to login")
            return redirect(url_for('login'))
        logger.info("Session validated. Fetching distinct regions for initial load")
        regions = regions_accounts_collection.distinct("region")
        return render_template('upload.html', regions=regions, method="GET")


    @app.route('/upload', methods=['GET', 'POST'])
    def upload_transcript():
        session_data = validate_session(request)
        if not session_data:
            return redirect(url_for('login'))
        
        # Restrict upload-only users to upload page
        roles = session_data.get('roles', [])
        if set(roles) == {'upload'}:
            # Allow only upload page, redirect from other pages
            if request.path != '/upload':
                return redirect(url_for('upload_transcript'))

        if not has_role(session_data, 'upload'):
            return "Access Denied", 403

        if request.method == 'GET':
            return render_template('upload.html', session=session_data)

        logger.info("POST request received - handling file uploads")
        regions = regions_accounts_collection.distinct("region")

        success_files = []
        error_files = []
        processed_files = []
        transcript_results = {}
        save_dir = Config.BASE_DIR.joinpath('new')

        try:
            save_dir.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Upload directory ensured at: {save_dir}")

        except Exception as e:
            logger.error(f"Directory creation failed: {e}", exc_info=True)
            return render_template(
                'upload.html',
                status=False,
                error_files=[{'name': 'System', 'error': f'Directory error: {str(e)}'}]
            )

        for file in request.files.getlist('fileUpload'):
            filename = file.filename
            logger.info(f"Received upload: {filename}")
            if not allowed_file(filename):
                error_msg = 'Invalid file type'
                error_files.append({'name': filename, 'error': error_msg})
                logger.warning(f"{filename} rejected: {error_msg}")
                continue

            try:
                file_path = save_dir.joinpath(filename)
                file.save(str(file_path))

                # Extract incident number and check for duplicates
                meta = parse_filename(filename)
                incident_number = meta.get('incident_number')
                if incident_number:
                    exists, next_suffix = get_next_incident_suffix(incident_number)

                    # Always auto-assign next available serial number if duplicate exists
                    if exists:
                        while True:
                            new_incident_number = f"{incident_number}-{next_suffix}"
                            new_filename = filename.replace(incident_number, new_incident_number)
                            new_file_path = save_dir.joinpath(new_filename)

                            if not new_file_path.exists():
                                file_path.rename(new_file_path)
                                file_path = new_file_path
                                meta['incident_number'] = new_incident_number
                                filename = new_filename
                                break
                            next_suffix += 1
                success_files.append(file_path)
                logger.info(f"File saved successfully: {file_path}")

            except Exception as e:
                error_msg = f'Save failed: {str(e)}'
                error_files.append({'name': filename, 'error': error_msg})
                logger.error(f"{filename} save failed: {e}", exc_info=True)

        if success_files:
            # Get the selected region and account from the form
            selected_region = request.form.get('region')
            selected_account = request.form.get('account')
            transcript_results = TranscriptProcessor.process_transcripts(
                success_files,
                selected_region,
                selected_account
            )

            if transcript_results:
                for result in transcript_results:
                    if not result.get("status"):
                        error_files.append({'name': result.get("file_name"), 'error': "Unexpected Error, Please Retry or Reach Out to Support Team"})
                    else:
                        processed_files.append(result)
                logger.info(f"Transcript processing complete: {transcript_results}")


        logger.info(f"Processing completed.")

        return render_template(
            'upload.html',
            success_files=processed_files,
            error_files=error_files,
            transcript_results=transcript_results,
            method=request.method,
            regions=regions
        )


    @app.route('/get_accounts', methods=['POST'])
    def get_accounts():
        """AJAX endpoint to get accounts for selected region"""
        data = request.get_json()
        region = data.get("region")
        if not region:
            return jsonify({"error": "Region not provided"}), 400
        logger.info(f"Fetching accounts for region: {region}")

        try:
            accounts_data = regions_accounts_collection.find_one(
                {'region': region}, 
                {'_id': 0, 'accounts': 1}
            )
            accounts = accounts_data.get("accounts", []) if accounts_data else []
            return jsonify(accounts=accounts)

        except Exception as e:
            logger.error(f"Error fetching accounts for region {region}: {e}", exc_info=True)
            return jsonify({"error": str(e)}), 500


    @app.route('/check_incident_duplicate', methods=['POST'])
    def check_incident_duplicate():
        data = request.get_json()
        incident_number = data.get('incident_number')
        if not incident_number:
            return jsonify({'exists': False, 'incident_number': '', 'next_suffix': 1})
        exists, next_suffix = get_next_incident_suffix(incident_number)
        # Always return incident_number and next_suffix for frontend
        return jsonify({'exists': exists, 'incident_number': incident_number, 'next_suffix': next_suffix})

 