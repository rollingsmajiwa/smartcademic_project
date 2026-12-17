"""PDF and Word exports for schemes, lesson plans, records of work and progress."""

from io import BytesIO

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Inches, Pt

from admin_app.models import StudentProfile

from .models import LearnerProgress, LessonPlan, RecordOfWork
from .planning_api import (
    PANEL_STATUS,
    TERMS,
    ToolsView,
    number,
    own_schemes,
    progress_key,
    scheme_data,
    scheme_filters,
)
from .services.pdf_exporter import build_grid_pdf_bytes
from .views import _student_display_name

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def make_docx(title, headers, rows, col_weights, landscape, admin_rows, teacher_details):
    doc = Document()
    doc.styles["Normal"].font.size = Pt(9)
    page = doc.sections[0]
    if landscape:
        page.orientation = WD_ORIENT.LANDSCAPE
        page.page_width, page.page_height = page.page_height, page.page_width
    page.left_margin = page.right_margin = Inches(0.5)

    doc.add_heading(title, level=1)
    for label, value in admin_rows + teacher_details:
        line = doc.add_paragraph()
        line.add_run(f"{label}: ").bold = True
        line.add_run(str(value))

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for row in rows:
        table.add_row()
    usable = page.page_width - page.left_margin - page.right_margin
    for r, values in enumerate([headers] + rows):
        for cell, value, weight in zip(table.rows[r].cells, values, col_weights):
            cell.width = int(usable * weight / sum(col_weights))
            cell.text = str(value)
            if r == 0:
                cell.paragraphs[0].runs[0].bold = True

    out = BytesIO()
    doc.save(out)
    return out.getvalue()


DEFAULT_ASSESSMENT = ["Rubrics", "Observation Schedules", "Checklists", "Oral & Written Tests"]


def default_resources(area):
    """The same stand-in text the panel shows when nothing is saved."""
    name = area.name.replace("Pre-Technical Studies", "Pretech. Studies")
    return [
        "Digital Devices, Print / Audio-Visual Media",
        "Manilla Papers, Charts, Realia / Models",
        f"Approved {area.grade_label} {name} Learner's Book & Teacher's Guide",
    ]


def bullets(items):
    return "\n".join(f"• {item}" for item in items)


def header_details(params, scheme=None, teacher=None):
    teacher = teacher or getattr(scheme, "teacher", None)
    name = params.get("teacher_name") or (
        (teacher.name or teacher.user.get_full_name()) if teacher else ""
    )
    return [
        ("Name", name),
        ("TSC", params.get("tsc_number") or getattr(teacher, "tsc_number", "")),
        ("Gender", params.get("gender") or getattr(scheme, "teacher_gender", "")),
    ]


def selection_rows(params):
    return [
        ("School", params.get("school_name") or "Ngegu Primary & Junior School"),
        ("Learning Area", params.get("area_name", "")),
        ("Grade", params.get("grade_label", "")),
        ("Term", TERMS.get(params.get("term"), params.get("term", ""))),
        ("Year", params.get("academic_year", "")),
    ]


class ExportView(ToolsView):
    """Subclasses return the table; this turns it into a PDF or Word file."""

    filename = "document"

    def get(self, request, kind, pk=None):
        parts = self.build(request, pk)
        title = request.query_params.get("title") or parts["title"]
        parts["title"] = title
        if kind == "pdf":
            content, content_type = build_grid_pdf_bytes(**parts), "application/pdf"
            extension = "pdf"
        else:
            content, content_type, extension = make_docx(**parts), DOCX_TYPE, "docx"
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{self.filename}.{extension}"'
        return response


class SchemeExport(ExportView):
    filename = "scheme_of_work"

    def build(self, request, pk):
        params = request.query_params
        scheme = get_object_or_404(own_schemes(request.user), pk=pk)
        rows = []
        for e in scheme_data(scheme)["entries"]:
            if e.get("is_holiday_or_break"):
                rows.append([str(e["week_number"]), "", e["break_label"]] + [""] * 7)
                continue
            rows.append([
                str(e["week_number"]), str(e["lesson_number"]), e["strand_title"],
                e["sub_strand_title"], e["specific_learning_outcomes"],
                e["learning_experiences"], e["key_inquiry_questions"],
                bullets(e["reference_resources"] or default_resources(scheme.area)),
                e["assessment_method"].strip() or bullets(DEFAULT_ASSESSMENT),
                e["reflection"],
            ])
        return {
            "title": scheme.title,
            "headers": ["Wk", "LSN", "Strand", "Sub-strand", "Learning Outcomes",
                        "Learning Experiences", "Key Inquiry Qs", "Resources",
                        "Assessment", "Reflection"],
            "rows": rows,
            "col_weights": [0.45, 0.45, 1.2, 1.2, 2.3, 2.0, 1.2, 1.25, 1.15, 1.5],
            "landscape": True,
            "admin_rows": [
                ("School", params.get("school_name") or scheme.school_name),
                ("Learning Area", scheme.area.name),
                ("Grade", scheme.area.grade_label),
                ("Term", scheme.term),
                ("Year", str(scheme.year)),
            ],
            "teacher_details": header_details(params, scheme=scheme),
        }


class LessonPlanExport(ExportView):
    filename = "lesson_plan"

    def build(self, request, pk):
        params = request.query_params
        p = get_object_or_404(
            LessonPlan, pk=pk, scheme_entry__scheme__in=own_schemes(request.user)
        )
        area = p.scheme_entry.scheme.area
        return {
            "title": f"Lesson Plan - {p.sub_strand.title}",
            "headers": ["Section", "Details"],
            "rows": [
                ["Strand", p.sub_strand.strand.title],
                ["Sub-strand", p.sub_strand.title],
                ["Learning Outcomes", p.lesson_learning_outcomes],
                ["Key Inquiry Question", p.key_inquiry_question],
                ["Learning Resources", p.learning_resources],
                ["Introduction", p.introduction],
                ["Lesson Development", p.lesson_development],
                ["Conclusion", p.conclusion],
                ["Extended Activity", p.extended_activity],
                ["Reflection", p.reflection],
            ],
            "col_weights": [1.4, 4.6],
            "landscape": False,
            "admin_rows": [
                ("School", params.get("school_name") or p.school_name),
                ("Learning Area", area.name),
                ("Grade", area.grade_label),
                ("Date and Time", f"{p.lesson_date} | {p.time_slot}"),
                ("Term", f"{p.term} {p.year}"),
                ("Roll", f"Boys {p.boys_count}, Girls {p.girls_count}, Total {p.total_learners}"),
            ],
            "teacher_details": header_details(params, teacher=p.teacher),
        }


class RecordExport(ExportView):
    filename = "records_of_work"

    def build(self, request, pk):
        params = request.query_params
        records = list(
            RecordOfWork.objects.filter(
                scheme__in=own_schemes(request.user), **scheme_filters(params, "scheme__")
            ).select_related("teacher__user", "sub_strand")
        )
        return {
            "title": "Record of Work",
            "headers": ["Wk", "LSN", "Date Taught", "Sub-strand", "Status",
                        "Work Covered", "Remarks"],
            "rows": [
                [str(r.week_number), str(r.lesson_number), str(r.date_taught),
                 r.sub_strand.title, PANEL_STATUS.get(r.status, r.status).replace("_", " ").title(),
                 r.work_covered, r.remarks]
                for r in records
            ],
            "col_weights": [0.45, 0.45, 1.0, 1.6, 1.1, 2.4, 2.4],
            "landscape": True,
            "admin_rows": selection_rows(params),
            "teacher_details": header_details(
                params, teacher=records[0].teacher if records else None
            ),
        }


class ProgressExport(ExportView):
    filename = "learner_progress"

    def build(self, request, pk):
        params = request.query_params
        students = StudentProfile.objects.filter(
            classroom_id=number(params.get("classroom"), "Class")
        ).select_related("user").order_by("admission_number")
        saved = {
            p.student_id: p
            for p in LearnerProgress.objects.filter(student__in=students, **progress_key(params))
        }
        rows = []
        for s in students:
            p = saved.get(s.id)
            score = "" if not p or p.score_percent is None else f"{p.score_percent:g}"
            rows.append([
                str(s.admission_number), _student_display_name(s),
                p.rating if p else "", score, p.teacher_comment if p else "",
            ])
        return {
            "title": "Learner Progress",
            "headers": ["Adm No", "Learner", "CBC Level", "Score (%)", "Teacher Comment"],
            "rows": rows,
            "col_weights": [0.9, 2.0, 0.8, 0.8, 3.0],
            "landscape": False,
            "admin_rows": selection_rows(params),
            "teacher_details": header_details(params),
        }


urlpatterns = []
for kind in ("pdf", "docx"):
    for route, view in (
        (f"schemes/<int:pk>/export-{kind}/", SchemeExport),
        (f"lesson-plans/<int:pk>/export-{kind}/", LessonPlanExport),
        (f"records-of-work/export-{kind}/", RecordExport),
        (f"learner-progress/export-{kind}/", ProgressExport),
    ):
        urlpatterns.append(path(route, view.as_view(), {"kind": kind}))