import logging
from flask import request, jsonify, redirect, url_for
from bson import json_util
import json
from utils.json import MongoJSONEncoder
from core.insights import InsightService
from core.database import db_client
from core.auth import validate_session, has_role

logger = logging.getLogger(__name__)

def register_routes(app):
    @app.route('/api/incidents', methods=['GET'])
    def get_incidents():
        session_data = validate_session(request)
        if not session_data:
            # return redirect(url_for('login'))
            # return "Session Expired. Pls login again."
            print("SESSION EXPIRED IN /API/INCIDENTS")
            return {
                "error": "Session Expired. Please login again",
            }
        
        filters = {
            'region':       request.args.get('region'),
            'from_date':    request.args.get('from_date'),
            'to_date':      request.args.get('to_date'),
            'query_search': request.args.get('search'), 
        }
        logger.info(f"Received incident filters: {filters}")

        try:
            results = InsightService.filter_incidents(**filters)
            serialized_incidents = json.loads(json.dumps(results, cls=MongoJSONEncoder))
            return jsonify({"incidents": serialized_incidents})

        except Exception as e:
            logger.error(f"Error in get_incidents: {e}", exc_info=True)
            return jsonify({'error': str(e)}), 500
        

    @app.route('/api/accounts', methods=['GET'])
    def get_accounts_by_region():
        region = request.args.get('region')
        if not region:
            return jsonify({"error": "Region is required"}), 400

        try:
            accounts = db_client.primary.distinct("account", {"region": region})
            return jsonify({"accounts": accounts})
        except Exception as e:
            logger.error(f"Error fetching accounts for region {region}: {e}", exc_info=True)
            return jsonify({"error": "Failed to fetch accounts"}), 500


    @app.route('/api/meeting-details', methods=['POST'])
    def meeting_details():
        session_data = validate_session(request)
        if not session_data:
            return redirect(url_for('login'))
                
        try:
            data = request.get_json(force=True) or {}
            meeting_id = data.get('meetingId')
            logger.info(f"Fetching details for meeting_id: {meeting_id}")

            if not meeting_id:
                logger.warning("Missing meetingId in request")
                return jsonify({'error': "Missing meetingId"}), 500

            record = db_client.secondary.find_one({"meeting_id": meeting_id})
            if not record:
                logger.info(f"No meeting found for ID {meeting_id}")
                return jsonify({'error': "Meeting not found"}), 500

            logger.info(f"Returning meeting details for {meeting_id}")
            return json_util.dumps(record), 200, {'Content-Type': 'application/json'}

        except Exception as e:
            logger.critical(f"Unexpected error in meeting_details: {e}", exc_info=True)
            return jsonify({'error': str(e)}), 500
        

    @app.route('/api/delete-incident', methods=['DELETE'])
    def delete_incident():
        session_data = validate_session(request)
        if not session_data:
            return redirect(url_for('login'))
        if not has_role(session_data, 'delete'):
            return jsonify({'error': 'Access Denied'}), 403
        
        try:
            data = request.get_json()
            meeting_id = data.get('meetingId')
            
            if not meeting_id:
                logger.error("Missing meetingId in delete request")
                return jsonify({'error': 'Missing meetingId'}), 400

            logger.info(f"Attempting to delete records for meeting_id: {meeting_id}")
            
            # Delete from both collections
            primary_result = db_client.primary.delete_one({"meeting_id": meeting_id})
            secondary_result = db_client.secondary.delete_one({"meeting_id": meeting_id})

            logger.debug(f"Delete results - Primary: {primary_result}, Secondary: {secondary_result}")

            if primary_result.deleted_count == 0 and secondary_result.deleted_count == 0:
                logger.warning(f"No records found for meeting_id: {meeting_id}")
                return jsonify({'error': 'No records found to delete'}), 404

            logger.info(f"Successfully deleted meeting_id: {meeting_id}")
            return jsonify({
                'message': 'Incident deleted successfully',
                'deleted_counts': {
                    'primary': primary_result.deleted_count,
                    'secondary': secondary_result.deleted_count
                }
            }), 200

        except Exception as e:
            logger.error(f"Error in delete_incident: {str(e)}", exc_info=True)
            return jsonify({'error': 'Server error during deletion'}), 500
        
