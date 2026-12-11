from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from teachers_app.models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    SchemeOfWork,
    SchemeWeekEntry,
)


class Command(BaseCommand):
    help = "Inspect or remove stale non-KICD curriculum rows and schemes for a given learning area and grade."

    def add_arguments(self, parser):
        parser.add_argument("--area", required=True, help="Learning area name, e.g. Mathematics or English")
        parser.add_argument("--grade", default="Grade 7", help="Grade label, e.g. 'Grade 7'")
        parser.add_argument(
            "--pattern",
            action="append",
            default=[],
            help="Optional title substring filter for stale strands/sub-strands (can repeat).",
        )
        parser.add_argument(
            "--clear-schemes",
            action="store_true",
            default=False,
            help="Delete matching SchemeOfWork records so they regenerate cleanly.",
        )
        parser.add_argument(
            "--reseed",
            action="store_true",
            default=False,
            help="Optional re-seed flag if a seeding helper exists in the codebase.",
        )
        parser.add_argument(
            "--inspect",
            action="store_true",
            default=False,
            help="Print matching areas, strands, sub-strands, and schemes without deleting anything.",
        )

    def handle(self, *args, **options):
        area_name = options["area"].strip()
        grade_label = options["grade"].strip()
        patterns = [p.strip() for p in (options["pattern"] or []) if p.strip()]

        areas = list(
            CurriculumArea.objects.filter(
                name__icontains=area_name,
                grade_label__iexact=grade_label,
            )
        )
        if not areas:
            self.stdout.write(
                self.style.WARNING(
                    f"No CurriculumArea found for area='{area_name}', grade='{grade_label}'."
                )
            )
            return

        area_ids = [a.id for a in areas]
        stale_q = Q(title__icontains="Grade 9") | Q(title__icontains="—")
        for pat in patterns:
            stale_q |= Q(title__icontains=pat)

        all_strands = CurriculumStrand.objects.filter(area_id__in=area_ids)
        all_subs = CurriculumSubStrand.objects.filter(strand__area_id__in=area_ids)
        all_schemes = SchemeOfWork.objects.filter(area_id__in=area_ids)

        sub_qs = all_subs.filter(stale_q)
        strand_qs = all_strands.filter(stale_q)
        entry_qs = SchemeWeekEntry.objects.filter(scheme__area_id__in=area_ids).filter(
            Q(sub_strand__in=sub_qs) | Q(sub_strand__strand__in=strand_qs)
        )

        if options["inspect"]:
            self.stdout.write(f"Areas: {[(a.id, a.name, a.grade_label) for a in areas]}")
            self.stdout.write(f"Total strands: {all_strands.count()}, Total sub-strands: {all_subs.count()}, Schemes: {all_schemes.count()}")
            self.stdout.write("Sample strands:", )
            for s in all_strands[:20]:
                self.stdout.write(f"  - Strand [{s.id}]: {s.title}")
            self.stdout.write(f"Matched stale strands: {strand_qs.count()}, matched stale sub-strands: {sub_qs.count()}")
            return

        with transaction.atomic():
            deleted_entries, _ = entry_qs.delete()
            deleted_subs, _ = sub_qs.delete()
            deleted_strands, _ = strand_qs.delete()

            deleted_schemes = 0
            if options["clear_schemes"]:
                deleted_schemes, _ = all_schemes.delete()

            reseeded_count = 0
            if options["reseed"]:
                seed_fn = self._find_seed_function()
                if seed_fn:
                    for area in areas:
                        seed_fn(area)
                        reseeded_count += 1
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            "No seeding helper function found; skipped automatic re-seed."
                        )
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"[{area_name} | {grade_label}] deleted entries={deleted_entries}, "
                f"subs={deleted_subs}, strands={deleted_strands}, "
                f"schemes={deleted_schemes}, reseeded={reseeded_count}"
            )
        )

    def _find_seed_function(self):
        candidates = [
            ("teachers_app.views", "seed_default_strands_for_area"),
            ("teachers_app.planning_views", "_seed_default_strands_for_area"),
            ("teachers_app.planning_views", "seed_default_strands_for_area"),
        ]
        for module_path, attr_name in candidates:
            try:
                mod = __import__(module_path, fromlist=[attr_name])
                fn = getattr(mod, attr_name, None)
                if callable(fn):
                    return fn
            except Exception:
                continue
        return None