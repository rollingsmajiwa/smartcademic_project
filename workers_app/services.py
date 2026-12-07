from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import SchoolGeofence, SchoolWorker, WorkerAttendanceLog, haversine_meters


class AttendanceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def get_active_geofence() -> SchoolGeofence:
    geofence = SchoolGeofence.objects.filter(is_active=True).first()
    if not geofence:
        raise AttendanceError(
            "School geofence has not been configured yet. Contact school administration.",
            status_code=503,
        )
    return geofence


def evaluate_geofence(geofence: SchoolGeofence, lat: float, lng: float, accuracy_m: float | None):
    if accuracy_m is not None and accuracy_m > geofence.max_accuracy_meters:
        raise AttendanceError(
            f"GPS accuracy is too low ({round(accuracy_m)}m). Move to an open area and try again.",
            status_code=400,
        )

    distance_m = haversine_meters(
        lat,
        lng,
        float(geofence.latitude),
        float(geofence.longitude),
    )
    inside = distance_m <= float(geofence.radius_meters)
    return round(distance_m, 1), inside


@transaction.atomic
def check_in_worker(
    worker: SchoolWorker,
    lat: float,
    lng: float,
    accuracy_m: float | None = None,
    notes: str = "",
) -> WorkerAttendanceLog:
    if worker.status != SchoolWorker.Status.ACTIVE:
        raise AttendanceError(
            f"Cannot clock in while worker status is '{worker.status}'.",
            status_code=403,
        )

    geofence = get_active_geofence()
    distance_m, inside = evaluate_geofence(geofence, lat, lng, accuracy_m)

    if not inside:
        raise AttendanceError(
            f"You are {distance_m}m away from {geofence.name} (allowed radius: {geofence.radius_meters}m). "
            "Move inside the school compound to clock in.",
            status_code=403,
        )

    today = timezone.localdate()
    now = timezone.now()

    try:
        log, created = WorkerAttendanceLog.objects.select_for_update().get_or_create(
            worker=worker,
            work_date=today,
            defaults={
                "geofence": geofence,
                "check_in_at": now,
                "check_in_lat": Decimal(str(round(lat, 6))),
                "check_in_lng": Decimal(str(round(lng, 6))),
                "check_in_accuracy_m": accuracy_m,
                "check_in_distance_m": distance_m,
                "check_in_inside_geofence": True,
                "verification_status": WorkerAttendanceLog.VerificationStatus.VERIFIED,
                "notes": (notes or "")[:255],
            },
        )
    except IntegrityError:
        log = WorkerAttendanceLog.objects.select_for_update().get(worker=worker, work_date=today)
        created = False

    if not created and log.check_in_at is not None:
        raise AttendanceError("You have already clocked in today.", status_code=409)

    if not created:
        log.geofence = geofence
        log.check_in_at = now
        log.check_in_lat = Decimal(str(round(lat, 6)))
        log.check_in_lng = Decimal(str(round(lng, 6)))
        log.check_in_accuracy_m = accuracy_m
        log.check_in_distance_m = distance_m
        log.check_in_inside_geofence = True
        log.verification_status = WorkerAttendanceLog.VerificationStatus.VERIFIED
        if notes:
            log.notes = notes[:255]
        log.save()

    return log


@transaction.atomic
def check_out_worker(
    worker: SchoolWorker,
    lat: float,
    lng: float,
    accuracy_m: float | None = None,
    notes: str = "",
) -> WorkerAttendanceLog:
    today = timezone.localdate()
    now = timezone.now()

    log = (
        WorkerAttendanceLog.objects.select_for_update()
        .filter(worker=worker, work_date=today)
        .first()
    )
    if not log or not log.check_in_at:
        raise AttendanceError("You must clock in before clocking out today.", status_code=400)
    if log.check_out_at is not None:
        raise AttendanceError("You have already clocked out today.", status_code=409)

    geofence = log.geofence or get_active_geofence()
    distance_m, inside = evaluate_geofence(geofence, lat, lng, accuracy_m)

    if not inside:
        raise AttendanceError(
            f"You are {distance_m}m away from {geofence.name} (allowed radius: {geofence.radius_meters}m). "
            "Move inside the school compound to clock out.",
            status_code=403,
        )

    log.check_out_at = now
    log.check_out_lat = Decimal(str(round(lat, 6)))
    log.check_out_lng = Decimal(str(round(lng, 6)))
    log.check_out_accuracy_m = accuracy_m
    log.check_out_distance_m = distance_m
    log.check_out_inside_geofence = True
    if notes:
        log.notes = f"{log.notes} | {notes}".strip(" |")[:255]
    log.save()

    return log