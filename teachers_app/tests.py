from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from admin_app.models import Classroom
from .models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    LessonPlan,
    RecordOfWork,
    SchemeOfWork,
    SchemeWeekEntry,
    Teacher,
)
from .services.lesson_plan_builder import build_lesson_plan_from_entry


class AcademicPlanningWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="teacher_ngegu",
            password="StrongPassword123!",
            first_name="Jane",
            last_name="Mwangi",
        )
        self.teacher = Teacher.objects.create(
            user=self.user,
            tsc_number="TSC-900123",
            department="STEM",
            name="Jane Mwangi",
        )
        self.classroom = Classroom.objects.create(name="Grade 7 East")
        self.other_classroom = Classroom.objects.create(name="Grade 7 West")

        self.area = CurriculumArea.objects.create(
            level_label="Junior School",
            grade_label="Grade 7",
            name="Integrated Science",
        )
        self.strand = CurriculumStrand.objects.create(
            area=self.area,
            order=1,
            title="Scientific Investigation",
        )
        self.sub_strand = CurriculumSubStrand.objects.create(
            strand=self.strand,
            order=1,
            title="Laboratory Safety",
            suggested_lessons=3,
        )

        self.start_date = date(2026, 5, 4)
        self.scheme = SchemeOfWork.objects.create(
            teacher=self.teacher,
            classroom=self.classroom,
            area=self.area,
            title="Grade 7 Integrated Science Scheme",
            school_name="Ngegu Primary & Junior School",
            teacher_gender="Female",
            term="Term 2",
            year=2026,
            start_date=self.start_date,
            end_date=self.start_date + timedelta(weeks=2),
            lessons_per_week=5,
        )

        self.entry = SchemeWeekEntry.objects.create(
            scheme=self.scheme,
            week_number=1,
            lesson_number=1,
            week_start_date=self.start_date,
            sub_strand=self.sub_strand,
            knowledge_outcome="Identify common laboratory hazards",
            skill_outcome="Demonstrate safe handling of glassware",
            attitude_outcome="Show responsibility during practical work",
            learning_experiences="Group discussion and safety inspection",
            key_inquiry_questions="Why are safety rules vital in a laboratory?",
            assessment_methods="Observation checklist",
        )

        self.lesson_plan = build_lesson_plan_from_entry(
            self.entry,
            school_name=self.scheme.school_name,
            time_slot="08.00 - 08.40 am",
            boys_count=18,
            girls_count=20,
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_ksa_outcome_formatting_and_three_item_limit(self):
        self.assertIn("a) Identify common laboratory hazards.", self.entry.specific_learning_outcomes)
        self.assertIn("b) Demonstrate safe handling of glassware.", self.entry.specific_learning_outcomes)
        self.assertIn("c) Show responsibility during practical work.", self.entry.specific_learning_outcomes)

        invalid_entry = SchemeWeekEntry(
            scheme=self.scheme,
            week_number=1,
            lesson_number=2,
            week_start_date=self.start_date,
            sub_strand=self.sub_strand,
            specific_learning_outcomes=(
                "a) First outcome.\n"
                "b) Second outcome.\n"
                "c) Third outcome.\n"
                "d) Fourth outcome should fail."
            ),
        )
        with self.assertRaises(ValidationError):
            invalid_entry.full_clean()

    def test_reflection_syncs_to_record_of_work(self):
        self.assertFalse(hasattr(self.entry, "record_of_work"))

        self.entry.reflection = "Learners followed safety rules well; two needed extra guidance."
        self.entry.save()

        record = RecordOfWork.objects.filter(scheme_entry=self.entry).first()
        self.assertIsNotNone(record)
        self.assertEqual(record.reflection, self.entry.reflection)
        self.assertEqual(record.term, self.scheme.term)
        self.assertEqual(record.year, self.scheme.year)
        self.assertEqual(record.classroom_id, self.scheme.classroom_id)

    def test_scheme_updates_propagate_to_lesson_plan_and_record_of_work(self):
        RecordOfWork.objects.create(
            scheme=self.scheme,
            scheme_entry=self.entry,
            lesson_plan=self.lesson_plan,
            teacher=self.teacher,
            classroom=self.classroom,
            sub_strand=self.sub_strand,
            week_number=1,
            lesson_number=1,
            term=self.scheme.term,
            year=self.scheme.year,
            date_taught=self.start_date,
            status="COVERED",
            work_covered="Laboratory safety rules and hazard signs",
            reflection="Lesson went smoothly.",
        )

        self.scheme.school_name = "Ngegu Primary & Junior School (Main)"
        self.scheme.teacher_gender = "F"
        self.scheme.term = "Term 3"
        self.scheme.classroom = self.other_classroom
        self.scheme.save()

        self.lesson_plan.refresh_from_db()
        record = RecordOfWork.objects.get(scheme_entry=self.entry)

        self.assertEqual(self.lesson_plan.school_name, "Ngegu Primary & Junior School (Main)")
        self.assertEqual(self.lesson_plan.term, "Term 3")
        self.assertEqual(self.lesson_plan.classroom_id, self.other_classroom.id)

        self.assertEqual(record.term, "Term 3")
        self.assertEqual(record.classroom_id, self.other_classroom.id)

    def test_pdf_export_endpoints_return_pdf_bytes_and_header_fields(self):
        RecordOfWork.objects.create(
            scheme=self.scheme,
            scheme_entry=self.entry,
            lesson_plan=self.lesson_plan,
            teacher=self.teacher,
            classroom=self.classroom,
            sub_strand=self.sub_strand,
            week_number=1,
            lesson_number=1,
            term=self.scheme.term,
            year=self.scheme.year,
            date_taught=self.start_date,
            status="COVERED",
            work_covered="Laboratory safety rules",
            reflection="Good participation.",
        )

        endpoints = [
            reverse("scheme-of-work-export-scheme", kwargs={"pk": self.scheme.pk}),
            reverse("scheme-of-work-weekly-bundle-pdf", kwargs={"pk": self.scheme.pk}),
            reverse("lesson-plan-export-lesson-plan", kwargs={"pk": self.lesson_plan.pk}),
            reverse("record-of-work-export-records"),
        ]

        expected_snippets = [
            b"Ngegu Primary & Junior School",
            b"Term 2",
            b"Jane Mwangi",
        ]

        for url in endpoints:
            response = self.client.get(url)
            self.assertEqual(
                response.status_code, status.HTTP_200_OK, msg=f"Failed on {url}"
            )
            self.assertEqual(
                response["Content-Type"],
                "application/pdf",
                msg=f"Bad content-type on {url}",
            )
            self.assertTrue(
                response.content.startswith(b"%PDF"),
                msg=f"Missing PDF header on {url}",
            )
            for snippet in expected_snippets:
                self.assertIn(
                    snippet,
                    response.content,
                    msg=f"Missing {snippet!r} in PDF output from {url}",
                )

        # Also verify scheme export reflects teacher_gender when included in header
        scheme_response = self.client.get(
            reverse("scheme-of-work-export-scheme", kwargs={"pk": self.scheme.pk})
        )
        self.assertIn(b"Female", scheme_response.content)