from datetime import timedelta
from io import BytesIO
import re

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

try:
    import docx
    from docx.enum.section import WD_ORIENT
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Inches, Pt, RGBColor

    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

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
    SchemeOfWorkSerializer,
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
                "Thematic Learning & Foundational Activities",
                [
                    (
                        "Listening, Speaking, Pre-Reading & Emergent Writing",
                        "By the end of the lesson, the learner should be able to:\na) identify familiar sounds, words, and everyday objects,\nb) speak in simple sentences and demonstrate pre-reading/writing readiness,\nc) appreciate confidence and clarity when communicating with peers.",
                        "How do we listen, speak, and prepare to read and write in everyday activities?",
                        "The learner is guided to:\n• listen to stories, rhymes, and songs and name familiar objects,\n• practise picture talk, oral games, and basic tracing/scribbling,\n• share ideas politely with classmates.",
                        "• KICD Rationalized Pre-Primary Curriculum Design\n• Pre-Primary Learner's Activity Book & Teacher's Guide\n• Picture cards, storybooks, flash cards & audio rhymes\n• Crayons, slates/manila sheets & realia",
                        "• Oral observation\n• Activity checklist\n• Portfolio work",
                        2,
                    ),
                    (
                        "Numbers, Measurement, Environment & Creative Expression",
                        "By the end of the lesson, the learner should be able to:\na) recognize basic numbers, shapes, and environmental features,\nb) count, sort, match, and create simple art/movement pieces,\nc) appreciate caring for surroundings and working harmoniously in play.",
                        "How do we count, sort, and explore our immediate environment?",
                        "The learner is guided to:\n• count and sort everyday objects by colour, size, and shape,\n• observe safe features of the school environment,\n• sing, draw, and participate in guided movement activities.",
                        "• KICD Rationalized Pre-Primary Curriculum Design\n• Pre-Primary Activity Book & number/shape charts\n• Counting counters (stones, seeds, bottle tops), blocks & crayons\n• Safe outdoor play space & musical/rhythm cues",
                        "• Observation checklist\n• Oral questioning\n• Practical task check",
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
                "Foundational Literacy, Numeracy & Environment",
                [
                    (
                        "Phonics, Vocabulary, Reading Fluency & Guided Writing",
                        "By the end of the lesson, the learner should be able to:\na) identify target letter-sound patterns and key vocabulary in context,\nb) read short texts fluently and write neat words/sentences,\nc) appreciate interest and confidence in reading and expressing ideas.",
                        "How do letter sounds, vocabulary, and reading help us communicate clearly?",
                        "The learner is guided to:\n• practise letter-sound blending and vocabulary building,\n• read short passages in pairs or small groups,\n• write guided words and short sentences.",
                        "• KICD Rationalized Lower Primary Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• Word/phonic cards, pocket chart & graded readers\n• Exercise books, pencils & digital audio/visual aids",
                        "• Reading & oral check\n• Written exercise\n• Observation checklist",
                        2,
                    ),
                    (
                        "Whole Numbers, Operations, Measurement & Environmental Care",
                        "By the end of the lesson, the learner should be able to:\na) explain place value, basic number operations, or measurement/hygiene concepts,\nb) solve everyday problems accurately and demonstrate clean/safe habits,\nc) appreciate accuracy, cleanliness, and care for self and surroundings.",
                        "How do we use numbers, measurement, and hygiene practices in daily life?",
                        "The learner is guided to:\n• work through practical number, operation, or measurement activities,\n• discuss hygiene, nutrition, or environmental care routines,\n• complete guided exercises individually and in pairs.",
                        "• KICD Rationalized Lower Primary Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• Abacus/counters, rulers/measuring containers & hygiene charts\n• Digital learning aids & realia",
                        "• Written tasks\n• Practical/observation check\n• Oral questions",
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
                "Core Concepts, Practical Inquiry & Application",
                [
                    (
                        "Key Principles, Structured Investigation & Problem Solving",
                        "By the end of the lesson, the learner should be able to:\na) explain key concepts, facts, and procedures in the sub-strand,\nb) carry out guided activities/investigations and solve structured problems,\nc) appreciate curiosity, integrity, and cooperation during learning tasks.",
                        "How do we investigate key concepts and apply them to everyday situations?",
                        "The learner is guided to:\n• discuss key concepts and key inquiry questions in groups,\n• perform guided activities, exercises, or practical demonstrations,\n• present findings and review work with the teacher.",
                        "• KICD Rationalized Upper Primary Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• Reference charts, models/realia & activity worksheets\n• Digital devices / educational media",
                        "• Written tests & exercises\n• Observation schedule\n• Oral questions & checklists",
                        2,
                    ),
                    (
                        "Applied Competencies, Citizenship & Responsible Practice",
                        "By the end of the lesson, the learner should be able to:\na) identify safe practices, values, and real-life applications of the topic,\nb) apply learned skills to practical or community-related tasks,\nc) appreciate responsibility, ethical conduct, and lifelong learning.",
                        "How can we apply these competencies responsibly in school and community life?",
                        "The learner is guided to:\n• analyse real-life scenarios and practical tasks in small groups,\n• demonstrate safe procedures and responsible decision-making,\n• record reflections and complete formative assessment tasks.",
                        "• KICD Rationalized Upper Primary Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• Portfolio materials, charts & case study cards\n• Digital reference resources",
                        "• Portfolio / practical check\n• Rubrics & checklists\n• Written & oral assessment",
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
                "Core Strands, Inquiry & Applied Competencies",
                [
                    (
                        "Foundational Concepts, Analysis & Structured Inquiry",
                        "By the end of the lesson, the learner should be able to:\na) explain core concepts, principles, and procedures accurately,\nb) analyse information, demonstrate relevant skills, and solve problems,\nc) appreciate curiosity, safety awareness, and collaborative work.",
                        "How do core principles and structured inquiry help solve real-world problems?",
                        "The learner is guided to:\n• use print or digital media to search for information and discuss core concepts in groups,\n• carry out guided practical, analytical, or problem-solving tasks,\n• share conclusions and respond to formative questions.",
                        "• KICD Rationalized Junior School Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• Reference charts, models/apparatus & worksheets\n• Digital devices & curated learning media",
                        "• Written tests\n• Observation schedules\n• Checklists & oral tests",
                        2,
                    ),
                    (
                        "Practical Application, Innovation & Core Competencies",
                        "By the end of the lesson, the learner should be able to:\na) describe safe applications, standards, and real-life relevance of the topic,\nb) execute practical/project tasks and communicate findings clearly,\nc) appreciate integrity, perseverance, and responsible citizenship.",
                        "How can we apply these skills effectively and responsibly in daily life?",
                        "The learner is guided to:\n• plan and execute structured activities or mini-tasks in pairs/groups,\n• apply safety rules and quality standards during work,\n• review outcomes and complete assessment tasks.",
                        "• KICD Rationalized Junior School Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• Practical materials, tool/reference aids & assessment rubrics\n• Digital presentation / reference tools",
                        "• Rubrics & checklists\n• Practical / project work\n• Written & oral assessment",
                        2,
                    ),
                ],
            ),
        ],
    },
}

AREA_SPECIFIC_STRANDS = {
    "pre-technical studies": [
        (
            "Foundations of Pre-Technical Studies",
            [
                (
                    "Safety on Raised Platforms",
                    "By the end of the lesson, the learner should be able to:\na) identify types of raised platforms and state safety precautions when working on them,\nb) sketch raised platforms and demonstrate safe mounting, positioning, and tool handling,\nc) appreciate personal and peer safety to prevent workplace accidents.",
                    "How do we ensure safety when working on raised platforms in technical environments?",
                    "The learner is guided to:\n• observe raised platforms and identify potential hazards in the locality,\n• discuss guardrails, stable footing, PPE, and safe tool handling,\n• sketch platforms and role-play safe work practices.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & Teacher's Guide\n• PPE samples (hard hat, safety boots, vest) & safety charts\n• Digital devices, video clips & manila sheets",
                    "• Observation schedules\n• Checklists & rubrics\n• Oral & written tests",
                    2,
                ),
                (
                    "Handling Hazardous Substances",
                    "By the end of the lesson, the learner should be able to:\na) classify hazardous substances and describe safe storage and disposal procedures,\nb) interpret hazard warning symbols and apply safe handling/emergency steps,\nc) appreciate caution, responsibility, and respect for safety labels.",
                    "How are hazardous substances identified, handled safely, and disposed of?",
                    "The learner is guided to:\n• examine hazard symbols on charts, labels, or digital media,\n• classify substances and analyse safe storage/disposal cases,\n• practise safe handling procedures under supervision.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & hazard symbol charts\n• Safe sample labels/containers, gloves & safety reference cards\n• Digital devices & reference manuals",
                    "• Checklists & rubrics\n• Oral & written tests\n• Observation schedules",
                    2,
                ),
                (
                    "Self-Exploration and Career Development",
                    "By the end of the lesson, the learner should be able to:\na) identify personal talents, abilities, and career pathways in Pre-Technical Studies,\nb) match personal strengths with relevant technical, ICT, and business careers,\nc) appreciate self-awareness and continuous growth in career planning.",
                    "How do personal talents and interests guide career choices in Pre-Technical Studies?",
                    "The learner is guided to:\n• complete a self-assessment of talents, interests, and strengths,\n• research careers in technical, ICT, and business fields using print/digital media,\n• present personal career profiles.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & career pathway charts\n• Career brochures, profiles & self-rating worksheets\n• Digital devices & reference guides",
                    "• Checklists & portfolios\n• Oral presentations\n• Observation schedules",
                    1,
                ),
            ],
        ),
        (
            "Communication in Pre-Technical Studies",
            [
                (
                    "Oblique Projection",
                    "By the end of the lesson, the learner should be able to:\na) explain principles of oblique projection (cavalier and cabinet) and dimensioning rules,\nb) construct neat oblique drawings with proper lines, dimensions, and labels,\nc) appreciate neatness, accuracy, and patience in technical drawing.",
                    "How is oblique projection used to communicate object shapes and dimensions clearly?",
                    "The learner is guided to:\n• observe oblique drawings and identify front face, 45° receding axis, and dimensions,\n• practise drawing cavalier and cabinet oblique sketches using drawing instruments,\n• mount finished drawings for peer review.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & sample oblique drawings\n• Drawing boards, T-squares, 45° set squares, rulers, pencils & erasers\n• Dimensioning charts & digital visual examples",
                    "• Drawing rubrics\n• Checklists & portfolios\n• Observation & written tests",
                    3,
                ),
            ],
        ),
        (
            "Materials for Production",
            [
                (
                    "Wood",
                    "By the end of the lesson, the learner should be able to:\na) distinguish hardwood from softwood and explain timber conversion and seasoning,\nb) classify wood samples by physical characteristics and explain proper wood preparation,\nc) appreciate curiosity and care for sustainable use of wood materials.",
                    "How are wood types classified, prepared, and seasoned for production?",
                    "The learner is guided to:\n• inspect assorted wood samples and compare physical characteristics,\n• discuss conversion and seasoning methods using charts and digital media,\n• record classification and preparation notes.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & assorted hardwood/softwood samples\n• Magnifying lens, charts & timber conversion/seasoning diagrams\n• Digital devices, video clips & reference manuals",
                    "• Practical work & checklists\n• Observation schedules\n• Oral & written tests",
                    2,
                ),
                (
                    "Handling Waste Materials",
                    "By the end of the lesson, the learner should be able to:\na) identify waste categories and explain safe waste handling and management methods,\nb) sort waste materials safely and create a useful item from recyclable waste,\nc) appreciate a clean environment and responsible waste management.",
                    "How are waste materials handled, reduced, reused, recycled, and disposed of safely?",
                    "The learner is guided to:\n• identify waste materials in the locality and discuss handling/disposal methods,\n• practise safe sorting and upcycling/reuse activities,\n• present completed practical items.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & clean recyclable/waste materials\n• Gloves, safety labels, charts & tools\n• Digital media & reference manuals",
                    "• Practical work & rubrics\n• Checklists & portfolios\n• Observation & written tests",
                    3,
                ),
            ],
        ),
        (
            "Tools and Production",
            [
                (
                    "Holding Tools",
                    "By the end of the lesson, the learner should be able to:\na) identify holding tools, their uses, and safety/maintenance practices,\nb) select, use safely, clean, and store holding tools for given tasks,\nc) appreciate care, discipline, and safety consciousness when using holding tools.",
                    "How are holding tools selected, used safely, and maintained in production?",
                    "The learner is guided to:\n• examine holding tools (vices, clamps, pliers, tongs, clips) and discuss their uses,\n• practise safe clamping/holding, cleaning, and storage,\n• inspect tools for safe condition.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & holding tools (vices, clamps, pliers, tongs)\n• Tool charts, cleaning cloths, storage racks & PPE\n• Digital devices & reference guides",
                    "• Practical work & rubrics\n• Checklists & observation\n• Oral & written tests",
                    2,
                ),
                (
                    "Driving Tools",
                    "By the end of the lesson, the learner should be able to:\na) identify driving tools, their functions, and care/storage requirements,\nb) select and use driving tools safely on tasks and inspect them for defects,\nc) appreciate safety, accuracy, and accountability in handling driving tools.",
                    "How are driving tools used safely and cared for during practical tasks?",
                    "The learner is guided to:\n• observe driving tools (hammers, mallets, screwdrivers, punches, spanners) and their uses,\n• practise safe striking/driving and tool inspection/storage,\n• complete practical and written checks.",
                    "• KICD Rationalized Grade 9 Pre-Technical Studies Curriculum Design\n• Approved Learner's Book & driving tools (hammers, mallets, screwdrivers, punches)\n• Practice materials, PPE, tool charts & storage racks\n• Digital devices & reference manuals",
                    "• Practical work & rubrics\n• Checklists & observation\n• Oral & written tests",
                    2,
                ),
            ],
        ),
    ],
    "mathematics": [
        (
            "Numbers",
            [
                (
                    "Whole Numbers, Fractions, Decimals & Ratios",
                    "By the end of the lesson, the learner should be able to:\na) explain place value, operations, fractions, decimals, and ratios accurately,\nb) solve numerical and real-life word problems step by step,\nc) appreciate accuracy, logical thinking, and confidence in mathematics.",
                    "How do number operations, fractions, decimals, and ratios help solve everyday problems?",
                    "The learner is guided to:\n• discuss place value, operations, fractions, decimals, and ratios through examples,\n• solve individual and group problems on charts and exercise books,\n• verify solutions with peers.",
                    "• KICD Rationalized Curriculum Design (Mathematics)\n• Approved Learner's Book & Teacher's Guide\n• Place value charts, fraction/decimal strips & mathematical sets\n• Digital calculators/tools & practice worksheets",
                    "• Written exercises & tests\n• Observation & checklists\n• Oral problem-solving check",
                    3,
                ),
            ],
        ),
        (
            "Algebra",
            [
                (
                    "Algebraic Expressions and Linear Equations",
                    "By the end of the lesson, the learner should be able to:\na) identify algebraic terms, coefficients, and rules for simplifying/solving linear equations,\nb) simplify algebraic expressions and solve linear equations in real-life contexts,\nc) appreciate orderliness, precision, and perseverance when solving equations.",
                    "How are algebraic expressions and equations used to model everyday relationships?",
                    "The learner is guided to:\n• translate word statements into algebraic expressions and equations,\n• simplify expressions and solve linear equations step by step,\n• check solutions through substitution.",
                    "• KICD Rationalized Curriculum Design (Mathematics)\n• Approved Learner's Book & Teacher's Guide\n• Algebra wall charts, expression cards & worksheets\n• Digital graphing/practice aids",
                    "• Written tests & assignments\n• Observation checklist\n• Peer & oral review",
                    2,
                ),
            ],
        ),
        (
            "Measurement & Geometry",
            [
                (
                    "Length, Area, Volume, Capacity, Time & Geometric Figures",
                    "By the end of the lesson, the learner should be able to:\na) state formulas and units for measurement and properties of geometric figures,\nb) measure accurately, calculate measurements, and construct geometric figures,\nc) appreciate precision, neatness, and practical utility in measurement and geometry.",
                    "How do measurement units and geometric properties apply to practical tasks?",
                    "The learner is guided to:\n• measure real objects using rulers, tapes, or measuring vessels,\n• calculate perimeter, area, volume, capacity, or angles accurately,\n• construct geometric shapes neatly.",
                    "• KICD Rationalized Curriculum Design (Mathematics)\n• Approved Learner's Book & Teacher's Guide\n• Geometrical instruments, tape measures, containers & 2D/3D models\n• Wall charts & digital geometry visuals",
                    "• Practical & written tasks\n• Geometry construction check\n• Observation & oral tests",
                    3,
                ),
            ],
        ),
    ],
    "integrated science": [
        (
            "Scientific Investigation & Matter",
            [
                (
                    "Laboratory Safety, Apparatus & Mixtures",
                    "By the end of the lesson, the learner should be able to:\na) state laboratory safety rules, apparatus uses, and methods of separating mixtures,\nb) handle apparatus safely and separate mixtures using appropriate techniques,\nc) appreciate safety consciousness, accuracy, and scientific curiosity.",
                    "How do safe laboratory practices and separation techniques help us investigate matter?",
                    "The learner is guided to:\n• review lab safety rules and examine common laboratory apparatus,\n• carry out guided mixture separation activities and record observations,\n• discuss findings in groups.",
                    "• KICD Rationalized Junior School Curriculum Design (Integrated Science)\n• Approved Learner's Book & Teacher's Guide\n• Lab apparatus, mixture samples, safety charts & PPE (goggles, lab coats)\n• Digital devices & science simulation/video clips",
                    "• Practical lab observation\n• Checklists & written tests\n• Oral questioning",
                    2,
                ),
            ],
        ),
        (
            "Living Things and Their Environment",
            [
                (
                    "Cells, Body Systems & Preventive Health",
                    "By the end of the lesson, the learner should be able to:\na) describe structures and functions of cells/body systems and preventive health measures,\nb) observe specimens/diagrams and apply preventive health practices,\nc) appreciate personal health, hygiene, and respect for living organisms.",
                    "How do body systems function and how do healthy habits protect wellbeing?",
                    "The learner is guided to:\n• examine models, charts, or digital visuals of cells and body systems,\n• discuss preventive health and hygiene practices,\n• complete structured observation and review tasks.",
                    "• KICD Rationalized Junior School Curriculum Design (Integrated Science)\n• Approved Learner's Book & Teacher's Guide\n• Anatomical/cell charts, models, hand lens/microscope & health leaflets\n• Digital devices & educational media",
                    "• Observation schedules\n• Written & oral tests\n• Checklists",
                    2,
                ),
            ],
        ),
        (
            "Force and Energy",
            [
                (
                    "Energy Transformations & Simple Circuits",
                    "By the end of the lesson, the learner should be able to:\na) explain forms of energy, energy transformations, and basic circuit components,\nb) set up simple circuits/energy demonstrations safely and record observations,\nc) appreciate safety care, inquiry, and responsible energy use.",
                    "How is energy transformed and used safely in everyday devices?",
                    "The learner is guided to:\n• identify energy forms and transformations in everyday devices,\n• assemble simple circuits or energy models safely in groups,\n• discuss safe electrical/energy practices.",
                    "• KICD Rationalized Junior School Curriculum Design (Integrated Science)\n• Approved Learner's Book & Teacher's Guide\n• Dry cells, bulbs, wires, switches, energy charts & models\n• Digital devices & reference guides",
                    "• Practical demonstration check\n• Observation & checklists\n• Written & oral tests",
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


def _format_roman_term(term_code: str) -> str:
    mapping = {"T1": "I", "T2": "II", "T3": "III"}
    return mapping.get(str(term_code or "").strip().upper(), str(term_code or ""))


def _format_sample_outcomes(raw_outcomes: str, sub_title: str, area_name: str) -> str:
    text = (raw_outcomes or "").strip()
    has_abc = (
        "a)" in text.lower()
        and "b)" in text.lower()
        and ("c)" in text.lower() or "appreciate" in text.lower())
    )
    if has_abc:
        if not text.lower().startswith("by the end of the lesson"):
            return f"By the end of the lesson, the learner should be able to:\n{text}"
        return text

    clean_topic = (
        re.sub(r"^(?:\d+\.\d+\s+|\([A-Za-z0-9\s]+\)\s*)+", "", sub_title or "").strip()
        or area_name
    )
    return (
        "By the end of the lesson, the learner should be able to:\n"
        f"a) identify key concepts and features of {clean_topic},\n"
        f"b) demonstrate and apply skills on {clean_topic} accurately,\n"
        f"c) appreciate the use and value of {clean_topic} in daily life."
    )


def _format_varied_resources(raw_resources: list, area_name: str, grade_label: str) -> str:
    items = []
    for r in raw_resources or []:
        title = getattr(r, "title", None) or (
            r.get("title") if isinstance(r, dict) else str(r)
        )
        if title and title.strip():
            items.append(title.strip())

    standard_pack = [
        "• Digital Devices • Print / Audio-Visual Media",
        "• Manilla Papers • Charts • Realia / Models",
        f"• Approved {grade_label} {area_name} Learner's Book & Teacher's Guide",
    ]
    if not items:
        return "\n".join(standard_pack)

    merged = [f"• {x}" if not x.strip().startswith("•") else x.strip() for x in items]
    for sp in standard_pack:
        if not any(sp.lower().split("•")[-1].strip()[:18] in m.lower() for m in merged):
            merged.append(sp)
    return "\n".join(merged[:4])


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

    for s_idx, template in enumerate(strand_templates, start=1):
        strand_title = template[0]
        sub_items = template[1]

        strand_kwargs = {
            "area": area,
            "title": strand_title,
        }
        if "order" in strand_field_names:
            strand_kwargs["order"] = s_idx
        strand = CurriculumStrand.objects.create(**strand_kwargs)

        for sub_idx, item in enumerate(sub_items, start=1):
            sub_title = item[0]
            outcomes = _format_sample_outcomes(item[1], sub_title, area.name)
            inquiry_q = item[2]
            activities = item[3]
            if len(item) >= 7:
                lessons_count = int(item[6] or 2)
            elif len(item) >= 5:
                lessons_count = int(item[4] or 2)
            else:
                lessons_count = 2

            sub_kwargs = {
                "strand": strand,
                "title": sub_title,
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
    clean_grade = clean_grade or "Grade 9"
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
        ReferenceResource.objects.filter(area=scheme.area).order_by("id")[:4]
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

    lessons_per_week = max(1, min(int(scheme.lessons_per_week or 4), 10))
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
                    break_label=(blocking_ev.title or "HALF TERM").upper(),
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

        outcomes = _format_sample_outcomes(
            sub.learning_outcomes if sub else "",
            sub.title if sub else f"General {scheme.area.name}",
            scheme.area.name,
        )
        experiences = (
            sub.suggested_activities.strip()
            if sub and getattr(sub, "suggested_activities", "")
            else (
                f"The learner is guided to:\n"
                f"• use print or digital media to search for information on {sub.title if sub else scheme.area.name},\n"
                f"• practise key activities in groups and individually."
            )
        )

        entries_to_create.append(
            SchemeWeekEntry(
                scheme=scheme,
                week_number=week_num,
                lesson_number=lesson_num,
                planned_date=day,
                is_holiday_or_break=False,
                break_label="",
                sub_strand=sub,
                specific_learning_outcomes=outcomes,
                learning_experiences=experiences,
                assessment_method="• Rubrics\n• Observation Schedules\n• Checklists\n• Written Tests",
            )
        )

    created = SchemeWeekEntry.objects.bulk_create(entries_to_create)
    if default_resources:
        for entry in created:
            if not entry.is_holiday_or_break and entry.sub_strand_id:
                entry.reference_resources.set(default_resources)
    return created


def _set_cell_bg(cell, hex_color):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def _set_cell_margins(cell, top=70, bottom=70, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def _set_table_borders(table, color="000000", sz="6"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _prevent_row_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _repeat_header(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _build_scheme_docx_bytes(scheme, school_name="", custom_title="", teacher_name=""):
    document = docx.Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)

    area = scheme.area
    grade_label = getattr(area, "grade_label", "Grade 9") or "Grade 9"
    area_name = getattr(area, "name", "Learning Area") or "Learning Area"
    school_val = (school_name or "").strip() or "................................."
    teacher_val = (
        (teacher_name or "").strip()
        or (
            getattr(
                getattr(getattr(scheme, "teacher", None), "user", None),
                "get_full_name",
                lambda: "",
            )()
            if getattr(scheme, "teacher", None)
            else ""
        )
        or "................................."
    )
    term_roman = _format_roman_term(scheme.term)
    heading_text = (
        (custom_title or "").strip()
        or f"{grade_label.upper()} {area_name.upper()} SCHEMES OF WORK"
    )

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    mp = document.add_paragraph()
    mp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    mp.paragraph_format.space_before = Pt(0)
    mp.paragraph_format.space_after = Pt(6)
    mr = mp.add_run(
        f"SCHOOL {school_val}     TERM {term_roman} ({scheme.academic_year})          TEACHERS NAME {teacher_val}"
    )
    mr.bold = True
    mr.font.size = Pt(8.5)
    mr.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    col_widths = [
        Inches(0.36),  # Wk
        Inches(0.42),  # LSN
        Inches(1.05),  # strand
        Inches(1.05),  # Sub-strand
        Inches(2.15),  # Lesson Learning Outcomes
        Inches(1.05),  # Key Inquiry Question(s)
        Inches(1.55),  # Learning Experiences
        Inches(1.25),  # Learning Resources
        Inches(0.96),  # Assessment Methods
        Inches(0.80),  # Refl
    ]
    headers = [
        "Wk",
        "LSN",
        "strand",
        "Sub-strand",
        "Lesson Learning Outcomes",
        "Key Inquiry Question(s)",
        "Learning Experiences",
        "Learning Resources",
        "Assessment Methods",
        "Refl",
    ]

    entries = list(
        scheme.entries.select_related("sub_strand__strand")
        .prefetch_related("reference_resources")
        .order_by("week_number", "lesson_number", "id")
    )

    tbl = document.add_table(rows=1 + len(entries), cols=10)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    _repeat_header(hdr_row)
    _prevent_row_split(hdr_row)
    for idx, text in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = col_widths[idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
        _set_cell_bg(cell, "FFFFFF")
        _set_cell_margins(cell, top=65, bottom=65, left=50, right=50)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(7.8)
        run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    last_strand_title = ""
    for row_idx, entry in enumerate(entries, start=1):
        row = tbl.rows[row_idx]
        _prevent_row_split(row)

        if entry.is_holiday_or_break:
            first_cell = row.cells[0]
            first_cell.width = col_widths[0]
            _set_cell_bg(first_cell, "FEF9C3")
            _set_cell_margins(first_cell, top=80, bottom=80, left=50, right=50)
            p0 = first_cell.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r0 = p0.add_run(str(entry.week_number))
            r0.bold = True
            r0.font.size = Pt(8)
            r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

            merged = row.cells[1].merge(row.cells[9])
            _set_cell_bg(merged, "FEF9C3")
            _set_cell_margins(merged, top=80, bottom=80, left=70, right=70)
            pm = merged.paragraphs[0]
            pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
            rm = pm.add_run((entry.break_label or "HALF TERM").upper())
            rm.bold = True
            rm.font.size = Pt(8.5)
            rm.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
            continue

        sub = entry.sub_strand
        raw_strand = getattr(getattr(sub, "strand", None), "title", "") or ""
        strand_display = ""
        if raw_strand and raw_strand != last_strand_title:
            strand_display = raw_strand.upper()
            last_strand_title = raw_strand

        sub_title = getattr(sub, "title", "") or "Rationalized Sub-Strand"
        outcomes_text = _format_sample_outcomes(
            entry.specific_learning_outcomes
            or (getattr(sub, "learning_outcomes", "") if sub else ""),
            sub_title,
            area_name,
        )
        kiq_text = (getattr(sub, "key_inquiry_questions", "") if sub else "") or (
            f"How do we apply {sub_title} in everyday situations?"
        )
        exp_text = (
            entry.learning_experiences
            or (getattr(sub, "suggested_activities", "") if sub else "")
            or f"The learner is guided to:\n• explore and practise {sub_title}."
        )
        res_list = (
            list(entry.reference_resources.all())
            if hasattr(entry, "reference_resources")
            else []
        )
        res_text = _format_varied_resources(res_list, area_name, grade_label)
        assess_text = (
            entry.assessment_method
            or "• Rubrics\n• Observation Schedules\n• Checklists\n• Written Tests"
        )
        refl_text = getattr(entry, "reflection", "") or ""

        values = [
            str(entry.week_number),
            str(entry.lesson_number),
            strand_display,
            sub_title,
            outcomes_text,
            kiq_text,
            exp_text,
            res_text,
            assess_text,
            refl_text,
        ]

        for c_i, val in enumerate(values):
            cell = row.cells[c_i]
            cell.width = col_widths[c_i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_bg(cell, "FFFFFF")
            _set_cell_margins(cell, top=60, bottom=60, left=50, right=50)

            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08

            r = p.add_run(val)
            r.bold = c_i in (0, 2)
            r.font.size = Pt(7.6)
            r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


class SchemeOfWorkDocxExportView(APIView):
    """Exports a generated Scheme of Work as a Word (.docx) document matching sample layout."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )
        scheme = get_object_or_404(
            SchemeOfWork.objects.select_related(
                "area", "classroom", "teacher__user"
            ).prefetch_related(
                "entries__sub_strand__strand", "entries__reference_resources"
            ),
            pk=pk,
        )
        school_name = request.query_params.get("school_name", "")
        custom_title = request.query_params.get("title", "")
        teacher_name = request.query_params.get("teacher_name", "")

        docx_bytes = _build_scheme_docx_bytes(
            scheme,
            school_name=school_name,
            custom_title=custom_title,
            teacher_name=teacher_name,
        )
        safe_slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            f"{scheme.area.grade_label}-{scheme.area.name}-{scheme.term}-{scheme.academic_year}".lower(),
        ).strip("-")
        filename = f"{safe_slug or 'scheme-of-work'}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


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
    serializer_class = SchemeOfWorkSerializer

    def get_queryset(self):
        qs = SchemeOfWork.objects.select_related(
            "teacher__user", "classroom", "area"
        ).prefetch_related(
            "entries__sub_strand__strand", "entries__reference_resources"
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
        academic_year = self.request.query_params.get("academic_year")
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        term = self.request.query_params.get("term")
        if term:
            qs = qs.filter(term=term)
        return qs.order_by("-id")

    def _prepare_payload_with_area(self, request):
        classroom_id = request.data.get("classroom")
        classroom = (
            Classroom.objects.filter(pk=classroom_id).first()
            if classroom_id not in (None, "", "null", "undefined")
            else None
        )
        resolved_area = _resolve_or_create_area(
            area_id=request.data.get("area"),
            area_name=request.data.get("area_name", ""),
            grade_label=request.data.get("grade_label", ""),
            classroom=classroom,
        )
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        if resolved_area:
            data["area"] = resolved_area.id
        return data, resolved_area

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        teacher = _get_teacher(request.user)
        if not teacher and not request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        prepared_data, resolved_area = self._prepare_payload_with_area(request)
        serializer = self.get_serializer(data=prepared_data)
        serializer.is_valid(raise_exception=True)

        area = serializer.validated_data.get("area") or resolved_area
        if area:
            _seed_default_strands_for_area(area)

        scheme = serializer.save(teacher=teacher, area=area)
        events = list(
            SchoolCalendarEvent.objects.filter(
                academic_year=scheme.academic_year,
                term=scheme.term,
            )
        )
        _build_scheme_entries(scheme, events)

        output_serializer = self.get_serializer(scheme)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class SchemeOfWorkDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SchemeOfWorkSerializer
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
        qs = LessonPlan.objects.select_related(
            "teacher__user", "classroom", "sub_strand"
        )
        teacher = _get_teacher(self.request.user)
        if teacher and not self.request.user.is_staff:
            qs = qs.filter(teacher=teacher)
        classroom_id = self.request.query_params.get("classroom")
        if classroom_id:
            qs = qs.filter(classroom_id=classroom_id)
        return qs.order_by("-id")

    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )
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
            or "By the end of the lesson, the learner should be able to:\na) identify key concepts,\nb) demonstrate skills,\nc) appreciate relevance in daily life.",
        )


class LessonPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer
    queryset = LessonPlan.objects.select_related(
        "teacher__user", "classroom", "sub_strand"
    )


class LessonPlanAIDraftView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name_input = str(request.data.get("area_name") or "").strip()
        grade_label_input = str(request.data.get("grade_label") or "").strip()
        sub_strand_id = request.data.get("sub_strand")
        duration = int(request.data.get("duration_minutes") or 35)
        school_name = str(request.data.get("school_name") or "").strip()

        classroom = (
            Classroom.objects.filter(pk=classroom_id).first()
            if classroom_id
            else None
        )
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
            strand_title=(
                sub_strand.strand.title
                if sub_strand and sub_strand.strand_id
                else ""
            ),
            area_name=effective_area_name,
            grade_label=effective_grade,
            class_name=classroom.name if classroom else "",
            learning_outcomes=sub_strand.learning_outcomes if sub_strand else "",
            key_inquiry_questions=(
                sub_strand.key_inquiry_questions if sub_strand else ""
            ),
            suggested_activities=(
                sub_strand.suggested_activities if sub_strand else ""
            ),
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
        return qs.order_by("-id")

    def perform_create(self, serializer):
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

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
                " ".join(
                    p for p in [u.first_name, st.surname, u.last_name] if p
                ).strip()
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
        teacher = _get_teacher(request.user)
        if not teacher and not request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name = request.data.get("area_name", "")
        grade_label = request.data.get("grade_label", "")
        sub_strand_id = request.data.get("sub_strand") or None
        term = request.data.get("term", "T1")
        academic_year = int(
            request.data.get("academic_year") or timezone.localdate().year
        )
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
            score_val = (
                None if score_raw in (None, "") else round(float(score_raw), 2)
            )
            defaults = {
                "rating_or_level": (item.get("rating_or_level") or "ME").strip(),
                "score_percent": score_val,
                "teacher_comment": (item.get("teacher_comment") or "").strip(),
                "assessed_on": timezone.localdate(),
            }
            if teacher is not None:
                defaults["teacher"] = teacher

            obj, _ = LearnerProgressRecord.objects.update_or_create(
                student=student,
                classroom=classroom,
                area=area,
                sub_strand=sub_strand,
                term=term,
                academic_year=academic_year,
                defaults=defaults,
            )
            saved.append(obj)

        return Response(
            {
                "saved_count": len(saved),
                "records": LearnerProgressRecordSerializer(saved, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )