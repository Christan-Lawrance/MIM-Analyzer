from utils.logger import configure_logging

from dotenv import load_dotenv
import logging
import os
import sys
from flask import Flask
from routes import login, incidents, meetings, upload, admin
from core.processing import TranscriptProcessor
from core.auth import session_store, has_role
from core.scheduler import ScheduledTasks

configure_logging()
logger = logging.getLogger(__name__)


def create_mim():
    load_dotenv()
    # app = Flask(__name__)
    app = Flask(__name__, 
                static_folder='templates/assets',
                static_url_path='/assets',
                template_folder='templates')
    app.secret_key = os.getenv("SECRET_KEY")

    try:
        logger.info("Initializing transcript folders")
        TranscriptProcessor.initialize_folders()
    except Exception as e:
        logger.error(f"Folder initialization warning: {str(e)}", exc_info=True)

    try:                                                                                                                                                                                                                                                                                                                                   
        login.register_routes(app) 
        
        @app.before_request
        def restrict_by_role():
            from flask import request, redirect, url_for
            session_id = request.cookies.get('session_id')
            session_data = None
            if session_id and session_id in session_store:
                session_data = session_store[session_id]
            # restrict /upload to users with 'upload' role
            if request.path.startswith('/upload') and not has_role(session_data, 'upload'):
                return redirect(url_for('dashboard'))
            # restrict /api/delete-incident to users with 'delete' role
            if request.path.startswith('/api/delete-incident') and not has_role(session_data, 'delete'):
                return ("Access Denied", 403)
            # restrict /admin to users with 'admin' role
            if request.path.startswith('/admin') and not has_role(session_data, 'admin'):
                return redirect(url_for('dashboard'))
  
                
        incidents.register_routes(app)
        meetings.register_routes(app)
        upload.register_routes(app)
        admin.register_admin_routes(app)
    except Exception as e:
        logger.critical(f"Route registration failed: {str(e)}", exc_info=True)
        return None

    # Initialize background scheduler for participant anonymization
    try:
        logger.info("Initializing background scheduler")
        ScheduledTasks.init_scheduler()
    except Exception as e:
        logger.error(f"Failed to initialize scheduler: {str(e)}", exc_info=True)

    return app


if __name__ == '__main__':
    app = create_mim()
    if not app:
        logger.critical("Application initialization failed. Exiting...")
        sys.exit(1)

    try:
        app.run(host="0.0.0.0", port=8888, use_reloader=False)
    except Exception as e:
        logger.critical(f"Server crashed unexpectedly: {str(e)}", exc_info=True)
    finally:
        logger.info("Shutting down scheduler...")
        ScheduledTasks.stop_scheduler()
        sys.exit(1)
     