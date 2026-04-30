from celery import shared_task

@shared_task
def send_booking_email():
    print("Email sent!")