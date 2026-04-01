"""
Scheduled tasks for the MIM Analyzer application.
This module handles recurring maintenance tasks like participant anonymization.
"""

import logging
import threading
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from core.anonymization import ParticipantAnonymizer

logger = logging.getLogger(__name__)

class ScheduledTasks:
    """Manages background scheduled tasks for the application."""
    
    _scheduler = None
    _scheduler_thread = None
    
    @classmethod
    def init_scheduler(cls):
        """
        Initialize and start the background scheduler.
        Should be called once when the application starts.
        """
        try:
            if cls._scheduler is None:
                cls._scheduler = BackgroundScheduler()
                
                # Schedule participant anonymization to run daily at 11:30 AM
                cls._scheduler.add_job(
                    func=cls._run_anonymization,
                    trigger="cron",
                    hour=11,
                    minute=30,
                    id='participant_anonymization',
                    name='Daily Participant Anonymization',
                    coalesce=True,
                    max_instances=1
                )
                
                cls._scheduler.start()
                logger.info("Scheduler initialized successfully. Anonymization scheduled for 2:00 AM daily.")
                
        except Exception as e:
            logger.error(f"Failed to initialize scheduler: {str(e)}", exc_info=True)
    
    @classmethod
    def stop_scheduler(cls):
        """Stop the background scheduler. Should be called on application shutdown."""
        try:
            if cls._scheduler and cls._scheduler.running:
                cls._scheduler.shutdown()
                logger.info("Scheduler stopped successfully")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {str(e)}", exc_info=True)
    
    @staticmethod
    def _run_anonymization():
        """Execute the participant anonymization batch job."""
        try:
            logger.info(f"Starting scheduled anonymization task at {datetime.now()}")
            stats = ParticipantAnonymizer.anonymize_participants_batch()
            logger.info(f"Anonymization task completed. Stats: {stats}")
        except Exception as e:
            logger.error(f"Error during scheduled anonymization: {str(e)}", exc_info=True)
    
    @classmethod
    def run_anonymization_now(cls):
        """
        Manually trigger the anonymization task immediately.
        Useful for testing or on-demand execution.
        
        Returns:
            dict: Statistics from the anonymization process
        """
        logger.info("Running anonymization task on demand...")
        return ParticipantAnonymizer.anonymize_participants_batch()
