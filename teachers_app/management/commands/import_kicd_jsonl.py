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


def _normalize_grade_label(raw: str) -> str:
    cleaned = re.sub(r"\s+", " ", str(raw or "").strip())
    low = cleaned.lower()
    if low in {"pp1", "pp2"}:
        return low.upper()
    match = re.fullmatch(r"grade\s*([1-9])", low)
    if match:
        return f"Grade {match.group(1)}"
    return cleaned


def _infer_level_label(grade_label: str) -> str:
    normalized = grade_label.strip().lower()
    if normalized in {"pp1", "pp2", "grade 1", "grade 2", "grade 3"}:
        return "Early Years"
    if normalized in {"grade 4", "grade 5", "grade 6"}:
        return "Middle School"
    if normalized in {"grade 7", "grade 8", "grade 9"}:
        return "Junior School"
    return "Competency-Based Curriculum"


def _parse_leading_int(value, fallback: int) -> int:
    if value is None or isinstance(value, bool):
        return fallback
    match = re.search(r"\d+", str(value))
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
            "--grade",
            type=str,
            help="Optional grade filter (e.g. 'Grade 9'); aborts if rows contain another grade.",
        )
        parser.add_argument(
            "--no-overwrite",
            action="store_true",
            help="Create missing sub-strands only; leave existing CurriculumSubStrand rows untouched.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate and count records without writing to the database.",
        )

    def handle(self, *args, **options):
        path = Path(options["jsonl_path"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")

        expected_grade = _normalize_grade_label(options["grade"]) if options.get("grade") else None
        no_overwrite = bool(options["no_overwrite"])

        rows = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise CommandError(f"Invalid JSON on line {line_no}: {exc}") from exc
            if not isinstance(item, dict):
                raise CommandError(f"Line {line_no} must be a JSON object.")
            rows.append((line_no, item))

        if options["dry_run"]:
            grades = sorted({_normalize_grade_label(r.get("grade")) for _, r in rows if r.get("grade")})
            self.stdout.write(
                self.style.SUCCESS(f"Dry run OK: {len(rows)} JSONL records parsed (grades={grades}).")
            )
            return

        area_count = 0
        strand_count = 0
        sub_strand_count = 0
        sub_strand_skipped = 0
        touched_areas = {}

        with transaction.atomic():
            for line_no, item in rows:
                grade_label = _normalize_grade_label(item.get("grade") or "")
                area_name = re.sub(r"\s+", " ", str(item.get("learning_area") or "").strip())
                strand_title = re.sub(r"\s+", " ", str(item.get("strand_title") or "").strip())
                sub_title = re.sub(r"\s+", " ", str(item.get("sub_strand_title") or "").strip())

                if not grade_label or not area_name or not strand_title or not sub_title:
                    raise CommandError(
                        f"Line {line_no} missing required grade/learning_area/strand_title/sub_strand_title."
                    )
                if expected_grade and grade_label != expected_grade:
                    raise CommandError(
                        f"Line {line_no} grade {grade_label!r} does not match --grade {expected_grade!r}."
                    )

                area_qs = CurriculumArea.objects.filter(grade_label=grade_label, name=area_name)
                if area_qs.count() > 1:
                    ids = list(area_qs.values_list("id", flat=True))
                    raise CommandError(
                        f"Duplicate CurriculumArea rows for ({grade_label!r}, {area_name!r}): {ids}"
                    )

                level_label = str(item.get("level_label") or "").strip() or _infer_level_label(grade_label)
                area_defaults = {
                    "level_label": level_label,
                    "is_rationalized": True,
                    "curriculum_version": "KICD Rationalized",
                }
                if no_overwrite:
                    area, created_area = CurriculumArea.objects.get_or_create(
                        grade_label=grade_label,
                        name=area_name,
                        defaults=area_defaults,
                    )
                else:
                    area, created_area = CurriculumArea.objects.update_or_create(
                        grade_label=grade_label,
                        name=area_name,
                        defaults=area_defaults,
                    )
                if created_area:
                    area_count += 1
                touched_areas[(grade_label, area_name)] = area.id

                strand_order = _parse_leading_int(item.get("strand_number"), 1)
                if no_overwrite:
                    strand, created_strand = CurriculumStrand.objects.get_or_create(
                        area=area,
                        title=strand_title,
                        defaults={"order": strand_order},
                    )
                else:
                    strand, created_strand = CurriculumStrand.objects.update_or_create(
                        area=area,
                        title=strand_title,
                        defaults={"order": strand_order},
                    )
                if created_strand:
                    strand_count += 1

                sub_order = _parse_leading_int(item.get("sub_strand_number"), 1)
                suggested_lessons = max(1, _parse_leading_int(item.get("suggested_lessons"), 4))
                sub_defaults = {
                    "order": sub_order,
                    "learning_outcomes": _to_text(item.get("learning_outcomes")),
                    "key_inquiry_questions": _to_text(item.get("key_inquiry_questions")),
                    "suggested_activities": _to_text(item.get("suggested_activities")),
                    "assessment_methods": _to_text(item.get("assessment_methods")),
                    "suggested_resources": _to_text(item.get("suggested_resources")),
                    "non_formal_activities": _to_text(item.get("non_formal_activities")),
                    "suggested_lessons": suggested_lessons,
                }

                if no_overwrite:
                    _, created_sub = CurriculumSubStrand.objects.get_or_create(
                        strand=strand,
                        title=sub_title,
                        defaults=sub_defaults,
                    )
                    if not created_sub:
                        sub_strand_skipped += 1
                else:
                    _, created_sub = CurriculumSubStrand.objects.update_or_create(
                        strand=strand,
                        title=sub_title,
                        defaults=sub_defaults,
                    )
                if created_sub:
                    sub_strand_count += 1

        summary = ", ".join(f"{g} {n}=#{aid}" for (g, n), aid in sorted(touched_areas.items()))
        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {len(rows)} rows | New areas: {area_count}, "
                f"New strands: {strand_count}, New sub-strands: {sub_strand_count}, "
                f"Skipped existing sub-strands: {sub_strand_skipped} | Areas: {summary}"
            )
        )