import logging
from flask import render_template, request, redirect, url_for, jsonify
from core.database import db_client
from core.auth import validate_session, session_store

logger = logging.getLogger(__name__)

def register_routes(app):
    @app.route('/dashboard')
    def dashboard():
        session_data = validate_session(request)
        if not session_data:
            return redirect(url_for('login'))
        roles = session_data.get('roles', [])
        # Restrict upload-only users to upload page
        if set(roles) == {'upload'}:
            return redirect(url_for('upload_transcript'))
       
        try:
            regions = []
            accounts = []
            
            if db_client is not None and db_client.primary is not None:
                regions = db_client.primary.distinct("region")
                print("Regions", regions)
                accounts = db_client.primary.distinct("account")
                print("Accounts", accounts)
                logger.info(f"Fetched regions for homepage: {regions}")
            else:
                logger.warning("Database client not initialized; regions list empty")
            return render_template("index.html", regions=regions, accounts=accounts, roles=roles)
        except Exception as e:
            logger.error(f"Homepage error: {e}", exc_info=True)
            return "Failed to load homepage", 500

    @app.route('/meeting/<meeting_id>')
    def get_meeting_page(meeting_id):
        session_data = validate_session(request)
        if not session_data:
            return redirect(url_for('login'))
        
        try:
            logger.info(f"Rendering meeting page for ID: {meeting_id}")
            return render_template('meeting_details.html', meeting_id=meeting_id)
        except Exception as e:
            logger.error(f"Error rendering meeting page for {meeting_id}: {e}", exc_info=True)
            return "Failed to load meeting page", 500

    @app.route('/meetings/<initiator>')
    def meetings_by_initiator(initiator):
        session_data = validate_session(request)
        if not session_data:
            return redirect(url_for('login'))
        
        try:
            if db_client is None or db_client.primary is None:
                logger.warning("Database client not initialized; cannot fetch meetings")
                return render_template("initiator_meetings.html", initiator=initiator, meetings=[])

            meetings = list(db_client.primary.find({"discussion_initiator": initiator}))
            logger.info(f"Found {len(meetings)} meetings for initiator: {initiator}")
            return render_template(
                'initiator_meetings.html',
                initiator=initiator,
                meetings=meetings
            )
        except Exception as e:
            logger.error(f"Initiator meetings error for {initiator}: {e}", exc_info=True)
            return f"Failed to load meetings for initiator {initiator}", 500
        
    
    @app.route('/api/update-mim-manager', methods=['POST'])
    def update_mim_manager():
        try:
            data = request.get_json(force=True) or {}
            meeting_id = data.get('meetingId')
            new_mim_manager = data.get('mimManager') 
            logger.info(f"Request to update MIM Manager for meeting_id: {meeting_id} to {new_mim_manager}")
 
            if not meeting_id or not new_mim_manager:
                logger.warning("Missing meetingId or mimManager in request")
                return jsonify({'error': "Missing meetingId or mimManager"}), 400
 
            update_primary = db_client.primary.update_one(
                {"meeting_id": meeting_id},
                {"$set": {"discussion_initiator": new_mim_manager}}
            )
 
            update_secondary = db_client.secondary.update_one(
                {"meeting_id": meeting_id},
                {"$set": {"discussion_initiator": new_mim_manager}}
            )
 
            if update_primary.matched_count == 0 and update_secondary.matched_count == 0:
                logger.info(f"No meeting found with ID {meeting_id} in either collection")
                return jsonify({'error': "Meeting not found in both collections"}), 404
 
            logger.info(f"Successfully updated mim_manager for meeting_id: {meeting_id} in applicable collections")

            return jsonify({'message': "MIM Manager updated successfully"}), 200
 
        except Exception as e:
            logger.error(f"Error in update_mim_manager: {e}", exc_info=True)
            return jsonify({'error': str(e)}), 500


    @app.route('/api/update-mim-score', methods=['POST'])
    def update_mim_score():
        try:
            data = request.get_json(force=True) or {}
            meeting_id = data.get('meetingId')
            if not meeting_id:
                logger.warning("Missing meetingId in request")
                return jsonify({'error': "Missing meetingId"}), 400

            # Fetch the full meeting record from the secondary DB (contains all details)
            meeting = db_client.secondary.find_one({"meeting_id": meeting_id})
            if not meeting:
                logger.warning(f"Meeting not found for id: {meeting_id}")
                return jsonify({'error': "Meeting not found"}), 404

            # Re-run MIM score calculation
            from core.processing import TranscriptProcessor
            final_insights = meeting
            behavior_summary = meeting.get('participants_involvement', [])
            analysis_result = {
                'participants': meeting.get('participants', [])
            }
            new_mim_score = TranscriptProcessor._score_mim(final_insights, behavior_summary, analysis_result)
            if not new_mim_score:
                logger.warning("MIM score calculation failed")
                return jsonify({'error': "MIM score calculation failed"}), 500

            # Update both primary and secondary DBs
            db_client.primary.update_one(
                {"meeting_id": meeting_id},
                {"$set": {"final_mim_score": new_mim_score.get("final_score")}}
            )
            db_client.secondary.update_one(
                {"meeting_id": meeting_id},
                {"$set": {"mim_score": new_mim_score}}
            )
            logger.info(f"MIM score recalculated and updated for meeting_id: {meeting_id}")
            return jsonify({
                'message': "MIM score updated successfully",
                'final_mim_score': new_mim_score.get("final_score")
            }), 200
        
        except Exception as e:
            logger.error(f"Error in update_mim_score: {e}", exc_info=True)
            return jsonify({'error': str(e)}), 500
        

    @app.route('/add_region_account', methods=['POST'])
    def add_region_account():
        data = request.json
        region = data.get('region')
        account = data.get('account')

        if not region or not account:
            return jsonify({"error": "Region and account are required"}), 400

        existing_region = db_client.region_accounts.find_one({"region": region})

        if existing_region:
            if account in existing_region.get("accounts", []):
                return jsonify({"message": "Account already exists"}), 200
            else:
                db_client.region_accounts.update_one(
                    {"region": region},
                    {"$push": {"accounts": account}}
                )
                return jsonify({"message": "Account added to existing region"}), 201
        else:
            db_client.region_accounts.insert_one({
                "region": region,
                "accounts": [account]
            })
            return jsonify({"message": "Region and account created"}), 201


    @app.route('/delete_region_account', methods=['POST'])
    def delete_region_account():
        data = request.json
        region = data.get('region')
        account = data.get('account')

        if not region or not account:
            return jsonify({"error": "Region and account are required"}), 400

        existing_region = db_client.region_accounts.find_one({"region": region})

        if not existing_region:
            return jsonify({"message": "Region does not exist"}), 404

        if account not in existing_region.get("accounts", []):
            return jsonify({"message": "Account does not exist in the region"}), 404

        updated_accounts = [acc for acc in existing_region["accounts"] if acc != account]

        if updated_accounts:
            db_client.region_accounts.update_one(
                {"region": region},
                {"$set": {"accounts": updated_accounts}}
            )
        else:
            db_client.region_accounts.delete_one({"region": region})

        try:
            result_primary = db_client.primary.delete_many({"region": region, "account": account})
            if result_primary.deleted_count == 0:
                logger.info(f"No entries found in primary_insights for region '{region}' and account '{account}'")
        except Exception as e:
            logger.error(f"Error deleting from primary_insights: {e}")

        try:
            result_secondary = db_client.secondary.delete_many({"region": region, "account": account})
            if result_secondary.deleted_count == 0:
                logger.info(f"No entries found in secondary_insights for region '{region}' and account '{account}'")
        except Exception as e:
            logger.error(f"Error deleting from secondary_insights: {e}")

        return jsonify({"message": "Account deleted from region and insights collections"}), 200
