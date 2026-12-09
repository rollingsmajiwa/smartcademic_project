from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_app.models import Classroom, StudentProfile
from .ai_service import generate_lesson_plan_draft
from .models import (
    CurriculumArea,
    CurriculumStrand,
    CurriculumSubStrand,
    LearnerProgressRecord,
    LessonPlan,
    RecordOfWorkEntry,
    ReferenceResource,
    SchemeOfWork,
    SchemeWeekEntry,
    SchoolCalendarEvent,
    Teacher,
)
from .serializers import (
    CurriculumAreaSerializer,
    LearnerProgressRecordSerializer,
    LessonPlanSerializer,
    RecordOfWorkEntrySerializer,
    SchemeOfWorkSerializer as BaseSchemeOfWorkSerializer,
    SchemeWeekEntrySerializer,
    SchoolCalendarEventSerializer,
)

# Standardized KICD Rationalized CBC learning areas and weekly lesson counts
RATIONALIZED_CBC_CURRICULUM = {
    "Pre-Primary": {
        "areas": [
            {"name": "Language Activities", "lessons_per_week": 5},
            {"name": "Mathematical Activities", "lessons_per_week": 5},
            {"name": "Environmental Activities", "lessons_per_week": 5},
            {"name": "Creative Activities", "lessons_per_week": 6},
            {"name": "Religious Education Activities", "lessons_per_week": 3},
        ],
        "default_strands": [
            (
                "Thematic Learning & Foundational Skills",
                [
                    (
                        "Listening, Speaking, Pre-Reading & Emergent Writing",
                        "Listen actively, speak in clear sentences, and demonstrate readiness for reading and writing.",
                        "How do we talk about people, objects, and activities around us?",
                        "Picture talk, storytelling, rhymes, oral games, and tracing activities.",
                        2,
                    ),
                    (
                        "Numbers, Measurement, Environment & Creative Expression",
                        "Count and sort everyday items, care for immediate surroundings, and create through art, music, and play.",
                        "How do we count, care for our space, and express ourselves creatively?",
                        "Counting objects, sorting, nature observation, singing, drawing, and outdoor play.",
                        2,
                    ),
                ],
            ),
        ],
    },
    "Lower Primary": {
        "areas": [
            {"name": "Indigenous Language Activities", "lessons_per_week": 2},
            {"name": "Kiswahili Language Activities / KSL", "lessons_per_week": 4},
            {"name": "English Language Activities", "lessons_per_week": 5},
            {"name": "Mathematical Activities", "lessons_per_week": 5},
            {"name": "Environmental Activities", "lessons_per_week": 4},
            {"name": "Creative Activities", "lessons_per_week": 7},
            {"name": "Religious Education Activities", "lessons_per_week": 3},
        ],
        "default_strands": [
            (
                "Foundational Literacy, Numeracy & Integrated Environment",
                [
                    (
                        "Phonics, Vocabulary, Reading Fluency & Simple Writing",
                        "Recognize letter-sound patterns, build everyday vocabulary, and read and write short texts.",
                        "How do we read, write, and share ideas clearly?",
                        "Sound/word drills, guided reading, paired talk, and short sentence writing.",
                        2,
                    ),
                    (
                        "Whole Numbers, Basic Operations & Everyday Measurement",
                        "Read and write numbers, add and subtract accurately, and measure length, mass, capacity, and time.",
                        "How do we use numbers and measurement in daily activities?",
                        "Practical counting, number games, hands-on measurement, and simple problems.",
                        2,
                    ),
                    (
                        "Environmental Care, Hygiene, Nutrition & Creative Activities",
                        "Maintain personal hygiene, practice safe nutrition and environmental care, and perform creative/movement tasks.",
                        "How do clean habits, safe environments, and creative activities support healthy living?",
                        "Hygiene routines, environmental walk, drawing, singing, and movement activities.",
                        2,
                    ),
                ],
            ),
        ],
    },
    "Upper Primary": {
        "areas": [
            {"name": "English", "lessons_per_week": 5},
            {"name": "Kiswahili / Kenyan Sign Language", "lessons_per_week": 4},
            {"name": "Mathematics", "lessons_per_week": 5},
            {"name": "Science and Technology", "lessons_per_week": 4},
            {"name": "Agriculture and Nutrition", "lessons_per_week": 4},
            {"name": "Social Studies", "lessons_per_week": 3},
            {"name": "Creative Arts", "lessons_per_week": 6},
            {"name": "Religious Education", "lessons_per_week": 3},
        ],
        "default_strands": [
            (
                "Core Concepts, Practical Skills & Inquiry",
                [
                    (
                        "Key Concepts, Structured Inquiry & Problem Solving",
                        "Explain key concepts, carry out guided investigations, and solve everyday problems accurately.",
                        "How can we investigate and apply this learning area to real-life situations?",
                        "Group inquiry, practical demonstrations, guided exercises, and peer discussion.",
                        2,
                    ),
                    (
                        "Applied Competencies, Values & Responsible Citizenship",
                        "Apply rationalized learning outcomes with safe practices, ethical values, and teamwork.",
                        "How do we apply what we learn responsibly in our school and community?",
                        "Practical tasks, role play, portfolio work, and formative reflection.",
                        2,
                    ),
                ],
            ),
        ],
    },
    "Junior School": {
        "areas": [
            {"name": "English", "lessons_per_week": 5},
            {"name": "Kiswahili / Kenyan Sign Language", "lessons_per_week": 4},
            {"name": "Mathematics", "lessons_per_week": 5},
            {"name": "Integrated Science", "lessons_per_week": 5},
            {"name": "Pre-Technical Studies", "lessons_per_week": 4},
            {"name": "Agriculture and Nutrition", "lessons_per_week": 4},
            {"name": "Social Studies", "lessons_per_week": 4},
            {"name": "Creative Arts and Sports", "lessons_per_week": 5},
            {"name": "Religious Education", "lessons_per_week": 4},
        ],
        "default_strands": [
            (
                "Core Strands, Analysis & Applied Competencies",
                [
                    (
                        "Foundational Principles, Analysis & Practical Inquiry",
                        "Analyze core principles, follow safe procedures, and interpret findings accurately.",
                        "How do core principles and structured inquiry address real-world tasks?",
                        "Guided investigation, practical work, analytical tasks, and group discussion.",
                        2,
                    ),
                    (
                        "Applied Skills, Innovation & Core Competencies",
                        "Design and complete practical tasks demonstrating critical thinking, communication, and integrity.",
                        "How can we apply these skills effectively and responsibly in everyday life?",
                        "Project/practical activity, structured problem solving, and formative review.",
                        2,
                    ),
                ],
            ),
        ],
    },
}

AREA_SPECIFIC_STRANDS = {
    "integrated science": [
        (
            "Scientific Investigation & Matter",
            [
                (
                    "Introduction to Integrated Science, Laboratory Safety & Mixtures",
                    "Apply laboratory safety rules, use basic apparatus accurately, and separate common mixtures.",
                    "How do safe laboratory practices and separation techniques help us investigate matter?",
                    "Safety walkthrough, apparatus handling, mixture separation experiments, and observation notes.",
                    2,
                ),
            ],
        ),
        (
            "Living Things, Environment & Human Health",
            [
                (
                    "Cells, Reproduction, Human Body Systems & Health Education",
                    "Describe biological structures and body systems and practise preventive health and wellness habits.",
                    "How do living systems function and how do we protect personal and community health?",
                    "Microscope/diagram study, health case analysis, group presentations, and checklists.",
                    2,
                ),
            ],
        ),
        (
            "Force and Energy",
            [
                (
                    "Forms of Energy, Simple Circuits & Everyday Applications",
                    "Identify forms and transformations of energy and construct/analyze simple electrical or mechanical setups.",
                    "How is energy transformed and used safely in everyday devices?",
                    "Hands-on circuit/energy activities, data recording, and structured inquiry.",
                    2,
                ),
            ],
        ),
    ],
    "pre-technical studies": [
        (
            "Foundations of Pre-Technical Studies & Safety",
            [
                (
                    "Role of Pre-Technical Studies, Safety & Technical Drawing",
                    "Observe workshop and digital safety rules and produce clear geometric/orthographic sketches.",
                    "How do safety standards and technical drawing communicate ideas accurately?",
                    "Safety rules review, instrument sketching, dimensioning practice, and peer checks.",
                    2,
                ),
            ],
        ),
        (
            "Materials, Tools, ICT & Entrepreneurship",
            [
                (
                    "Properties of Materials, Hand Tools, Computer Concepts & Business Basics",
                    "Select appropriate materials and tools, apply basic digital/computing skills, and identify business opportunities.",
                    "How do materials, tools, digital skills, and enterprise support practical solutions?",
                    "Material/tool identification, computer productivity tasks, and mini enterprise scenarios.",
                    2,
                ),
            ],
        ),
    ],
    "agriculture and nutrition": [
        (
            "Conservation of Resources & Food Production",
            [
                (
                    "Soil Conservation, Water Harvesting & Crop/Livestock Care",
                    "Apply soil and water conservation methods and practise basic crop and livestock management.",
                    "How can we conserve soil and water to produce food sustainably?",
                    "Kitchen/school garden work, conservation models, observation logs, and group tasks.",
                    2,
                ),
            ],
        ),
        (
            "Food & Nutrition, Consumer Awareness & Textile Care",
            [
                (
                    "Balanced Meals, Safe Food Preparation, Consumer Choices & Garment Care",
                    "Plan balanced meals, prepare food hygienically, make informed consumer choices, and care for textiles/household items.",
                    "How do nutrition, smart consumer habits, and care of resources promote family wellbeing?",
                    "Meal planning, food hygiene practice, label comparison, and practical care tasks.",
                    2,
                ),
            ],
        ),
    ],
    "social studies": [
        (
            "Social Studies, Geography & Historical Heritage",
            [
                (
                    "Map Reading, Environment, Historical Sources & Governance",
                    "Interpret maps and environmental features, examine historical/cultural heritage, and explain civic responsibilities.",
                    "How do geography, history, and governance shape our community and nation?",
                    "Map exercises, timeline/source analysis, community discussions, and projects.",
                    2,
                ),
            ],
        ),
        (
            "Life Skills, Citizenship & Sustainable Development",
            [
                (
                    "Decision Making, Conflict Resolution, Human Rights & Citizenship",
                    "Apply life skills for sound decisions and peaceful relationships and uphold rights and responsibilities.",
                    "How do life skills and active citizenship build peaceful, resilient communities?",
                    "Scenario role play, guided reflection, group debates, and case studies.",
                    2,
                ),
            ],
        ),
    ],
    "creative arts and sports": [
        (
            "Visual Arts, Performing Arts & Sports/PE",
            [
                (
                    "Drawing, Design, Rhythm/Melody, Drama & Foundational Sports Skills",
                    "Create visual and performing works and execute fundamental movement and sports skills safely.",
                    "How do visual arts, performance, and sports express ideas and build physical fitness?",
                    "Studio/sketching work, rhythm and performance practice, warm-ups, and skill drills.",
                    2,
                ),
            ],
        ),
    ],
    "creative arts": [
        (
            "Art, Craft, Music & Physical/Health Education",
            [
                (
                    "Drawing, Pattern Making, Singing/Rhythm & Movement/Fitness",
                    "Produce artworks and crafts, perform simple musical patterns, and practise safe movement and fitness.",
                    "How do art, music, and physical activity help us express ideas and stay healthy?",
                    "Hands-on art/craft creation, rhythm/song practice, and guided movement games.",
                    2,
                ),
            ],
        ),
    ],
    "science and technology": [
        (
            "Living Things, Matter & Energy in Everyday Life",
            [
                (
                    "Plants & Animals, States of Matter, Heat, Light & Digital/Technological Tools",
                    "Investigate living things, matter, and energy and use simple tools/technology safely.",
                    "How do scientific inquiry and technology help us understand and improve daily life?",
                    "Observation activities, simple experiments, classification, and group reporting.",
                    2,
                ),
            ],
        ),
    ],
    "mathematics": [
        (
            "Numbers, Algebra, Measurement, Geometry & Data Handling",
            [
                (
                    "Number Concepts, Operations, Measurement, Shapes & Data Interpretation",
                    "Solve mathematical problems accurately using number operations, measurement, geometry, and data skills.",
                    "How does mathematics help us model and solve everyday situations?",
                    "Worked examples, pair problem solving, practical measurement, and practice tasks.",
                    2,
                ),
            ],
        ),
    ],
    "english": [
        (
            "Listening, Speaking, Reading, Grammar & Writing",
            [
                (
                    "Oral Communication, Reading Comprehension, Grammar in Use & Guided Writing",
                    "Communicate clearly in speech and writing, read with comprehension, and apply grammar rules accurately.",
                    "How do effective reading, speaking, grammar, and writing strengthen communication?",
                    "Oral interaction, passage reading, grammar exercises, and structured writing tasks.",
                    2,
                ),
            ],
        ),
    ],
    "english language activities": [
        (
            "Listening, Speaking, Reading Readiness & Emergent Writing",
            [
                (
                    "Oral Expression, Phonics, Word Recognition & Sentence Formation",
                    "Listen and speak with confidence, decode words, read short texts, and write simple sentences.",
                    "How do listening, speaking, reading, and writing help us share ideas?",
                    "Oral games, phonics/reading practice, picture talk, and guided writing.",
                    2,
                ),
            ],
        ),
    ],
    "kiswahili / kenyan sign language": [
        (
            "Kusikiliza, Kuzungumza, Kusoma, Sarufi na Kuandika",
            [
                (
                    "Mawasiliano, Ufahamu wa Kusoma, Sarufi na Uandishi",
                    "Wasiliana kwa ufasaha, soma na kuelewa matini, na tumia sarufi na msamiati ipasavyo.",
                    "Je, tunatumiaje lugha kwa ufasaha katika mawasiliano ya kila siku?",
                    "Mazungumzo, usomaji wa ufahamu, mazoezi ya sarufi, na uandishi wa tungo.",
                    2,
                ),
            ],
        ),
    ],
    "kiswahili language activities / ksl": [
        (
            "Kusikiliza, Kuzungumza, Kusoma na Kuandika",
            [
                (
                    "Matamshi, Msamiati, Kusoma na Kuandika Maneno na Sentensi",
                    "Sikiliza na zungumza kwa ujasiri, tambua sauti na maneno, na soma/andika sentensi fupi.",
                    "Tunawasilianaje kwa kutumia maneno na sentensi fupi?",
                    "Michezo ya lugha, utambuzi wa sauti/silabi, usomaji, na uandishi.",
                    2,
                ),
            ],
        ),
    ],
    "environmental activities": [
        (
            "Our Environment, Hygiene, Nutrition & Safety",
            [
                (
                    "Natural & Built Environment, Personal Hygiene, Healthy Eating & Safety",
                    "Care for the environment, maintain personal and food hygiene, and observe safety habits.",
                    "How do we keep ourselves, our food, and our environment safe and clean?",
                    "Environmental observation, hygiene/nutrition routines, sorting, and safety discussions.",
                    2,
                ),
            ],
        ),
    ],
    "religious education": [
        (
            "Scriptural Teachings, Values, Moral Choices & Service",
            [
                (
                    "Sacred Teachings, Core Values, Moral Responsibility & Community Service",
                    "Apply scriptural/moral teachings, demonstrate positive values, and serve others respectfully.",
                    "How do faith, values, and service guide our relationships and choices?",
                    "Story/text discussion, value reflection, role play, and community service tasks.",
                    2,
                ),
            ],
        ),
    ],
    "religious education activities": [
        (
            "Creation, Values, Caring for Others & Moral Habits",
            [
                (
                    "Appreciating Creation, Sharing, Kindness & Respectful Living",
                    "Show appreciation for creation, share with others, and practise kindness and respect.",
                    "How can we show care, kindness, and respect to others every day?",
                    "Stories, songs, sharing activities, role play, and guided reflection.",
                    2,
                ),
            ],
        ),
    ],
}


def _infer_level_label(grade_label: str) -> str:
    g = (grade_label or "").strip()
    if g in ("PP1", "PP2"):
        return "Pre-Primary"
    if g in ("Grade 1", "Grade 2", "Grade 3"):
        return "Lower Primary"
    if g in ("Grade 4", "Grade 5", "Grade 6"):
        return "Upper Primary"
    if g in ("Grade 7", "Grade 8", "Grade 9"):
        return "Junior School"
    return "Junior School"


def _seed_default_strands_for_area(area: CurriculumArea):
    if CurriculumStrand.objects.filter(area=area).exists():
        return

    level_cfg = RATIONALIZED_CBC_CURRICULUM.get(
        area.level_label, RATIONALIZED_CBC_CURRICULUM["Junior School"]
    )
    strand_templates = AREA_SPECIFIC_STRANDS.get(
        (area.name or "").strip().lower(),
        level_cfg.get("default_strands", []),
    )

    strand_field_names = {f.name for f in CurriculumStrand._meta.get_fields()}
    sub_field_names = {f.name for f in CurriculumSubStrand._meta.get_fields()}

    for s_idx, (strand_title, sub_items) in enumerate(strand_templates, start=1):
        strand_kwargs = {
            "area": area,
            "title": f"{area.name} — {strand_title}",
        }
        if "order" in strand_field_names:
            strand_kwargs["order"] = s_idx
        strand = CurriculumStrand.objects.create(**strand_kwargs)

        for sub_idx, (
            sub_title,
            outcomes,
            inquiry_q,
            activities,
            lessons_count,
        ) in enumerate(sub_items, start=1):
            sub_kwargs = {
                "strand": strand,
                "title": f"{sub_title} ({area.grade_label})",
            }
            if "order" in sub_field_names:
                sub_kwargs["order"] = sub_idx
            if "learning_outcomes" in sub_field_names:
                sub_kwargs["learning_outcomes"] = outcomes
            if "key_inquiry_questions" in sub_field_names:
                sub_kwargs["key_inquiry_questions"] = inquiry_q
            if "suggested_activities" in sub_field_names:
                sub_kwargs["suggested_activities"] = activities
            if "suggested_lessons" in sub_field_names:
                sub_kwargs["suggested_lessons"] = lessons_count
            CurriculumSubStrand.objects.create(**sub_kwargs)


def _resolve_or_create_area(area_id=None, area_name="", grade_label="", classroom=None):
    """
    Resolve an existing CurriculumArea by ID or (area_name, grade_label),
    or auto-create it with rationalized KICD strands/sub-strands so unseeded
    grades and learning areas work immediately.
    """
    if area_id not in (None, "", "null", "undefined"):
        try:
            pk = int(area_id)
        except (TypeError, ValueError):
            pk = None
        if pk is not None:
            existing = CurriculumArea.objects.filter(pk=pk).first()
            if existing:
                _seed_default_strands_for_area(existing)
                return existing

    clean_name = (area_name or "").strip()
    if not clean_name:
        return None

    clean_grade = (grade_label or "").strip()
    if not clean_grade and classroom and getattr(classroom, "name", ""):
        for candidate in [
            "PP1",
            "PP2",
            "Grade 1",
            "Grade 2",
            "Grade 3",
            "Grade 4",
            "Grade 5",
            "Grade 6",
            "Grade 7",
            "Grade 8",
            "Grade 9",
        ]:
            if candidate.lower() in classroom.name.lower():
                clean_grade = candidate
                break
    clean_grade = clean_grade or "Grade 7"
    level_label = _infer_level_label(clean_grade)

    matched = CurriculumArea.objects.filter(
        name__iexact=clean_name,
        grade_label__iexact=clean_grade,
    ).first()
    if matched:
        _seed_default_strands_for_area(matched)
        return matched

    defaults = {"level_label": level_label}
    field_names = {f.name for f in CurriculumArea._meta.get_fields()}
    if "order" in field_names:
        defaults["order"] = CurriculumArea.objects.count() + 1

    created, _ = CurriculumArea.objects.get_or_create(
        name=clean_name,
        grade_label=clean_grade,
        defaults=defaults,
    )
    _seed_default_strands_for_area(created)
    return created


class SchemeOfWorkCreateSerializer(BaseSchemeOfWorkSerializer):
    """Allows area_name + grade_label when creating a scheme for an unseeded rationalized area."""

    area = serializers.PrimaryKeyRelatedField(
        queryset=CurriculumArea.objects.all(),
        required=False,
        allow_null=True,
    )
    area_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    grade_label = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta(BaseSchemeOfWorkSerializer.Meta):
        fields = "__all__"

    def validate(self, attrs):
        raw_data = getattr(self, "initial_data", {}) or {}
        classroom = attrs.get("classroom")
        area = attrs.get("area")
        area_name = attrs.pop("area_name", "") or raw_data.get("area_name", "")
        grade_label = attrs.pop("grade_label", "") or raw_data.get("grade_label", "")

        resolved_area = _resolve_or_create_area(
            area_id=area.pk if area else raw_data.get("area"),
            area_name=area_name,
            grade_label=grade_label,
            classroom=classroom,
        )
        if not resolved_area:
            raise serializers.ValidationError(
                {"area": ["This field is required or provide area_name."]}
            )

        attrs["area"] = resolved_area
        return super().validate(attrs)


def _get_teacher(user):
    if not user or not user.is_authenticated:
        return None
    teacher = getattr(user, "teacher_profile", None)
    if isinstance(teacher, Teacher):
        return teacher
    return Teacher.objects.filter(user=user).first()


def _find_blocking_event(target_date, events):
    for ev in events:
        if ev.blocks_teaching and ev.start_date <= target_date <= ev.end_date:
            return ev
    return None


def _build_scheme_entries(scheme, events):
    sub_strands = list(
        CurriculumSubStrand.objects.filter(strand__area=scheme.area)
        .select_related("strand")
        .order_by("strand__order", "strand__id", "order", "id")
    )
    default_resources = list(
        ReferenceResource.objects.filter(area=scheme.area).order_by("id")[:2]
    )

    expanded_units = []
    for sub in sub_strands:
        count = max(1, int(sub.suggested_lessons or 1))
        for _ in range(count):
            expanded_units.append(sub)

    weekdays = []
    cur = scheme.start_date
    while cur <= scheme.end_date:
        if cur.weekday() < 5:
            weekdays.append(cur)
        cur += timedelta(days=1)

    lessons_per_week = max(1, min(int(scheme.lessons_per_week or 5), 10))
    entries_to_create = []
    unit_idx = 0

    for idx, day in enumerate(weekdays):
        week_num = (idx // lessons_per_week) + 1
        lesson_num = (idx % lessons_per_week) + 1
        blocking_ev = _find_blocking_event(day, events)

        if blocking_ev:
            entries_to_create.append(
                SchemeWeekEntry(
                    scheme=scheme,
                    week_number=week_num,
                    lesson_number=lesson_num,
                    planned_date=day,
                    is_holiday_or_break=True,
                    break_label=f"{blocking_ev.title} ({blocking_ev.get_event_type_display()})",
                    sub_strand=None,
                    specific_learning_outcomes="",
                    learning_experiences="",
                    assessment_method="",
                )
            )
            continue

        sub = expanded_units[unit_idx] if unit_idx < len(expanded_units) else None
        if sub is not None:
            unit_idx += 1

        entries_to_create.append(
            SchemeWeekEntry(
                scheme=scheme,
                week_number=week_num,
                lesson_number=lesson_num,
                planned_date=day,
                is_holiday_or_break=False,
                break_label="",
                sub_strand=sub,
                specific_learning_outcomes=(
                    sub.learning_outcomes
                    if sub
                    else f"Reinforce KICD rationalized competencies in {scheme.area.name} ({scheme.area.grade_label})."
                ),
                learning_experiences=(
                    sub.suggested_activities
                    if sub
                    else f"Guided learner activities, group discussion, and formative practice in {scheme.area.name}."
                ),
                assessment_method="Observation, Oral Questions & Learner Checklist",
            )
        )

    created = SchemeWeekEntry.objects.bulk_create(entries_to_create)
    if default_resources:
        for entry in created:
            if not entry.is_holiday_or_break and entry.sub_strand_id:
                entry.reference_resources.set(default_resources)
    return created


class TeacherCurriculumCatalogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        year = request.query_params.get("year")
        term = request.query_params.get("term")
        level = request.query_params.get("level")
        grade = request.query_params.get("grade")

        areas_qs = CurriculumArea.objects.prefetch_related(
            "strands__sub_strands__resources", "resources"
        )
        if level and level != "ALL":
            areas_qs = areas_qs.filter(level_label__iexact=level)
        if grade and grade != "ALL":
            areas_qs = areas_qs.filter(grade_label__iexact=grade)

        cal_qs = SchoolCalendarEvent.objects.all()
        if year:
            cal_qs = cal_qs.filter(academic_year=year)
        if term and term != "ALL":
            cal_qs = cal_qs.filter(term=term)

        classrooms_qs = Classroom.objects.order_by("id")

        rationalized_levels = {
            lvl_name: cfg["areas"]
            for lvl_name, cfg in RATIONALIZED_CBC_CURRICULUM.items()
        }

        return Response(
            {
                "classrooms": [{"id": c.id, "name": c.name} for c in classrooms_qs],
                "curriculum_areas": CurriculumAreaSerializer(areas_qs, many=True).data,
                "calendar_events": SchoolCalendarEventSerializer(cal_qs, many=True).data,
                "rationalized_learning_areas": rationalized_levels,
            }
        )


class SchemeOfWorkListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return SchemeOfWorkCreateSerializer
        return BaseSchemeOfWorkSerializer

    def get_queryset(self):
        qs = SchemeOfWork.objects.select_related(
            "teacher__user", "classroom", "area"
        ).prefetch_related("entries__sub_strand__strand", "entries__reference_resources")
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        area_id = self.request.query_params.get("area")
        if area_id:
            qs = qs.filter(area_id=area_id)
        academic_year = self.request.query_params.get("academic_year")
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        term = self.request.query_params.get("term")
        if term:
            qs = qs.filter(term=term)
        return qs

    @transaction.atomic
    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied("Authenticated user does not have a Teacher profile.")

        classroom = serializer.validated_data.get("classroom")
        area = serializer.validated_data.get("area")
        if not area:
            area = _resolve_or_create_area(
                area_id=self.request.data.get("area"),
                area_name=self.request.data.get("area_name", ""),
                grade_label=self.request.data.get("grade_label", ""),
                classroom=classroom,
            )
        else:
            _seed_default_strands_for_area(area)

        scheme = serializer.save(teacher=teacher, area=area)
        events = list(
            SchoolCalendarEvent.objects.filter(
                academic_year=scheme.academic_year,
                term=scheme.term,
            )
        )
        _build_scheme_entries(scheme, events)


class SchemeOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BaseSchemeOfWorkSerializer
    queryset = SchemeOfWork.objects.prefetch_related(
        "entries__sub_strand__strand", "entries__reference_resources"
    )


class SchemeWeekEntryUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeWeekEntrySerializer
    queryset = SchemeWeekEntry.objects.all()


class LessonPlanListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer

    def get_queryset(self):
        qs = LessonPlan.objects.select_related("teacher__user", "classroom", "sub_strand")
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        return qs

    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied("Authenticated user does not have a Teacher profile.")
        entry = serializer.validated_data.get("scheme_entry")
        sub_strand = serializer.validated_data.get("sub_strand") or (
            entry.sub_strand if entry else None
        )
        objectives = serializer.validated_data.get("learning_objectives") or (
            entry.specific_learning_outcomes if entry else ""
        )
        serializer.save(
            teacher=teacher,
            sub_strand=sub_strand,
            learning_objectives=objectives
            or "By the end of the lesson, learners should achieve the KICD sub-strand outcomes.",
        )


class LessonPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer
    queryset = LessonPlan.objects.select_related("teacher__user", "classroom", "sub_strand")


class LessonPlanAIDraftView(APIView):
    """Drafts a rationalized KICD CBC lesson plan using ai_service.generate_lesson_plan_draft."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name_input = str(request.data.get("area_name") or "").strip()
        grade_label_input = str(request.data.get("grade_label") or "").strip()
        sub_strand_id = request.data.get("sub_strand")
        duration = int(request.data.get("duration_minutes") or 35)
        school_name = str(request.data.get("school_name") or "").strip()

        classroom = Classroom.objects.filter(pk=classroom_id).first() if classroom_id else None
        area = _resolve_or_create_area(
            area_id=area_id,
            area_name=area_name_input,
            grade_label=grade_label_input,
            classroom=classroom,
        )
        sub_strand = (
            CurriculumSubStrand.objects.select_related("strand", "strand__area")
            .filter(pk=sub_strand_id)
            .first()
            if sub_strand_id
            else None
        )
        if not sub_strand and area:
            sub_strand = (
                CurriculumSubStrand.objects.select_related("strand", "strand__area")
                .filter(strand__area=area)
                .order_by("strand__order", "order", "id")
                .first()
            )
        if not area and sub_strand and sub_strand.strand_id:
            area = sub_strand.strand.area

        effective_area_name = area.name if area else area_name_input
        effective_grade = area.grade_label if area else grade_label_input

        result = generate_lesson_plan_draft(
            sub_strand_title=sub_strand.title if sub_strand else "",
            strand_title=sub_strand.strand.title if sub_strand and sub_strand.strand_id else "",
            area_name=effective_area_name,
            grade_label=effective_grade,
            class_name=classroom.name if classroom else "",
            learning_outcomes=sub_strand.learning_outcomes if sub_strand else "",
            key_inquiry_questions=sub_strand.key_inquiry_questions if sub_strand else "",
            suggested_activities=sub_strand.suggested_activities if sub_strand else "",
            duration_minutes=duration,
            school_name=school_name,
        )
        return Response(result, status=status.HTTP_200_OK)


class RecordOfWorkListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RecordOfWorkEntrySerializer

    def get_queryset(self):
        qs = RecordOfWorkEntry.objects.select_related(
            "teacher__user", "classroom", "area", "sub_strand"
        )
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        area_id = self.request.query_params.get("area")
        if area_id:
            qs = qs.filter(area_id=area_id)
        return qs

    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied("Authenticated user does not have a Teacher profile.")

        classroom = serializer.validated_data.get("classroom")
        area = serializer.validated_data.get("area")
        if not area:
            area = _resolve_or_create_area(
                area_id=self.request.data.get("area"),
                area_name=self.request.data.get("area_name", ""),
                grade_label=self.request.data.get("grade_label", ""),
                classroom=classroom,
            )
        else:
            _seed_default_strands_for_area(area)
        serializer.save(teacher=teacher, area=area)


class RecordOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RecordOfWorkEntrySerializer
    queryset = RecordOfWorkEntry.objects.select_related(
        "teacher__user", "classroom", "area", "sub_strand"
    )


class LearnerProgressBulkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.query_params.get("classroom")
        area_id = request.query_params.get("area")
        sub_strand_id = request.query_params.get("sub_strand")
        term = request.query_params.get("term", "T1")
        year = request.query_params.get("year", timezone.localdate().year)

        students = (
            StudentProfile.objects.select_related("user", "classroom")
            .filter(classroom_id=classroom_id)
            .order_by("admission_number")
            if classroom_id
            else StudentProfile.objects.none()
        )

        existing_qs = LearnerProgressRecord.objects.filter(
            classroom_id=classroom_id,
            term=term,
            academic_year=year,
        )
        if area_id:
            existing_qs = existing_qs.filter(area_id=area_id)
        if sub_strand_id:
            existing_qs = existing_qs.filter(sub_strand_id=sub_strand_id)
        else:
            existing_qs = existing_qs.filter(sub_strand__isnull=True)

        existing_map = {rec.student_id: rec for rec in existing_qs}

        roster = []
        for st in students:
            rec = existing_map.get(st.id)
            u = st.user
            full_name = (
                " ".join(p for p in [u.first_name, st.surname, u.last_name] if p).strip()
                or u.username
            )
            roster.append(
                {
                    "student_id": st.id,
                    "student_name": full_name,
                    "admission_number": st.admission_number,
                    "rating_or_level": rec.rating_or_level if rec else "ME",
                    "score_percent": (
                        str(rec.score_percent)
                        if rec and rec.score_percent is not None
                        else ""
                    ),
                    "teacher_comment": rec.teacher_comment if rec else "",
                }
            )

        return Response({"roster": roster})

    @transaction.atomic
    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name = request.data.get("area_name", "")
        grade_label = request.data.get("grade_label", "")
        sub_strand_id = request.data.get("sub_strand") or None
        term = request.data.get("term", "T1")
        academic_year = int(request.data.get("academic_year", timezone.localdate().year))
        records = request.data.get("records", [])

        if not classroom_id or (not area_id and not area_name):
            return Response(
                {"detail": "classroom and area (or area_name) are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        classroom = get_object_or_404(Classroom, pk=classroom_id)
        area = _resolve_or_create_area(
            area_id=area_id,
            area_name=area_name,
            grade_label=grade_label,
            classroom=classroom,
        )
        if not area:
            return Response(
                {"detail": "Could not resolve learning area."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sub_strand = (
            get_object_or_404(CurriculumSubStrand, pk=sub_strand_id)
            if sub_strand_id
            else None
        )

        saved = []
        for item in records:
            student = get_object_or_404(StudentProfile, pk=item["student_id"])
            score_raw = item.get("score_percent")
            score_val = None if score_raw in (None, "") else round(float(score_raw), 2)
            obj, _ = LearnerProgressRecord.objects.update_or_create(
                student=student,
                area=area,
                sub_strand=sub_strand,
                term=term,
                academic_year=academic_year,
                defaults={
                    "classroom": classroom,
                    "rating_or_level": (item.get("rating_or_level") or "ME").strip(),
                    "score_percent": score_val,
                    "teacher_comment": (item.get("teacher_comment") or "").strip(),
                    "assessed_on": timezone.localdate(),
                },
            )
            saved.append(obj)

        return Response(
            {
                "saved_count": len(saved),
                "records": LearnerProgressRecordSerializer(saved, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )