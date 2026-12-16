import json
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
)


def _infer_level_label(grade_label: str) -> str:
    normalized = (grade_label or "").strip().lower()
    if normalized in {"pp1", "pp2", "grade 1", "grade 2", "grade 3"}:
        return "Early Years"
    if normalized in {"grade 4", "grade 5", "grade 6"}:
        return "Middle School"
    if normalized in {"grade 7", "grade 8", "grade 9"}:
        return "Junior School"
    return "Competency-Based Curriculum"


def _parse_leading_int(value: str, fallback: int) -> int:
    match = re.search(r"\d+", str(value or ""))
    return int(match.group()) if match else fallback


def _to_text(val) -> str:
    if isinstance(val, list):
        return "\n".join(str(x).strip() for x in val if str(x).strip())
    return str(val or "").strip()


class Command(BaseCommand):
    help = "Import KICD sub-strand records from a JSONL file into CurriculumArea, CurriculumStrand, and CurriculumSubStrand."

    def add_arguments(self, parser):
        parser.add_argument("jsonl_path", type=str, help="Path to the .jsonl extraction file")
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate and count records without writing to the database.",
        )

    def handle(self, *args, **options):
        path = Path(options["jsonl_path"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")

        rows = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                rows.append((line_no, json.loads(line)))
            except json.JSONDecodeError as exc:
                raise CommandError(f"Invalid JSON on line {line_no}: {exc}") from exc

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS(f"Dry run OK: {len(rows)} JSONL records parsed."))
            return

        area_count = 0
        strand_count = 0
        sub_strand_count = 0

        with transaction.atomic():
            for line_no, item in rows:
                grade_label = str(item.get("grade") or "").strip()
                area_name = str(item.get("learning_area") or "").strip()
                strand_title = str(item.get("strand_title") or "").strip()
                sub_title = str(item.get("sub_strand_title") or "").strip()

                if not grade_label or not area_name or not strand_title or not sub_title:
                    raise CommandError(
                        f"Line {line_no} missing required grade/learning_area/strand_title/sub_strand_title: {item}"
                    )

                level_label = str(item.get("level_label") or "").strip() or _infer_level_label(grade_label)
                area, created_area = CurriculumArea.objects.update_or_create(
                    grade_label=grade_label,
                    name=area_name,
                    defaults={
                        "level_label": level_label,
                        "is_rationalized": True,
                        "curriculum_version": "KICD Rationalized",
                    },
                )
                if created_area:
                    area_count += 1

                strand_order = _parse_leading_int(item.get("strand_number", ""), 1)
                strand, created_strand = CurriculumStrand.objects.update_or_create(
                    area=area,
                    title=strand_title,
                    defaults={"order": strand_order},
                )
                if created_strand:
                    strand_count += 1

                sub_order = _parse_leading_int(item.get("sub_strand_number", ""), 1)
                suggested_lessons = max(1, int(item.get("suggested_lessons") or 4))

                _, created_sub = CurriculumSubStrand.objects.update_or_create(
                    strand=strand,
                    title=sub_title,
                    defaults={
                        "order": sub_order,
                        "learning_outcomes": _to_text(item.get("learning_outcomes")),
                        "key_inquiry_questions": _to_text(item.get("key_inquiry_questions")),
                        "suggested_activities": _to_text(item.get("suggested_activities")),
                        "assessment_methods": _to_text(item.get("assessment_methods")),
                        "suggested_resources": _to_text(item.get("suggested_resources")),
                        "non_formal_activities": _to_text(item.get("non_formal_activities")),
                        "suggested_lessons": suggested_lessons,
                    },
                )
                if created_sub:
                    sub_strand_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {len(rows)} rows | New areas: {area_count}, "
                f"New strands: {strand_count}, New sub-strands: {sub_strand_count}"
            )
        )