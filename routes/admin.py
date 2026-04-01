"""
routes for manual anonymization functions on demand.
Admin routes for MIM Analyzer application.
Provides endpoints for system maintenance and monitoring tasks.
"""

import logging
from flask import jsonify
from core.anonymization import ParticipantAnonymizer
from core.auth import validate_session, has_role

logger = logging.getLogger(__name__)

def register_admin_routes(app):
    """
    Register admin routes with the Flask app.
    
    Args:
        app: Flask application instance
    """
    
    @app.route('/api/admin/anonymize-participants', methods=['POST'])
    def trigger_anonymization():
        """
        Manually trigger participant anonymization batch job.
        Requires admin role.
        
        Returns:
            JSON response with anonymization statistics
        """
        from flask import request
        
        session_data = validate_session(request)
        if not session_data:
            return jsonify({'error': 'Session Expired. Please login again'}), 401
        
        if not has_role(session_data, 'admin'):
            return jsonify({'error': 'Access Denied. Admin role required'}), 403
        
        try:
            logger.info("Admin triggered participant anonymization")
            stats = ParticipantAnonymizer.anonymize_participants_batch()
            
            return jsonify({
                'message': 'Participant anonymization completed',
                'statistics': stats
            }), 200
            
        except Exception as e:
            logger.error(f"Error during manual anonymization: {str(e)}", exc_info=True)
            return jsonify({'error': 'Failed to complete anonymization'}), 500
    
    @app.route('/api/admin/anonymize-meeting/<meeting_id>', methods=['POST'])
    def anonymize_single_meeting(meeting_id):
        """
        Anonymize participants for a single meeting.
        Requires admin role.
        
        Args:
            meeting_id: The ID of the meeting to anonymize
            
        Returns:
            JSON response with success status
        """
        from flask import request
        
        session_data = validate_session(request)
        if not session_data:
            return jsonify({'error': 'Session Expired. Please login again'}), 401
        
        if not has_role(session_data, 'admin'):
            return jsonify({'error': 'Access Denied. Admin role required'}), 403
        
        try:
            logger.info(f"Admin triggered anonymization for meeting {meeting_id}")
            success = ParticipantAnonymizer.anonymize_single_meeting(meeting_id)
            
            if success:
                return jsonify({
                    'message': f'Meeting {meeting_id} anonymized successfully'
                }), 200
            else:
                return jsonify({
                    'error': f'Could not anonymize meeting {meeting_id}. It may not exist or may be too recent.'
                }), 404
                
        except Exception as e:
            logger.error(f"Error anonymizing meeting {meeting_id}: {str(e)}", exc_info=True)
            return jsonify({'error': 'Failed to anonymize meeting'}), 500
