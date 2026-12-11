import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    ReferenceResource,
    SchoolCalendarEvent,
)


def _clean_str(value, default=""):
    if value is None:
        return default
    return str(value).strip()


def _clean_int(value, default=0):
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class Command(BaseCommand):
    help = (
        "Load or update rationalized curriculum areas, strands, sub-strands, "
        "reference resources, and school calendar events from a JSON file."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            required=True,
            help="Path to the JSON seed file (e.g., curriculum_pp1_g9_2027.json).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        seed_path = Path(options["file"])
        if not seed_path.is_file():
            raise CommandError(f"JSON seed file not found: {seed_path}")

        try:
            payload = json.loads(seed_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"Invalid JSON in '{seed_path}': {exc}") from exc

        if not isinstance(payload, dict):
            raise CommandError("Top-level JSON structure must be an object.")

        stats = {
            "events_created": 0,
            "events_updated": 0,
            "areas_created": 0,
            "areas_updated": 0,
            "areas_skipped": 0,
            "strands_created": 0,
            "strands_updated": 0,
            "sub_strands_created": 0,
            "sub_strands_updated": 0,
            "resources_created": 0,
            "resources_updated": 0,
        }

        for event in payload.get("calendar_events") or []:
            title = _clean_str(event.get("title"))
            start_date = _clean_str(event.get("start_date"))
            end_date = _clean_str(event.get("end_date"))
            if not title or not start_date or not end_date:
                continue

            _, created = SchoolCalendarEvent.objects.update_or_create(
                academic_year=_clean_int(event.get("academic_year"), 2027),
                term=_clean_str(event.get("term"), "T1"),
                title=title,
                start_date=start_date,
                end_date=end_date,
                defaults={
                    "event_type": _clean_str(event.get("event_type"), "HOLIDAY"),
                    "blocks_teaching": bool(event.get("blocks_teaching", True)),
                    "notes": _clean_str(event.get("notes")),
                },
            )
            stats["events_created" if created else "events_updated"] += 1

        for area_data in payload.get("curriculum_areas") or []:
            grade_label = _clean_str(area_data.get("grade_label"))
            area_name = _clean_str(area_data.get("name"))
            level_label = _clean_str(area_data.get("level_label"), "Lower Primary")
            if not grade_label or not area_name:
                continue

            # Grade 7 English and Grade 7 Mathematics use dedicated KICD seeders
            if grade_label.lower() == "grade 7" and area_name.lower() in {
                "english",
                "mathematics",
                "math",
                "maths",
            }:
                stats["areas_skipped"] += 1
                continue

            area, area_created = CurriculumArea.objects.update_or_create(
                grade_label=grade_label,
                name=area_name,
                defaults={
                    "level_label": level_label,
                    "is_rationalized": bool(area_data.get("is_rationalized", True)),
                    "curriculum_version": _clean_str(
                        area_data.get("curriculum_version"), "KICD Rationalized"
                    ),
                },
            )
            stats["areas_created" if area_created else "areas_updated"] += 1

            sub_strand_map = {}

            for strand_idx, strand_data in enumerate(area_data.get("strands") or [], start=1):
                strand_title = _clean_str(strand_data.get("title"))
                if not strand_title:
                    continue

                strand, strand_created = CurriculumStrand.objects.update_or_create(
                    area=area,
                    title=strand_title,
                    defaults={
                        "order": _clean_int(strand_data.get("order"), strand_idx),
                    },
                )
                stats["strands_created" if strand_created else "strands_updated"] += 1

                for sub_idx, sub_data in enumerate(strand_data.get("sub_strands") or [], start=1):
                    sub_title = _clean_str(sub_data.get("title"))
                    if not sub_title:
                        continue

                    sub_defaults = {
                        "order": _clean_int(sub_data.get("order"), sub_idx),
                        "learning_outcomes": _clean_str(sub_data.get("learning_outcomes")),
                        "key_inquiry_questions": _clean_str(
                            sub_data.get("key_inquiry_questions")
                        ),
                        "suggested_activities": _clean_str(
                            sub_data.get("suggested_activities")
                        ),
                        "suggested_lessons": max(
                            1, _clean_int(sub_data.get("suggested_lessons"), 4)
                        ),
                    }
                    for attr in (
                        "assessment_methods",
                        "suggested_resources",
                        "non_formal_activities",
                    ):
                        if hasattr(CurriculumSubStrand, attr) and attr in sub_data:
                            sub_defaults[attr] = _clean_str(sub_data.get(attr))

                    sub_strand, sub_created = CurriculumSubStrand.objects.update_or_create(
                        strand=strand,
                        title=sub_title,
                        defaults=sub_defaults,
                    )
                    sub_strand_map[sub_title.lower()] = sub_strand
                    stats[
                        "sub_strands_created" if sub_created else "sub_strands_updated"
                    ] += 1

            for res_data in area_data.get("resources") or []:
                res_title = _clean_str(res_data.get("title"))
                if not res_title:
                    continue

                sub_key = _clean_str(res_data.get("sub_strand_title")).lower()
                linked_sub = sub_strand_map.get(sub_key)

                _, res_created = ReferenceResource.objects.update_or_create(
                    area=area,
                    title=res_title,
                    defaults={
                        "sub_strand": linked_sub,
                        "author_or_publisher": _clean_str(
                            res_data.get("author_or_publisher")
                        ),
                        "resource_type": _clean_str(
                            res_data.get("resource_type"), "TEXTBOOK"
                        ),
                        "notes_content": _clean_str(res_data.get("notes_content")),
                        "url_or_reference": _clean_str(res_data.get("url_or_reference")),
                    },
                )
                stats["resources_created" if res_created else "resources_updated"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                "Seed complete | "
                f"Areas: +{stats['areas_created']}/~{stats['areas_updated']} (skipped {stats['areas_skipped']}) | "
                f"Strands: +{stats['strands_created']}/~{stats['strands_updated']} | "
                f"Sub-strands: +{stats['sub_strands_created']}/~{stats['sub_strands_updated']} | "
                f"Resources: +{stats['resources_created']}/~{stats['resources_updated']} | "
                f"Calendar events: +{stats['events_created']}/~{stats['events_updated']}"
            )
        )