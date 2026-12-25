from celery import shared_task

from .services import process_submission


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_catalogue_submission(self, submission_id: str) -> dict:
    """Asynchronously normalizes, duplicate-checks, and scores a catalogue submission."""
    submission = process_submission(submission_id)
    return {
        "submission_id": str(submission.id),
        "status": submission.status,
        "confidence_score": str(submission.confidence_score),
        "duplicate_count": len(submission.possible_duplicates or []),
    }
