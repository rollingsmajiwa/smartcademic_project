"""
Fill the lesson bank using the AI (done once per grade and subject, then reviewed).

    python manage.py build_lesson_bank                       # every grade and subject
    python manage.py build_lesson_bank --grade "Grade 7"     # one grade
    python manage.py build_lesson_bank --grade "Grade 7" --subject English
    python manage.py build_lesson_bank --max-calls 6         # stop after 6 AI calls
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from teachers_app.models import CurriculumArea, CurriculumSubStrand, LessonDesign
from teachers_app.services.lesson_designer import DesignError, batches, design_batch


def lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


class Command(BaseCommand):
    help = "Create the unique lessons of each grade and subject, ready for review."

    def add_arguments(self, parser):
        parser.add_argument("--grade")
        parser.add_argument("--subject")
        parser.add_argument("--max-calls", type=int, default=0,
                            help="Stop after this many AI calls in total (0 = no limit)")
        parser.add_argument("--approve", action="store_true",
                            help="Approve the new lessons straight away")

    def handle(self, *args, **options):
        areas = CurriculumArea.objects.all().order_by("grade_label", "name")
        if options["grade"]:
            areas = areas.filter(grade_label__iexact=options["grade"])
        if options["subject"]:
            areas = areas.filter(name__iexact=options["subject"])

        self.calls = 0
        for area in areas:
            if not self.build_area(area, options):
                self.stdout.write("Stopped. Run the command again to continue; finished work is saved.")
                return
        self.stdout.write(self.style.SUCCESS(f"Finished. {self.calls} AI call(s) used."))

    def build_area(self, area, options):
        """Returns False when the run should stop (limit reached or AI problem)."""
        subs = (
            CurriculumSubStrand.objects.filter(strand__area=area)
            .select_related("strand")
            .order_by("strand__order", "strand__id", "order", "id")
        )
        pending = []
        for sub in subs:
            needed = max(1, sub.suggested_lessons or 1)
            if sub.lesson_designs.count() < needed:
                pending.append({
                    "key": sub.id, "title": sub.title, "count": needed,
                    "grade": area.grade_label, "area": area.name, "strand": sub.strand.title,
                    "outcomes": sub.learning_outcomes, "activities": sub.suggested_activities,
                    "resources": lines(sub.suggested_resources),
                    "assessment": lines(sub.assessment_methods),
                })
        if not pending:
            return True  # already done, or no curriculum loaded

        label = f"{area.grade_label} {area.name}"
        for attempt in range(3):
            retry = []
            for batch in batches(pending):
                if options["max_calls"] and self.calls >= options["max_calls"]:
                    return False
                try:
                    good, failed = design_batch(batch, attempt)
                except DesignError as exc:
                    self.stderr.write(str(exc))
                    return False
                self.calls += 1
                retry += failed
                self.save(good, options["approve"])
                self.stdout.write(f"{label}: saved {len(good)} sub-strand(s) (call {self.calls}).")
            pending = retry
            if not pending:
                return True
        names = ", ".join(j["title"] for j in pending[:3])
        self.stderr.write(f"{label}: no unique lessons from the AI for {names}. Run again to retry.")
        return True  # carry on with the next subject

    def save(self, good, approved):
        with transaction.atomic():
            for key, lessons in good.items():
                LessonDesign.objects.filter(sub_strand_id=key).delete()
                LessonDesign.objects.bulk_create([
                    LessonDesign(
                        sub_strand_id=key, lesson_index=i,
                        knowledge=l["knowledge"].strip(), skill=l["skill"].strip(),
                        attitude=l["attitude"].strip(),
                        key_inquiry_question=l["key_inquiry_question"].strip(),
                        experiences="\n".join(x.strip() for x in l["experiences"] if x.strip()),
                        resources="\n".join(x.strip() for x in l["resources"] if x.strip()),
                        assessment="\n".join(x.strip() for x in l["assessment"] if x.strip()),
                        approved=approved,
                    )
                    for i, l in enumerate(lessons)
                ])