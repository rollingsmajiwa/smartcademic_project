from datetime import timedelta
from io import BytesIO
import re

from django.db import transaction
from django.db.models import Q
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

HALF_TERM_RE = re.compile(r"\b(?:half[\s-]*term|mid[\s-]*term)\b", re.IGNORECASE)

CBC_LEVEL_LABELS = {
    "EE": "Exceeding Expectations",
    "ME": "Meeting Expectations",
    "AE": "Approaching Expectations",
    "BE": "Below Expectations",
}

GRADE_PATTERNS = [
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
]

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
                "Listening and Speaking",
                [
                    (
                        "Attentive Listening and Oral Expression",
                        "How do we listen carefully and speak clearly in everyday situations?",
                        "The learner is guided to:\n• listen to stories, rhymes, and songs and identify key messages,\n• speak clearly in short sentences during class and group activities.",
                        3,
                    ),
                ],
            ),
            (
                "Reading and Writing Readiness",
                [
                    (
                        "Print Awareness and Emergent Writing",
                        "How do pictures, symbols, and marks prepare us for reading and writing?",
                        "The learner is guided to:\n• talk about pictures, storybooks, and familiar symbols,\n• practise tracing, pattern making, and emergent writing.",
                        3,
                    ),
                ],
            ),
            (
                "Numbers and Measurement",
                [
                    (
                        "Sorting, Counting and Everyday Comparisons",
                        "How do we group, count, and compare objects around us?",
                        "The learner is guided to:\n• sort and group objects by colour, size, and shape,\n• count objects and compare sizes, lengths, and quantities.",
                        3,
                    ),
                ],
            ),
            (
                "Our Environment and Creative Expression",
                [
                    (
                        "Caring for Surroundings and Creative Play",
                        "How do we care for our environment and express ideas creatively?",
                        "The learner is guided to:\n• observe clean and safe habits in the school compound,\n• colour, draw, sing, and engage in guided creative activities.",
                        3,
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
                "Listening, Speaking, Reading and Writing",
                [
                    (
                        "Phonics, Vocabulary and Guided Comprehension",
                        "How do sounds, new words, and reading help us understand texts?",
                        "The learner is guided to:\n• identify target letter sounds and practise blending words,\n• read short passages and write neat words and sentences.",
                        3,
                    ),
                ],
            ),
            (
                "Numbers",
                [
                    (
                        "Whole Numbers, Place Value and Basic Operations",
                        "How do place value and number operations help us solve daily problems?",
                        "The learner is guided to:\n• identify place value and count/order numbers accurately,\n• carry out addition, subtraction, multiplication, and division tasks.",
                        3,
                    ),
                ],
            ),
            (
                "Measurement and Geometry",
                [
                    (
                        "Length, Mass, Capacity, Time and Shapes",
                        "How do we measure quantities and recognize shapes in daily life?",
                        "The learner is guided to:\n• measure length, mass, capacity, and time using standard/non-standard units,\n• identify and draw basic 2D shapes.",
                        3,
                    ),
                ],
            ),
            (
                "Environment and Creative Activities",
                [
                    (
                        "Hygiene, Environmental Care and Creative Making",
                        "How do hygiene, environmental care, and creative activities support daily life?",
                        "The learner is guided to:\n• discuss personal hygiene and keeping the environment clean,\n• make simple creative items using safe, accessible materials.",
                        3,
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
                "Foundational Concepts and Inquiry",
                [
                    (
                        "Core Principles and Structured Investigation",
                        "How do core concepts and investigations help us understand everyday topics?",
                        "The learner is guided to:\n• search print or digital media for information on key concepts,\n• discuss findings in groups and complete structured exercises.",
                        3,
                    ),
                ],
            ),
            (
                "Practical Skills and Application",
                [
                    (
                        "Guided Practice and Problem Solving",
                        "How do we apply practical skills to solve real-life problems?",
                        "The learner is guided to:\n• carry out guided practical tasks and group problem-solving activities,\n• present work and review accuracy with peers and the teacher.",
                        3,
                    ),
                ],
            ),
            (
                "Values, Safety and Citizenship",
                [
                    (
                        "Safe Practices and Responsible Application",
                        "Why are safety, integrity, and responsibility important in daily tasks?",
                        "The learner is guided to:\n• identify safe practices and core values relevant to the topic,\n• apply learned skills responsibly in school and home tasks.",
                        3,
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
                "Foundational Concepts and Inquiry",
                [
                    (
                        "Core Concepts and Structured Analysis",
                        "How do core concepts and structured analysis help solve real-world problems?",
                        "The learner is guided to:\n• use print or digital media to search for information on core concepts,\n• analyse examples in groups and complete structured tasks.",
                        3,
                    ),
                ],
            ),
            (
                "Practical Application and Problem Solving",
                [
                    (
                        "Applied Tasks and Skill Demonstration",
                        "How do we apply practical skills and procedures to everyday tasks?",
                        "The learner is guided to:\n• carry out guided practical or analytical activities in pairs/groups,\n• demonstrate procedures accurately and record findings.",
                        3,
                    ),
                ],
            ),
            (
                "Safety, Standards and Everyday Relevance",
                [
                    (
                        "Safe Practice and Real-Life Application",
                        "How do safety standards and real-life applications guide responsible practice?",
                        "The learner is guided to:\n• apply safety rules and quality standards during tasks,\n• discuss real-life applications and complete formative checks.",
                        3,
                    ),
                ],
            ),
        ],
    },
}

# Fallback strand templates used only when a newly created area has zero strands in DB
AREA_SPECIFIC_STRANDS = {
    "mathematics": [
        (
            "Numbers",
            [
                (
                    "Whole Numbers and Place Value",
                    "How do place value and number relationships help us work with large numbers?",
                    "The learner is guided to:\n• identify place value and total value of digits using charts and place value blocks,\n• read, write, round off, and order numbers in real-life contexts.",
                    3,
                ),
                (
                    "Operations on Whole Numbers",
                    "How do we apply number operations accurately to solve everyday problems?",
                    "The learner is guided to:\n• perform combined operations following order of operations,\n• solve real-life word problems involving whole numbers.",
                    3,
                ),
                (
                    "Fractions, Decimals and Percentages",
                    "How are fractions, decimals, and percentages related and used in daily life?",
                    "The learner is guided to:\n• convert between fractions, decimals, and percentages using visual aids,\n• solve practical problems involving fractions, decimals, and percentages.",
                    3,
                ),
                (
                    "Ratios, Proportions and Rates",
                    "How do ratios, proportions, and rates help compare quantities in daily life?",
                    "The learner is guided to:\n• express quantities as ratios and proportions in practical contexts,\n• calculate rates and share quantities proportionally.",
                    2,
                ),
            ],
        ),
        (
            "Algebra",
            [
                (
                    "Algebraic Expressions",
                    "How do we form and simplify algebraic expressions to represent real situations?",
                    "The learner is guided to:\n• form algebraic expressions from word statements and everyday scenarios,\n• simplify algebraic expressions by collecting like terms and expanding brackets.",
                    3,
                ),
                (
                    "Linear Equations and Inequalities",
                    "How are linear equations and inequalities used to find unknown values?",
                    "The learner is guided to:\n• form and solve linear equations in one or two unknowns,\n• represent and solve simple linear inequalities.",
                    3,
                ),
            ],
        ),
        (
            "Measurement",
            [
                (
                    "Length, Perimeter and Area",
                    "How do we measure length and calculate perimeter and area of shapes accurately?",
                    "The learner is guided to:\n• convert metric units of length and area accurately,\n• calculate perimeter and area of plane figures in practical contexts.",
                    3,
                ),
                (
                    "Volume, Capacity, Mass, Time and Money",
                    "How do we use volume, capacity, mass, time, and money calculations in daily life?",
                    "The learner is guided to:\n• calculate volume and capacity of solids and containers,\n• solve everyday problems involving mass, time, speed, and money.",
                    3,
                ),
            ],
        ),
        (
            "Geometry",
            [
                (
                    "Angles, Lines and Geometric Constructions",
                    "How do angle properties and geometric constructions help describe shapes and spaces?",
                    "The learner is guided to:\n• identify angle relationships on straight lines and intersecting/parallel lines,\n• construct angles, triangles, and geometric figures using instruments.",
                    3,
                ),
                (
                    "Polygons, Circles and Solids",
                    "What properties distinguish polygons, circles, and 3D geometric solids?",
                    "The learner is guided to:\n• identify properties of regular/irregular polygons and circle parts,\n• relate nets and properties of common 3D solids.",
                    2,
                ),
            ],
        ),
        (
            "Data Handling",
            [
                (
                    "Data Collection, Representation and Interpretation",
                    "How do we collect, organize, and interpret data to make informed decisions?",
                    "The learner is guided to:\n• collect and organize data into frequency tables,\n• draw and interpret bar graphs, pie charts, or line graphs and find averages.",
                    2,
                ),
            ],
        ),
    ],
    "pre-technical studies": [
        (
            "Foundations of Pre-Technical Studies",
            [
                (
                    "Safety on Raised Platforms",
                    "How do we ensure safety when working on raised platforms in technical environments?",
                    "The learner is guided to:\n• observe raised platforms and identify potential hazards in the locality,\n• discuss guardrails, stable footing, PPE, and safe tool handling,\n• sketch platforms and demonstrate safe work practices.",
                    2,
                ),
                (
                    "Handling Hazardous Substances",
                    "How are hazardous substances identified, handled safely, and disposed of?",
                    "The learner is guided to:\n• examine hazard symbols on charts, labels, or digital media,\n• classify substances and analyse safe storage and disposal procedures,\n• practise safe handling precautions under supervision.",
                    2,
                ),
                (
                    "Self-Exploration and Career Development",
                    "How do personal talents and interests guide career choices in Pre-Technical Studies?",
                    "The learner is guided to:\n• identify personal talents, abilities, and areas of interest,\n• research careers in technical, ICT, and business fields using print or digital media,\n• present career profiles.",
                    2,
                ),
            ],
        ),
        (
            "Communication in Pre-Technical Studies",
            [
                (
                    "Oblique Projection",
                    "How is oblique projection used to communicate object shapes and dimensions clearly?",
                    "The learner is guided to:\n• observe oblique drawings and identify front face, receding axis, and dimensions,\n• construct neat oblique drawings (cavalier and cabinet) using drawing instruments,\n• dimension and label drawings accurately.",
                    3,
                ),
            ],
        ),
        (
            "Materials for Production",
            [
                (
                    "Wood",
                    "How are wood types classified, prepared, and seasoned for production?",
                    "The learner is guided to:\n• inspect wood samples and classify wood by physical characteristics (hardwood and softwood),\n• discuss timber conversion and seasoning methods using charts and digital media.",
                    3,
                ),
                (
                    "Handling Waste Materials",
                    "How are waste materials handled, reduced, reused, recycled, and disposed of safely?",
                    "The learner is guided to:\n• identify waste materials in the locality and discuss safe handling methods,\n• practise reducing, reusing, recycling, and safe disposal of waste materials.",
                    3,
                ),
            ],
        ),
        (
            "Tools and Production",
            [
                (
                    "Holding Tools",
                    "How are holding tools selected, used safely, and maintained in production?",
                    "The learner is guided to:\n• identify holding tools (vices, clamps, pliers, tongs, clips) and their uses,\n• select and use holding tools safely for given tasks,\n• clean, inspect, and store holding tools properly.",
                    2,
                ),
                (
                    "Driving Tools",
                    "How are driving tools used safely and cared for during practical tasks?",
                    "The learner is guided to:\n• identify driving tools (hammers, mallets, screwdrivers, punches, spanners) and their uses,\n• select and use driving tools safely for given tasks,\n• clean, inspect, and store driving tools properly.",
                    2,
                ),
            ],
        ),
    ],
    "integrated science": [
        (
            "Scientific Investigation",
            [
                (
                    "Laboratory Safety and Apparatus",
                    "Why are laboratory safety rules and proper apparatus handling essential in science?",
                    "The learner is guided to:\n• identify laboratory hazards, safety symbols, and first-aid basics,\n• identify common laboratory apparatus and demonstrate safe handling.",
                    2,
                ),
            ],
        ),
        (
            "Matter",
            [
                (
                    "Mixtures, Elements, Compounds and Physical Changes",
                    "How do we separate mixtures and distinguish physical from chemical changes?",
                    "The learner is guided to:\n• separate mixtures using appropriate methods such as filtration, evaporation, or distillation,\n• investigate physical and chemical changes and record observations.",
                    3,
                ),
            ],
        ),
        (
            "Living Things and Their Environment",
            [
                (
                    "Cells, Body Systems and Preventive Health",
                    "How do body systems function and how do healthy habits protect wellbeing?",
                    "The learner is guided to:\n• observe charts, models, or slides of cells and body systems,\n• discuss preventive health measures and hygiene practices.",
                    3,
                ),
            ],
        ),
        (
            "Force and Energy",
            [
                (
                    "Energy Transformations and Simple Circuits",
                    "How is energy transformed and used safely in everyday devices?",
                    "The learner is guided to:\n• trace energy transformations in everyday appliances and activities,\n• set up simple electrical circuits or energy demonstrations safely.",
                    2,
                ),
            ],
        ),
    ],
}


def _is_half_term_item(item) -> bool:
    if item is None:
        return False
    event_type = str(getattr(item, "event_type", "") or "").strip().upper()
    if event_type == "HALF_TERM":
        return True
    combined = " ".join(
        str(getattr(item, attr, "") or "")
        for attr in ("break_label", "title", "event_type")
    )
    return bool(HALF_TERM_RE.search(combined))


def _is_term_three(term_code: str) -> bool:
    return str(term_code or "").strip().upper() == "T3"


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


def _infer_grade_label(grade_label="", classroom=None) -> str:
    explicit = (grade_label or "").strip()
    if explicit:
        return explicit

    class_name = (getattr(classroom, "name", "") or "").strip()
    if class_name:
        for candidate in GRADE_PATTERNS:
            if re.search(rf"\b{re.escape(candidate)}\b", class_name, flags=re.I):
                return candidate
    return ""


def _format_roman_term(term_code: str) -> str:
    mapping = {"T1": "I", "T2": "II", "T3": "III"}
    return mapping.get(str(term_code or "").strip().upper(), str(term_code or ""))


def _format_term_word(term_code: str) -> str:
    mapping = {"T1": "One", "T2": "Two", "T3": "Three"}
    clean = str(term_code or "").strip()
    return mapping.get(clean.upper(), clean or "One")


def _extract_grade_number(grade_label: str) -> str:
    raw = str(grade_label or "").strip()
    m = re.match(r"^(?:Grade|Grd|G)\s*([1-9])$", raw, flags=re.I)
    return m.group(1) if m else raw


def _format_date_dmy(date_val) -> str:
    if not date_val:
        return ""
    if hasattr(date_val, "strftime"):
        return date_val.strftime("%d/%m/%Y")
    s = str(date_val).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else s


def _strip_curriculum_numbering(label: str) -> str:
    cleaned = re.sub(
        r"^(?:\d+(?:\.\d+)*\s+|\([A-Za-z0-9\s]+\)\s*)+",
        "",
        str(label or "").strip(),
    ).strip()
    return cleaned or str(label or "").strip()


def _clean_topic_label(sub_title: str, fallback: str = "") -> str:
    cleaned = _strip_curriculum_numbering(sub_title)
    cleaned = re.sub(
        r"\s*\((?:PP[12]|Grade\s*[1-9])\)\s*$", "", cleaned, flags=re.I
    ).strip()
    return cleaned or _strip_curriculum_numbering(fallback) or "the topic"


def _resolve_record_sub_strand_label(entry) -> str:
    entry_sub = getattr(entry, "sub_strand", None)
    if entry_sub and getattr(entry_sub, "title", ""):
        return _strip_curriculum_numbering(entry_sub.title)

    topic_raw = str(getattr(entry, "topic_or_work_done", "") or "").strip()
    if not topic_raw:
        return "-"

    entry_area = getattr(entry, "area", None)
    candidates = [topic_raw]
    if ":" in topic_raw:
        before_colon, after_colon = [p.strip() for p in topic_raw.split(":", 1)]
        if after_colon:
            candidates.insert(0, after_colon)
        if before_colon:
            candidates.append(before_colon)

    if entry_area:
        for cand in candidates:
            clean_cand = _strip_curriculum_numbering(cand)
            if not clean_cand:
                continue
            matched = (
                CurriculumSubStrand.objects.filter(
                    strand__area=entry_area, title__iexact=clean_cand
                ).first()
                or CurriculumSubStrand.objects.filter(
                    strand__area=entry_area, title__icontains=clean_cand
                ).first()
            )
            if matched and matched.title:
                return _strip_curriculum_numbering(matched.title)

    cleaned_topic = _strip_curriculum_numbering(topic_raw)
    return cleaned_topic or "-"


def _format_rating_label(rating_code: str) -> str:
    clean = str(rating_code or "").strip().upper()
    if not clean:
        return "-"
    full = CBC_LEVEL_LABELS.get(clean)
    return f"{clean} ({full})" if full else clean


def _format_learner_full_name(student) -> str:
    if not student:
        return "Unknown Learner"
    u = getattr(student, "user", None)
    parts = [
        getattr(u, "first_name", ""),
        getattr(student, "surname", ""),
        getattr(u, "last_name", ""),
    ]
    full = " ".join(p.strip() for p in parts if p and str(p).strip()).strip()
    return (
        full
        or (getattr(u, "get_full_name", lambda: "")() if u else "")
        or getattr(u, "username", "")
        or f"Learner #{getattr(student, 'id', '')}"
    )


def _format_sample_outcomes(
    raw_outcomes: str, sub_title: str, fallback_topic: str = ""
) -> str:
    header = "By the end of the sub strand, the learner should be able to:"
    topic = _clean_topic_label(sub_title, fallback_topic)
    text = (raw_outcomes or "").strip()

    item_lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if re.match(
            r"^by the end of (?:the\s+)?(?:lesson|sub[\s-]*strand)\b.*$",
            s,
            flags=re.I,
        ):
            continue
        m = re.match(r"^(?:[a-z]|[1-9])[.)]\s*(.+)$", s, flags=re.I)
        if m:
            item_lines.append(m.group(1).strip().rstrip(",;.") + ",")
        else:
            item_lines.append(s.rstrip(",;.") + ",")

    items = item_lines[:3]
    while len(items) < 3:
        if len(items) == 0:
            items.append(f"identify key concepts and features of {topic},")
        elif len(items) == 1:
            items.append(f"demonstrate and apply skills on {topic} accurately,")
        else:
            items.append(f"appreciate the use and value of {topic} in daily life,")

    letters = ("a", "b", "c")
    formatted_items = []
    for idx, item_txt in enumerate(items[:3]):
        punct = "." if idx == 2 else ","
        formatted_items.append(f"{letters[idx]}) {item_txt.rstrip(',;.')}{punct}")

    return f"{header}\n" + "\n".join(formatted_items)


def _format_numbered_lesson_outcomes(raw_outcomes: str, topic: str) -> str:
    clean_topic = _clean_topic_label(topic, "the sub strand")
    parsed = []
    for line in (raw_outcomes or "").splitlines():
        s = line.strip()
        if not s:
            continue
        if re.match(
            r"^by the end of (?:the\s+)?(?:lesson|sub[\s-]*strand)\b.*$",
            s,
            flags=re.I,
        ):
            continue
        m = re.match(r"^(?:[a-z]|[1-9])[.)]\s*(.+)$", s, flags=re.I)
        item = (m.group(1) if m else s).strip().rstrip(",;.")
        if item:
            parsed.append(item[0].upper() + item[1:] + ".")

    defaults = [
        f"Identify and explain key concepts of {clean_topic}.",
        f"Demonstrate and classify skills related to {clean_topic}.",
        f"Appreciate the application of {clean_topic} in daily life.",
    ]
    items = parsed[:3]
    while len(items) < 3:
        items.append(defaults[len(items)])
    return "\n".join(f"{i + 1}. {txt}" for i, txt in enumerate(items[:3]))


def _format_inquiry_question(
    raw_question: str, sub_title: str, strand_title: str = ""
) -> str:
    q = (raw_question or "").strip()
    if q and not re.search(r"\b(?:is|are)\s+-\s+applied\b", q, flags=re.I):
        return q
    topic = _clean_topic_label(sub_title, strand_title)
    return f"How is {topic} applied in day-to-day life?"


def _extract_sub_strand_resource_titles(sub_strand) -> list[str]:
    if not sub_strand:
        return []
    titles = []
    seen = set()
    candidates = []

    raw_suggested = getattr(sub_strand, "suggested_resources", None)
    if isinstance(raw_suggested, (list, tuple)):
        candidates.extend(raw_suggested)
    elif isinstance(raw_suggested, str) and raw_suggested.strip():
        candidates.extend(
            part.strip(" •\t-–")
            for part in re.split(r"[\n;]+", raw_suggested)
            if part.strip(" •\t-–")
        )

    if hasattr(sub_strand, "resources"):
        for res in sub_strand.resources.all():
            title = str(getattr(res, "title", "") or "").strip()
            if title:
                candidates.append(title)

    for item in candidates:
        title = (
            item.get("title")
            if isinstance(item, dict)
            else getattr(item, "title", item)
        )
        clean = str(title or "").strip(" •\t-–").strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            titles.append(clean)

    return titles


def _format_sub_strand_assessments(sub_strand) -> str:
    if not sub_strand:
        return ""
    raw = getattr(sub_strand, "assessment_methods", None)
    items = []
    if isinstance(raw, (list, tuple)):
        items = [
            str(x).strip(" •\t-–").strip()
            for x in raw
            if str(x).strip(" •\t-–").strip()
        ]
    elif isinstance(raw, str) and raw.strip():
        items = [
            line.strip(" •\t-–").strip()
            for line in re.split(r"[\n;]+", raw)
            if line.strip(" •\t-–").strip()
        ]
    return "\n".join(f"• {x}" for x in items)


def _format_sub_strand_non_formal(sub_strand) -> str:
    if not sub_strand:
        return ""
    raw = getattr(sub_strand, "non_formal_activities", None)
    if isinstance(raw, (list, tuple)):
        parts = [
            str(x).strip(" •\t-–").strip()
            for x in raw
            if str(x).strip(" •\t-–").strip()
        ]
        return "\n".join(f"• {p}" for p in parts)
    if isinstance(raw, str):
        return raw.strip()
    return ""


def _format_varied_resources(
    raw_resources: list, area_name: str, grade_label: str
) -> str:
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
        f"• Approved {grade_label} {area_name} Learner's Book & Teacher's Guide".strip(),
    ]
    if not items:
        return "\n".join(standard_pack)

    merged = [f"• {x}" if not x.strip().startswith("•") else x.strip() for x in items]
    for sp in standard_pack:
        if not any(
            sp.lower().split("•")[-1].strip()[:18] in m.lower() for m in merged
        ):
            merged.append(sp)
    return "\n".join(merged[:4])


def _seed_default_strands_for_area(area: CurriculumArea):
    if not area:
        return
    # Never overwrite or re-seed an area that already has strands in the database
    if CurriculumStrand.objects.filter(area=area).exists():
        return

    area_key = (area.name or "").strip().lower()
    if (
        area_key == "english"
        and (area.grade_label or "").strip().lower() == "grade 7"
    ):
        from .data.grade_7_english_kicd_seed_full import seed_grade_7_english

        seed_grade_7_english(
            subject_model=CurriculumArea,
            grade_model=None,
            strand_model=CurriculumStrand,
            sub_strand_model=CurriculumSubStrand,
            subject_name="English",
            grade_name="Grade 7",
            clear_existing=False,
        )
        return

    level_cfg = RATIONALIZED_CBC_CURRICULUM.get(
        area.level_label, RATIONALIZED_CBC_CURRICULUM["Junior School"]
    )
    strand_templates = AREA_SPECIFIC_STRANDS.get(
        area_key,
        level_cfg.get("default_strands", []),
    )

    strand_field_names = {f.name for f in CurriculumStrand._meta.get_fields()}
    sub_field_names = {f.name for f in CurriculumSubStrand._meta.get_fields()}

    for s_idx, (strand_title, sub_items) in enumerate(strand_templates, start=1):
        strand_kwargs = {
            "area": area,
            "title": strand_title,
        }
        if "order" in strand_field_names:
            strand_kwargs["order"] = s_idx
        strand = CurriculumStrand.objects.create(**strand_kwargs)

        for sub_idx, (sub_title, inquiry_q, activities, lessons_count) in enumerate(
            sub_items, start=1
        ):
            outcomes = _format_sample_outcomes("", sub_title, strand_title)
            clean_q = _format_inquiry_question(inquiry_q, sub_title, strand_title)
            sub_kwargs = {
                "strand": strand,
                "title": sub_title,
            }
            if "order" in sub_field_names:
                sub_kwargs["order"] = sub_idx
            if "learning_outcomes" in sub_field_names:
                sub_kwargs["learning_outcomes"] = outcomes
            if "key_inquiry_questions" in sub_field_names:
                sub_kwargs["key_inquiry_questions"] = clean_q
            if "suggested_activities" in sub_field_names:
                sub_kwargs["suggested_activities"] = activities
            if "suggested_lessons" in sub_field_names:
                sub_kwargs["suggested_lessons"] = int(lessons_count or 2)
            CurriculumSubStrand.objects.create(**sub_kwargs)


def _resolve_or_create_area(
    area_id=None, area_name="", grade_label="", classroom=None
):
    if area_id not in (None, "", "null", "undefined"):
        try:
            pk = int(area_id)
        except (TypeError, ValueError):
            pk = None
        if pk is not None:
            existing = CurriculumArea.objects.filter(pk=pk).first()
            if existing:
                return existing

    clean_name = (area_name or "").strip()
    if not clean_name:
        return None

    clean_grade = _infer_grade_label(grade_label=grade_label, classroom=classroom)

    area_qs = CurriculumArea.objects.filter(name__iexact=clean_name)
    if clean_grade:
        area_qs = area_qs.filter(grade_label__iexact=clean_grade)
    matched = area_qs.order_by("id").first()
    if matched:
        return matched

    effective_grade = clean_grade or "Grade 7"
    level_label = _infer_level_label(effective_grade)
    defaults = {"level_label": level_label}
    field_names = {f.name for f in CurriculumArea._meta.get_fields()}
    if "order" in field_names:
        defaults["order"] = CurriculumArea.objects.count() + 1

    created, _ = CurriculumArea.objects.get_or_create(
        name=clean_name,
        grade_label=effective_grade,
        defaults=defaults,
    )
    _seed_default_strands_for_area(created)
    return created


def _resolve_sub_strand_with_fallback(
    req_data, area, entry=None, serializer_sub=None
):
    if serializer_sub is not None:
        return serializer_sub

    raw_sub_id = req_data.get("sub_strand")
    if raw_sub_id not in (None, "", "null", "undefined"):
        try:
            sub_pk = int(raw_sub_id)
            found = (
                CurriculumSubStrand.objects.select_related("strand__area")
                .prefetch_related("resources")
                .filter(pk=sub_pk)
                .first()
            )
            if found:
                return found
            matched_entry = (
                SchemeWeekEntry.objects.select_related("sub_strand__strand__area")
                .filter(pk=sub_pk)
                .first()
            )
            if matched_entry and matched_entry.sub_strand:
                return matched_entry.sub_strand
        except (TypeError, ValueError):
            pass

    if entry and getattr(entry, "sub_strand_id", None):
        return entry.sub_strand

    raw_entry_id = req_data.get("scheme_entry")
    if raw_entry_id not in (None, "", "null", "undefined"):
        try:
            found_entry = (
                SchemeWeekEntry.objects.select_related("sub_strand__strand__area")
                .filter(pk=int(raw_entry_id))
                .first()
            )
            if found_entry and found_entry.sub_strand:
                return found_entry.sub_strand
        except (TypeError, ValueError):
            pass

    sub_title = _strip_curriculum_numbering(
        str(req_data.get("sub_strand_title") or req_data.get("topic") or "").strip()
    )
    strand_title = _strip_curriculum_numbering(
        str(req_data.get("strand_title") or req_data.get("strand") or "").strip()
    )
    if sub_title and area:
        matched = (
            CurriculumSubStrand.objects.select_related("strand__area")
            .prefetch_related("resources")
            .filter(strand__area=area, title__iexact=sub_title)
            .first()
        )
        if matched:
            return matched

        strand = (
            CurriculumStrand.objects.filter(
                area=area, title__iexact=strand_title
            ).first()
            if strand_title
            else CurriculumStrand.objects.filter(area=area).order_by("id").first()
        )
        if not strand:
            strand = CurriculumStrand.objects.create(
                area=area,
                title=strand_title or area.name,
            )
        return CurriculumSubStrand.objects.create(
            strand=strand,
            title=sub_title,
        )

    return None


def _get_teacher(user):
    if not user or not user.is_authenticated:
        return None
    teacher = getattr(user, "teacher_profile", None)
    if isinstance(teacher, Teacher):
        return teacher
    return Teacher.objects.filter(user=user).first()


def _apply_record_of_work_filters(qs, query_params):
    """Applies classroom, area, academic_year, and term filters to RecordOfWorkEntry."""
    classroom_id = query_params.get("classroom")
    if classroom_id not in (None, "", "null", "undefined"):
        try:
            qs = qs.filter(classroom_id=int(classroom_id))
        except (TypeError, ValueError):
            pass

    area_id = query_params.get("area")
    if area_id not in (None, "", "null", "undefined"):
        try:
            qs = qs.filter(area_id=int(area_id))
        except (TypeError, ValueError):
            pass

    academic_year = (
        query_params.get("academic_year") or query_params.get("year") or ""
    ).strip()
    if academic_year:
        try:
            year_int = int(academic_year)
            qs = qs.filter(
                Q(academic_year=year_int)
                | (Q(academic_year__isnull=True) & Q(date_taught__year=year_int))
            )
        except (TypeError, ValueError):
            pass

    term = (query_params.get("term") or "").strip()
    if term:
        qs = qs.filter(term__iexact=term)

    return qs


def _find_blocking_event(target_date, events, term_code=""):
    is_term_three = _is_term_three(term_code)
    for ev in events or []:
        if not getattr(ev, "blocks_teaching", False):
            continue
        if is_term_three and _is_half_term_item(ev):
            continue
        if ev.start_date <= target_date <= ev.end_date:
            return ev
    return None


def _build_revision_entry(scheme, day, week_num, lesson_num, first_sub):
    area_name = getattr(scheme.area, "name", "") or "the learning area"
    return SchemeWeekEntry(
        scheme=scheme,
        week_number=week_num,
        lesson_number=lesson_num,
        planned_date=day,
        is_holiday_or_break=False,
        break_label="",
        sub_strand=first_sub,
        specific_learning_outcomes=(
            "By the end of the sub strand, the learner should be able to:\n"
            f"a) recall key concepts and skills covered in previous {area_name} work,\n"
            f"b) complete guided revision tasks accurately to build readiness for the term,\n"
            "c) show confidence, focus, and willingness to participate in class revision."
        ),
        learning_experiences=(
            "The learner is guided to:\n"
            "• participate in a structured recap of prior concepts and key terms,\n"
            "• attempt guided revision exercises individually and in pairs,\n"
            "• review solutions and identify areas needing extra practice."
        ),
        assessment_method="• Oral Recap Questions\n• Revision Exercise & Checklists\n• Observation",
    )


def _build_scheme_entries(scheme, events):
    sub_strands = list(
        CurriculumSubStrand.objects.filter(strand__area=scheme.area)
        .select_related("strand")
        .prefetch_related("resources")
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
    total_weeks = max(1, (len(weekdays) + lessons_per_week - 1) // lessons_per_week)
    is_term_three = _is_term_three(getattr(scheme, "term", ""))

    has_calendar_half_term = any(
        getattr(ev, "blocks_teaching", False) and _is_half_term_item(ev)
        for ev in (events or [])
    )
    fallback_half_term_week = None
    if not is_term_three and not has_calendar_half_term and total_weeks >= 5:
        fallback_half_term_week = max(2, min(total_weeks - 1, (total_weeks // 2) + 1))

    first_sub = sub_strands[0] if sub_strands else None
    entries_to_create = []
    unit_idx = 0
    total_units = len(expanded_units)
    fallback_half_term_inserted = False

    current_week = 0
    next_week_after_break = None

    for idx, day in enumerate(weekdays):
        base_week = (idx // lessons_per_week) + 1
        lesson_num = (idx % lessons_per_week) + 1

        if next_week_after_break is not None:
            current_week = max(base_week, next_week_after_break)
            next_week_after_break = None
        else:
            current_week = max(base_week, current_week) if current_week else base_week

        if current_week == 1 and lesson_num == 1:
            entries_to_create.append(
                _build_revision_entry(scheme, day, current_week, lesson_num, first_sub)
            )
            continue

        blocking_ev = _find_blocking_event(day, events, term_code=scheme.term)
        if blocking_ev:
            ev_title = (blocking_ev.title or "").strip()
            break_title = (
                "HALF TERM"
                if _is_half_term_item(blocking_ev)
                else (ev_title or "BREAK").upper()
            )
            entries_to_create.append(
                SchemeWeekEntry(
                    scheme=scheme,
                    week_number=current_week,
                    lesson_number=lesson_num,
                    planned_date=day,
                    is_holiday_or_break=True,
                    break_label=break_title,
                    sub_strand=None,
                    specific_learning_outcomes="",
                    learning_experiences="",
                    assessment_method="",
                )
            )
            next_week_after_break = current_week + 1
            continue

        if (
            not is_term_three
            and fallback_half_term_week is not None
            and current_week == fallback_half_term_week
            and lesson_num == 1
            and not fallback_half_term_inserted
        ):
            fallback_half_term_inserted = True
            entries_to_create.append(
                SchemeWeekEntry(
                    scheme=scheme,
                    week_number=current_week,
                    lesson_number=lesson_num,
                    planned_date=day,
                    is_holiday_or_break=True,
                    break_label="HALF TERM",
                    sub_strand=None,
                    specific_learning_outcomes="",
                    learning_experiences="",
                    assessment_method="",
                )
            )
            next_week_after_break = current_week + 1
            continue

        sub = expanded_units[unit_idx % total_units] if total_units > 0 else None
        unit_idx += 1

        strand_title = (
            sub.strand.title.strip()
            if sub and getattr(sub, "strand", None) and sub.strand.title
            else "Core Concepts and Inquiry"
        )
        sub_title = (
            sub.title.strip()
            if sub and sub.title
            else f"{strand_title} Practice"
        )
        outcomes = _format_sample_outcomes(
            sub.learning_outcomes if sub else "",
            sub_title,
            strand_title,
        )
        experiences = (
            sub.suggested_activities.strip()
            if sub and getattr(sub, "suggested_activities", "")
            else (
                f"The learner is guided to:\n"
                f"• use print or digital media to search for information on {sub_title},\n"
                f"• practise key activities in groups and individually."
            )
        )
        assessment_val = (
            _format_sub_strand_assessments(sub)
            or "• Rubrics\n• Observation Schedules\n• Checklists\n• Written Tests"
        )

        entries_to_create.append(
            SchemeWeekEntry(
                scheme=scheme,
                week_number=current_week,
                lesson_number=lesson_num,
                planned_date=day,
                is_holiday_or_break=False,
                break_label="",
                sub_strand=sub,
                specific_learning_outcomes=outcomes,
                learning_experiences=experiences,
                assessment_method=assessment_val,
            )
        )

    created = SchemeWeekEntry.objects.bulk_create(entries_to_create)
    resource_cache = {}
    for entry in created:
        if entry.is_holiday_or_break or not entry.sub_strand_id:
            continue
        sub = entry.sub_strand
        sub_titles = _extract_sub_strand_resource_titles(sub)
        if sub_titles:
            entry_res_objs = []
            for r_title in sub_titles[:4]:
                cache_key = (scheme.area_id, r_title.lower())
                if cache_key not in resource_cache:
                    res_obj = (
                        ReferenceResource.objects.filter(
                            area=scheme.area, title__iexact=r_title
                        ).first()
                        or ReferenceResource.objects.create(
                            area=scheme.area,
                            sub_strand=sub,
                            title=r_title,
                        )
                    )
                    resource_cache[cache_key] = res_obj
                entry_res_objs.append(resource_cache[cache_key])
            entry.reference_resources.set(entry_res_objs)
        elif default_resources:
            entry.reference_resources.set(default_resources)
    return created


def _normalize_entries_for_export(raw_entries, term_code=""):
    is_term_three = _is_term_three(term_code)
    current_week = 0
    next_week_after_break = None
    normalized = []

    for entry in raw_entries or []:
        is_break = bool(getattr(entry, "is_holiday_or_break", False))
        if is_break and is_term_three and _is_half_term_item(entry):
            continue

        raw_week = getattr(entry, "week_number", None)
        has_explicit_week = isinstance(raw_week, int) and raw_week > 0

        if is_break:
            break_week = raw_week if has_explicit_week else max(1, current_week + 1)
            current_week = break_week
            next_week_after_break = break_week + 1
            normalized.append((entry, break_week))
            continue

        if next_week_after_break is not None:
            current_week = (
                max(raw_week, next_week_after_break)
                if has_explicit_week
                else next_week_after_break
            )
            next_week_after_break = None
        elif has_explicit_week:
            current_week = max(raw_week, current_week)
        elif current_week == 0:
            current_week = 1

        normalized.append((entry, current_week))

    return normalized


def _set_cell_bg(cell, hex_color):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def _set_cell_margins(cell, top=70, bottom=70, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [
        ("top", top),
        ("bottom", bottom),
        ("left", left),
        ("right", right),
    ]:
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


def _build_learner_progress_docx_bytes(
    records,
    classroom=None,
    area=None,
    sub_strand=None,
    school_name="",
    custom_title="",
    teacher_name="",
    tsc_number="",
    academic_year="",
    term_code="",
    area_name="",
    grade_label="",
):
    document = docx.Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)

    first_rec = records[0] if records else None
    resolved_classroom = classroom or getattr(first_rec, "classroom", None)
    resolved_area = area or getattr(first_rec, "area", None)
    resolved_sub = sub_strand or getattr(first_rec, "sub_strand", None)

    resolved_area_name = (
        (area_name or "").strip()
        or (getattr(resolved_area, "name", "") or "").strip()
        or "All Learning Areas"
    )
    resolved_grade = (
        (grade_label or "").strip()
        or (getattr(resolved_area, "grade_label", "") or "").strip()
        or (getattr(resolved_classroom, "name", "") or "").strip()
        or "................................."
    )
    resolved_sub_label = (
        _strip_curriculum_numbering(getattr(resolved_sub, "title", "") or "")
        if resolved_sub
        else "All Sub-Strands / Overall"
    )
    resolved_year = (
        str(academic_year or "").strip()
        or str(getattr(first_rec, "academic_year", "") or "")
        or str(timezone.localdate().year)
    )
    resolved_term = (
        (term_code or "").strip()
        or (getattr(first_rec, "term", "") or "").strip()
        or "T1"
    )
    term_roman = _format_roman_term(resolved_term)
    school_val = (school_name or "").strip() or "................................."
    teacher_val = (teacher_name or "").strip() or "................................."
    tsc_val = (tsc_number or "").strip() or "......................"
    heading_text = (custom_title or "").strip() or "LEARNER PROGRESS RECORD"

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_rows = [
        ("Administrative Details", ""),
        ("School", school_val),
        ("Year", resolved_year),
        ("Term", f"Term {term_roman}"),
        ("Subject/Learning Area", resolved_area_name),
        ("Grade / Class", resolved_grade),
        ("Sub-Strand / Scope", resolved_sub_label),
        (
            "Teacher's Details",
            f"Name: {teacher_val}          TSC: {tsc_val}          Signature: ......................",
        ),
    ]
    meta_tbl = document.add_table(rows=len(meta_rows), cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(meta_tbl)
    meta_widths = [Inches(2.10), Inches(8.69)]
    for m_idx, (label_txt, val_txt) in enumerate(meta_rows):
        mrow = meta_tbl.rows[m_idx]
        _prevent_row_split(mrow)
        is_section_hdr = m_idx in (0, len(meta_rows) - 1)
        c0 = mrow.cells[0]
        c1 = mrow.cells[1]
        c0.width = meta_widths[0]
        c1.width = meta_widths[1]
        _set_cell_bg(c0, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_bg(c1, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_margins(c0, top=45, bottom=45, left=60, right=60)
        _set_cell_margins(c1, top=45, bottom=45, left=60, right=60)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label_txt)
        r0.bold = True
        r0.font.size = Pt(7.8)
        r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val_txt)
        r1.bold = is_section_hdr
        r1.font.size = Pt(7.8)
        r1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    sp = document.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)

    col_widths = [
        Inches(0.50),
        Inches(1.15),
        Inches(2.35),
        Inches(1.75),
        Inches(0.95),
        Inches(1.05),
        Inches(3.34),
    ]
    headers = [
        "No.",
        "Adm. No.",
        "Learner Name",
        "Performance Level",
        "Score (%)",
        "Assessed On",
        "Teacher's Comment",
    ]

    tbl = document.add_table(rows=1 + max(len(records), 1), cols=7)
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

    if not records:
        empty_row = tbl.rows[1]
        _prevent_row_split(empty_row)
        merged = empty_row.cells[0].merge(empty_row.cells[6])
        _set_cell_bg(merged, "FFFFFF")
        _set_cell_margins(merged, top=80, bottom=80, left=70, right=70)
        pm = merged.paragraphs[0]
        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rm = pm.add_run("No Learner Progress records found for the selected filters.")
        rm.font.size = Pt(8)
        rm.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    else:
        for row_idx, rec in enumerate(records, start=1):
            row = tbl.rows[row_idx]
            _prevent_row_split(row)

            student = getattr(rec, "student", None)
            adm_no = str(getattr(student, "admission_number", "") or "-")
            learner_name = _format_learner_full_name(student)
            rating_disp = _format_rating_label(getattr(rec, "rating_or_level", ""))
            score_raw = getattr(rec, "score_percent", None)
            score_disp = (
                f"{score_raw:g}"
                if isinstance(score_raw, (int, float))
                else (str(score_raw).strip() if score_raw not in (None, "") else "-")
            )
            assessed_disp = _format_date_dmy(getattr(rec, "assessed_on", "")) or "-"
            comment_disp = str(getattr(rec, "teacher_comment", "") or "").strip() or "-"

            values = [
                str(row_idx),
                adm_no,
                learner_name,
                rating_disp,
                score_disp,
                assessed_disp,
                comment_disp,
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
                r.bold = c_i == 0
                r.font.size = Pt(7.6)
                r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _build_records_of_work_docx_bytes(
    entries,
    school_name="",
    custom_title="",
    teacher_name="",
    tsc_number="",
    academic_year="",
    term_code="",
    area_name="",
    grade_label="",
):
    document = docx.Document()
    section = document.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.45)
    section.bottom_margin = Inches(0.45)
    section.left_margin = Inches(0.45)
    section.right_margin = Inches(0.45)

    first_entry = entries[0] if entries else None
    first_area = getattr(first_entry, "area", None) if first_entry else None
    first_classroom = getattr(first_entry, "classroom", None) if first_entry else None
    first_teacher = getattr(first_entry, "teacher", None) if first_entry else None
    first_user = getattr(first_teacher, "user", None) if first_teacher else None

    resolved_area_name = (
        (area_name or "").strip()
        or (getattr(first_area, "name", "") or "").strip()
        or "All Learning Areas"
    )
    resolved_grade = (
        (grade_label or "").strip()
        or (getattr(first_area, "grade_label", "") or "").strip()
        or (getattr(first_classroom, "name", "") or "").strip()
        or "................................."
    )
    resolved_year = (
        str(academic_year or "").strip()
        or str(getattr(first_entry, "academic_year", "") or "")
        or str(
            getattr(getattr(first_entry, "date_taught", None), "year", "")
            or timezone.localdate().year
        )
    )
    resolved_term = (
        (term_code or "").strip()
        or (getattr(first_entry, "term", "") or "").strip()
        or "T1"
    )
    term_roman = _format_roman_term(resolved_term)
    school_val = (school_name or "").strip() or "................................."
    teacher_val = (
        (teacher_name or "").strip()
        or (getattr(first_teacher, "name", "") or "").strip()
        or (getattr(first_user, "get_full_name", lambda: "")() if first_user else "")
        or "................................."
    )
    tsc_val = (
        (tsc_number or "").strip()
        or (getattr(first_teacher, "tsc_number", "") or "").strip()
        or "......................"
    )
    heading_text = (custom_title or "").strip() or "RECORD OF WORK COVERED"

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_rows = [
        ("Administrative Details", ""),
        ("School", school_val),
        ("Year", resolved_year),
        ("Term", f"Term {term_roman}"),
        ("Subject/Learning Area", resolved_area_name),
        ("Grade / Class", resolved_grade),
        (
            "Teacher's Details",
            f"Name: {teacher_val}          TSC: {tsc_val}          Signature: ......................",
        ),
    ]
    meta_tbl = document.add_table(rows=len(meta_rows), cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(meta_tbl)
    meta_widths = [Inches(2.10), Inches(8.69)]
    for m_idx, (label_txt, val_txt) in enumerate(meta_rows):
        mrow = meta_tbl.rows[m_idx]
        _prevent_row_split(mrow)
        is_section_hdr = m_idx in (0, 6)
        c0 = mrow.cells[0]
        c1 = mrow.cells[1]
        c0.width = meta_widths[0]
        c1.width = meta_widths[1]
        _set_cell_bg(c0, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_bg(c1, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_margins(c0, top=45, bottom=45, left=60, right=60)
        _set_cell_margins(c1, top=45, bottom=45, left=60, right=60)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label_txt)
        r0.bold = True
        r0.font.size = Pt(7.8)
        r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val_txt)
        r1.bold = is_section_hdr
        r1.font.size = Pt(7.8)
        r1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    sp = document.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)

    col_widths = [
        Inches(0.55),
        Inches(0.95),
        Inches(1.30),
        Inches(1.50),
        Inches(2.45),
        Inches(1.25),
        Inches(1.79),
        Inches(1.00),
    ]
    headers = [
        "No.",
        "Date Taught",
        "Learning Area",
        "Sub-Strand",
        "Work Covered / Topic",
        "Status",
        "Remarks / Reflection",
        "Verification",
    ]

    tbl = document.add_table(rows=1 + max(len(entries), 1), cols=8)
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

    if not entries:
        empty_row = tbl.rows[1]
        _prevent_row_split(empty_row)
        merged = empty_row.cells[0].merge(empty_row.cells[7])
        _set_cell_bg(merged, "FFFFFF")
        _set_cell_margins(merged, top=80, bottom=80, left=70, right=70)
        pm = merged.paragraphs[0]
        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rm = pm.add_run("No Record of Work entries found for the selected filters.")
        rm.font.size = Pt(8)
        rm.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    else:
        for row_idx, entry in enumerate(entries, start=1):
            row = tbl.rows[row_idx]
            _prevent_row_split(row)

            entry_area = getattr(entry, "area", None)
            sub_title = _resolve_record_sub_strand_label(entry)
            status_label = (
                entry.get_status_display()
                if hasattr(entry, "get_status_display")
                else (getattr(entry, "status", "") or "")
            )
            verified_label = (
                "Verified"
                if (
                    getattr(entry, "approved_at", None)
                    or getattr(entry, "approved_by_id", None)
                )
                else "Pending"
            )

            values = [
                str(row_idx),
                _format_date_dmy(getattr(entry, "date_taught", "")),
                getattr(entry_area, "name", "") or resolved_area_name,
                sub_title,
                getattr(entry, "topic_or_work_done", "") or "",
                status_label,
                getattr(entry, "remarks", "") or "",
                verified_label,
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
                r.bold = c_i == 0
                r.font.size = Pt(7.6)
                r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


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
    grade_label = getattr(area, "grade_label", "") or ""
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
    heading_text = (custom_title or "").strip() or "SCHEME OF WORK TEMPLATE"

    tp = document.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(heading_text)
    tr.bold = True
    tr.font.size = Pt(12)
    tr.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    meta_rows = [
        ("Administrative Details", ""),
        ("School", school_val),
        ("Year", str(scheme.academic_year)),
        ("Term", f"Term {term_roman}"),
        ("Subject/Learning Area", area_name),
        ("Grade", grade_label),
        (
            "Teacher's Details",
            f"Name: {teacher_val}          TSC: ......................          Gender: ......................",
        ),
    ]
    meta_tbl = document.add_table(rows=len(meta_rows), cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(meta_tbl)
    meta_widths = [Inches(2.10), Inches(8.69)]
    for m_idx, (label_txt, val_txt) in enumerate(meta_rows):
        mrow = meta_tbl.rows[m_idx]
        _prevent_row_split(mrow)
        is_section_hdr = m_idx in (0, 6)
        c0 = mrow.cells[0]
        c1 = mrow.cells[1]
        c0.width = meta_widths[0]
        c1.width = meta_widths[1]
        _set_cell_bg(c0, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_bg(c1, "F1F5F9" if is_section_hdr else "FFFFFF")
        _set_cell_margins(c0, top=45, bottom=45, left=60, right=60)
        _set_cell_margins(c1, top=45, bottom=45, left=60, right=60)

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(label_txt)
        r0.bold = True
        r0.font.size = Pt(7.8)
        r0.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val_txt)
        r1.bold = is_section_hdr
        r1.font.size = Pt(7.8)
        r1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    sp = document.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)

    col_widths = [
        Inches(0.45),
        Inches(0.50),
        Inches(1.05),
        Inches(1.05),
        Inches(2.10),
        Inches(1.60),
        Inches(1.10),
        Inches(1.15),
        Inches(0.94),
        Inches(0.75),
    ]
    headers = [
        "Week",
        "Lesson",
        "Strand",
        "Sub Strand",
        "Lesson Learning Outcomes",
        "Learning Experiences",
        "Key Inquiry Questions(KIQ)",
        "Learning Resources",
        "Assessment",
        "Reflection",
    ]

    raw_entries = list(
        scheme.entries.select_related("sub_strand__strand")
        .prefetch_related("reference_resources", "sub_strand__resources")
        .order_by("week_number", "lesson_number", "id")
    )
    normalized_entries = _normalize_entries_for_export(
        raw_entries, term_code=scheme.term
    )

    tbl = document.add_table(rows=1 + len(normalized_entries), cols=10)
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
    for row_idx, (entry, week_num) in enumerate(normalized_entries, start=1):
        row = tbl.rows[row_idx]
        _prevent_row_split(row)

        if entry.is_holiday_or_break:
            first_cell = row.cells[0]
            first_cell.width = col_widths[0]
            _set_cell_bg(first_cell, "FEF9C3")
            _set_cell_margins(first_cell, top=80, bottom=80, left=50, right=50)
            p0 = first_cell.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r0 = p0.add_run(str(week_num))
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

        is_opening_revision = week_num == 1 and entry.lesson_number == 1
        sub = entry.sub_strand
        raw_strand = (
            "REVISION"
            if is_opening_revision
            else _strip_curriculum_numbering(
                getattr(getattr(sub, "strand", None), "title", "") or ""
            )
        )
        strand_display = ""
        if raw_strand and raw_strand.lower() != last_strand_title.lower():
            strand_display = raw_strand.upper()
            last_strand_title = raw_strand

        sub_title = (
            "Revision of Previous Work"
            if is_opening_revision
            else (
                _strip_curriculum_numbering(getattr(sub, "title", "") or "")
                or (f"{raw_strand} Practice" if raw_strand else "Sub-Strand")
            )
        )
        outcomes_text = _format_sample_outcomes(
            entry.specific_learning_outcomes
            or (getattr(sub, "learning_outcomes", "") if sub else ""),
            sub_title,
            raw_strand,
        )
        exp_text = (
            entry.learning_experiences
            or (getattr(sub, "suggested_activities", "") if sub else "")
            or f"The learner is guided to:\n• explore and practise {sub_title}."
        )
        kiq_text = (
            "Which previous concepts and skills do we need to review to get ready for this term?"
            if is_opening_revision
            else _format_inquiry_question(
                getattr(sub, "key_inquiry_questions", "") if sub else "",
                sub_title,
                raw_strand,
            )
        )
        res_list = (
            list(entry.reference_resources.all())
            if hasattr(entry, "reference_resources")
            else []
        )
        effective_resources = res_list or _extract_sub_strand_resource_titles(sub)
        res_text = _format_varied_resources(
            effective_resources, area_name, grade_label
        )
        assess_text = (
            entry.assessment_method
            or _format_sub_strand_assessments(sub)
            or "• Rubrics\n• Observation Schedules\n• Checklists\n• Written Tests"
        )
        refl_text = getattr(entry, "reflection", "") or ""

        values = [
            str(week_num),
            str(entry.lesson_number),
            strand_display,
            sub_title,
            outcomes_text,
            exp_text,
            kiq_text,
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


def _parse_lesson_steps(lesson_plan):
    s1 = (getattr(lesson_plan, "step_1", "") or "").strip()
    s2 = (getattr(lesson_plan, "step_2", "") or "").strip()
    s3 = (getattr(lesson_plan, "step_3", "") or "").strip()
    dev = (getattr(lesson_plan, "lesson_development", "") or "").strip()
    if not (s1 or s2 or s3) and dev:
        m1 = re.search(
            r"step\s*1\s*:\s*([\s\S]*?)(?=\n\s*step\s*2\s*:|$)", dev, re.I
        )
        m2 = re.search(
            r"step\s*2\s*:\s*([\s\S]*?)(?=\n\s*step\s*3\s*:|$)", dev, re.I
        )
        m3 = re.search(r"step\s*3\s*:\s*([\s\S]*?)$", dev, re.I)
        if m1 or m2 or m3:
            s1 = (m1.group(1) if m1 else "").strip()
            s2 = (m2.group(1) if m2 else "").strip()
            s3 = (m3.group(1) if m3 else "").strip()
        else:
            s1 = dev
    return s1, s2, s3


def _build_lesson_plan_docx_bytes(
    lesson_plan,
    school_name="",
    teacher_name="",
    tsc_number="",
    time_slot="",
):
    document = docx.Document()
    section = document.sections[0]
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    classroom = getattr(lesson_plan, "classroom", None)
    sub_strand = getattr(lesson_plan, "sub_strand", None)
    strand = getattr(sub_strand, "strand", None) if sub_strand else None
    area = getattr(lesson_plan, "area", None) or getattr(strand, "area", None)

    teacher_obj = getattr(lesson_plan, "teacher", None)
    teacher_user = getattr(teacher_obj, "user", None) if teacher_obj else None

    school_val = (
        (school_name or "").strip()
        or (getattr(lesson_plan, "school_name", "") or "").strip()
        or "........................................"
    )
    date_val = _format_date_dmy(getattr(lesson_plan, "lesson_date", ""))
    learning_area_val = (getattr(area, "name", "") or "").strip() or "Learning Area"
    time_val = (
        (time_slot or "").strip()
        or (getattr(lesson_plan, "time_slot", "") or "").strip()
        or f"{getattr(lesson_plan, 'duration_minutes', 40)} mins"
    )
    year_val = str(
        getattr(lesson_plan, "academic_year", "")
        or getattr(getattr(lesson_plan, "lesson_date", None), "year", "")
        or timezone.localdate().year
    )
    grade_raw = (
        (getattr(lesson_plan, "grade_label", "") or "").strip()
        or (getattr(area, "grade_label", "") or "").strip()
        or (getattr(classroom, "name", "") or "").strip()
    )
    grade_val = _extract_grade_number(grade_raw)
    term_val = _format_term_word(getattr(lesson_plan, "term", "T1"))

    teacher_val = (
        (teacher_name or "").strip()
        or (getattr(lesson_plan, "teacher_name", "") or "").strip()
        or (getattr(teacher_obj, "name", "") or "").strip()
        or (
            getattr(teacher_user, "get_full_name", lambda: "")()
            if teacher_user
            else ""
        )
        or "........................................"
    )
    tsc_val = (
        (tsc_number or "").strip()
        or (getattr(lesson_plan, "tsc_number", "") or "").strip()
        or (getattr(teacher_obj, "tsc_number", "") or "").strip()
        or "...................."
    )

    boys = int(getattr(lesson_plan, "roll_boys", 0) or 0)
    girls = int(getattr(lesson_plan, "roll_girls", 0) or 0)
    if boys == 0 and girls == 0 and classroom:
        roster_qs = StudentProfile.objects.filter(classroom=classroom)
        if roster_qs.exists():
            boys = roster_qs.filter(gender__iexact="Male").count()
            girls = roster_qs.filter(gender__iexact="Female").count()
            if boys == 0 and girls == 0:
                boys = roster_qs.count()
    total_roll = boys + girls

    strand_val = (
        (getattr(lesson_plan, "strand_title", "") or "").strip()
        or _strip_curriculum_numbering(getattr(strand, "title", "") or "")
        or learning_area_val
    )
    sub_strand_val = (
        (getattr(lesson_plan, "sub_strand_title", "") or "").strip()
        or _strip_curriculum_numbering(getattr(sub_strand, "title", "") or "")
        or learning_area_val
    )
    outcomes_val = _format_numbered_lesson_outcomes(
        getattr(lesson_plan, "learning_objectives", "") or "",
        sub_strand_val,
    )
    kiq_val = (
        (getattr(lesson_plan, "key_inquiry_question", "") or "").strip()
        or (getattr(sub_strand, "key_inquiry_questions", "") or "").strip()
        or f"How do the properties and applications of {sub_strand_val} relate to everyday life?"
    )
    sub_res_titles = _extract_sub_strand_resource_titles(sub_strand)
    resources_val = (
        (getattr(lesson_plan, "learning_resources", "") or "").strip()
        or (getattr(lesson_plan, "resources_and_notes", "") or "").strip()
        or ("\n".join(f"• {t}" for t in sub_res_titles) if sub_res_titles else "")
        or f"Charts, realia/models, approved {grade_raw} {learning_area_val} Learner's Book, laptop/projector displaying visuals on {sub_strand_val}.".strip()
    )
    intro_val = (getattr(lesson_plan, "introduction", "") or "").strip()

    step1_val, step2_val, step3_val = _parse_lesson_steps(lesson_plan)

    conclusion_val = (getattr(lesson_plan, "conclusion", "") or "").strip()
    extended_val = (
        (getattr(lesson_plan, "extended_activity", "") or "").strip()
        or _format_sub_strand_non_formal(sub_strand)
    )
    reflection_val = (getattr(lesson_plan, "reflection", "") or "").strip()

    legacy_cr = (getattr(lesson_plan, "conclusion_and_reflection", "") or "").strip()
    if not conclusion_val and not extended_val and legacy_cr:
        ext_m = re.search(
            r"extended\s*activity\s*:\s*([\s\S]*?)$", legacy_cr, re.I
        )
        conc_m = re.search(
            r"conclusion\s*:\s*([\s\S]*?)(?=\n\s*extended\s*activity\s*:|$)",
            legacy_cr,
            re.I,
        )
        if conc_m or ext_m:
            conclusion_val = (conc_m.group(1) if conc_m else "").strip()
            extended_val = (ext_m.group(1) if ext_m else "").strip()
        else:
            conclusion_val = legacy_cr

    title_p = document.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(6)
    r_title = title_p.add_run("LESSON PLAN")
    r_title.bold = True
    r_title.font.size = Pt(13)
    r_title.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    tbl = document.add_table(rows=6, cols=4)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)
    col_widths = [Inches(1.80), Inches(1.80), Inches(1.80), Inches(1.80)]
    for row in tbl.rows:
        _prevent_row_split(row)
        for idx, w in enumerate(col_widths):
            row.cells[idx].width = w
            row.cells[idx].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_margins(row.cells[idx], top=55, bottom=55, left=90, right=90)

    def write_pair(p, lbl, val, bold_val=False, size=9.5):
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        rl = p.add_run(lbl)
        rl.bold = True
        rl.font.size = Pt(size)
        rl.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        rv = p.add_run(val or "")
        rv.bold = bold_val
        rv.font.size = Pt(size)
        rv.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    r0 = tbl.cell(0, 0).merge(tbl.cell(0, 3))
    _set_cell_bg(r0, "E8EEF5")
    write_pair(r0.paragraphs[0], "Administrative Details", "")

    c1l = tbl.cell(1, 0).merge(tbl.cell(1, 1))
    c1r = tbl.cell(1, 2).merge(tbl.cell(1, 3))
    write_pair(c1l.paragraphs[0], "School: ", school_val)
    write_pair(c1r.paragraphs[0], "Date: ", date_val)

    c2l = tbl.cell(2, 0).merge(tbl.cell(2, 1))
    c2r = tbl.cell(2, 2).merge(tbl.cell(2, 3))
    write_pair(c2l.paragraphs[0], "Learning Area: ", learning_area_val)
    write_pair(c2r.paragraphs[0], "Time: ", time_val)

    c3l = tbl.cell(3, 0).merge(tbl.cell(3, 1))
    c3r = tbl.cell(3, 2).merge(tbl.cell(3, 3))
    write_pair(c3l.paragraphs[0], "Year: ", year_val)
    write_pair(c3r.paragraphs[0], "Grade: ", grade_val)

    c4 = tbl.cell(4, 0).merge(tbl.cell(4, 3))
    write_pair(c4.paragraphs[0], "Term: ", term_val)

    c5l = tbl.cell(5, 0).merge(tbl.cell(5, 1))
    c5r = tbl.cell(5, 2).merge(tbl.cell(5, 3))

    p_tl = c5l.paragraphs[0]
    write_pair(p_tl, "Teacher's Details", "")
    p_tn = c5l.add_paragraph()
    write_pair(p_tn, "Name: ", teacher_val)
    p_tt = c5l.add_paragraph()
    write_pair(p_tt, "TSC No: ", tsc_val)

    p_rl = c5r.paragraphs[0]
    write_pair(p_rl, "Roll", "")
    p_rb = c5r.add_paragraph()
    write_pair(p_rb, "Boys: ", str(boys))
    p_rg = c5r.add_paragraph()
    write_pair(p_rg, "Girls: ", str(girls))
    p_rt = c5r.add_paragraph()
    write_pair(p_rt, "Total: ", str(total_roll))

    def add_lp_section(heading, body, space_before=6):
        ph = document.add_paragraph()
        ph.paragraph_format.space_before = Pt(space_before)
        ph.paragraph_format.space_after = Pt(1)
        rh = ph.add_run(heading)
        rh.bold = True
        rh.font.size = Pt(10)
        rh.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        pb = document.add_paragraph()
        pb.paragraph_format.space_before = Pt(0)
        pb.paragraph_format.space_after = Pt(2)
        rb = pb.add_run(body or "")
        rb.font.size = Pt(9.5)
        rb.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    add_lp_section("Strand:", strand_val, space_before=8)
    add_lp_section("Sub- strand:", sub_strand_val, space_before=4)
    add_lp_section("Lesson learning outcomes:", outcomes_val, space_before=4)
    add_lp_section("Key Inquiry Question:", kiq_val, space_before=4)
    add_lp_section("Learning Resources:", resources_val, space_before=4)
    add_lp_section("Introduction", intro_val, space_before=6)

    pdev = document.add_paragraph()
    pdev.paragraph_format.space_before = Pt(6)
    pdev.paragraph_format.space_after = Pt(2)
    rdev = pdev.add_run("Lesson Development:")
    rdev.bold = True
    rdev.font.size = Pt(10)
    rdev.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    for step_lbl, step_txt in [
        ("Step1:", step1_val),
        ("Step 2:", step2_val),
        ("Step 3:", step3_val),
    ]:
        psh = document.add_paragraph()
        psh.paragraph_format.space_before = Pt(2)
        psh.paragraph_format.space_after = Pt(1)
        rsh = psh.add_run(step_lbl)
        rsh.bold = True
        rsh.font.size = Pt(9.5)
        rsh.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

        psb = document.add_paragraph()
        psb.paragraph_format.space_before = Pt(0)
        psb.paragraph_format.space_after = Pt(2)
        rsb = psb.add_run(step_txt or "")
        rsb.font.size = Pt(9.5)
        rsb.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    add_lp_section("Conclusion", conclusion_val, space_before=6)
    add_lp_section("Extended Activity", extended_val, space_before=4)
    add_lp_section("Reflection", reflection_val, space_before=4)

    buf = BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


class LessonPlanDocxExportView(APIView):
    """Exports a saved Lesson Plan as a Word (.docx) document matching CBC layout."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        lesson_plan = get_object_or_404(
            LessonPlan.objects.select_related(
                "teacher__user", "classroom", "area", "sub_strand__strand"
            ).prefetch_related("sub_strand__resources"),
            pk=pk,
        )

        qp = request.query_params
        docx_bytes = _build_lesson_plan_docx_bytes(
            lesson_plan,
            school_name=qp.get("school_name", ""),
            teacher_name=qp.get("teacher_name", ""),
            tsc_number=qp.get("tsc_number", ""),
            time_slot=qp.get("time_slot", ""),
        )

        topic_slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            (
                lesson_plan.sub_strand_title
                or (lesson_plan.sub_strand.title if lesson_plan.sub_strand else "")
                or "lesson-plan"
            ).lower(),
        ).strip("-")
        filename = f"{topic_slug or 'lesson-plan'}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class SchemeOfWorkDocxExportView(APIView):
    """Exports a generated Scheme of Work as a Word (.docx) document matching template layout."""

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
                "entries__sub_strand__strand",
                "entries__sub_strand__resources",
                "entries__reference_resources",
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


class RecordOfWorkDocxExportView(APIView):
    """Exports filtered Record of Work entries as a Word (.docx) document."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        base_qs = RecordOfWorkEntry.objects.select_related(
            "teacher__user", "classroom", "area", "sub_strand"
        )
        teacher = _get_teacher(request.user)
        if teacher and not request.user.is_staff:
            base_qs = base_qs.filter(teacher=teacher)

        qs = _apply_record_of_work_filters(base_qs, request.query_params)
        entries = list(qs.order_by("date_taught", "id"))

        # Fallback if strict term/year filter yields no rows but classroom/area entries exist
        if not entries and (
            request.query_params.get("classroom") or request.query_params.get("area")
        ):
            fallback_qs = base_qs
            classroom_id = request.query_params.get("classroom")
            if classroom_id not in (None, "", "null", "undefined"):
                try:
                    fallback_qs = fallback_qs.filter(classroom_id=int(classroom_id))
                except (TypeError, ValueError):
                    pass
            area_id = request.query_params.get("area")
            if area_id not in (None, "", "null", "undefined"):
                try:
                    fallback_qs = fallback_qs.filter(area_id=int(area_id))
                except (TypeError, ValueError):
                    pass
            entries = list(fallback_qs.order_by("date_taught", "id"))

        qp = request.query_params
        academic_year = (qp.get("academic_year") or qp.get("year") or "").strip()
        term_code = (qp.get("term") or "").strip()

        docx_bytes = _build_records_of_work_docx_bytes(
            entries,
            school_name=qp.get("school_name", ""),
            custom_title=qp.get("title", "") or "RECORD OF WORK COVERED",
            teacher_name=qp.get("teacher_name", ""),
            tsc_number=qp.get("tsc_number", ""),
            academic_year=academic_year,
            term_code=term_code or "T1",
            area_name=qp.get("area_name", ""),
            grade_label=qp.get("grade_label", ""),
        )

        slug_parts = ["records-of-work"]
        area_id = qp.get("area")
        classroom_id = qp.get("classroom")
        if area_id:
            slug_parts.append(f"area-{area_id}")
        if classroom_id:
            slug_parts.append(f"class-{classroom_id}")
        if academic_year:
            slug_parts.append(str(academic_year))
        if term_code:
            slug_parts.append(term_code.lower())
        filename = f"{'-'.join(slug_parts)}.docx"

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
            "entries__sub_strand__strand",
            "entries__sub_strand__resources",
            "entries__reference_resources",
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
        scheme = serializer.save(teacher=teacher, area=area)
        scheme.entries.all().delete()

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
        "entries__sub_strand__strand",
        "entries__sub_strand__resources",
        "entries__reference_resources",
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
            "teacher__user", "classroom", "area", "sub_strand__strand"
        ).prefetch_related("sub_strand__resources")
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

    def create(self, request, *args, **kwargs):
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        raw_sub_id = data.get("sub_strand")
        if raw_sub_id not in (None, "", "null", "undefined"):
            try:
                if not CurriculumSubStrand.objects.filter(pk=int(raw_sub_id)).exists():
                    data.pop("sub_strand", None)
            except (TypeError, ValueError):
                data.pop("sub_strand", None)

        raw_entry_id = data.get("scheme_entry")
        if raw_entry_id not in (None, "", "null", "undefined"):
            try:
                if not SchemeWeekEntry.objects.filter(pk=int(raw_entry_id)).exists():
                    data.pop("scheme_entry", None)
            except (TypeError, ValueError):
                data.pop("scheme_entry", None)

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer, raw_request_data=data)

        output_serializer = self.get_serializer(serializer.instance)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def perform_create(self, serializer, raw_request_data=None):
        req_data = raw_request_data if raw_request_data is not None else self.request.data
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        classroom = serializer.validated_data.get("classroom")
        entry = serializer.validated_data.get("scheme_entry")
        if (
            not entry
            and req_data.get("scheme_entry") not in (None, "", "null", "undefined")
        ):
            try:
                entry = SchemeWeekEntry.objects.filter(
                    pk=int(req_data.get("scheme_entry"))
                ).first()
            except (TypeError, ValueError):
                entry = None

        area = serializer.validated_data.get("area") or _resolve_or_create_area(
            area_id=req_data.get("area"),
            area_name=req_data.get("area_name", ""),
            grade_label=req_data.get("grade_label", ""),
            classroom=classroom,
        )
        sub_strand = _resolve_sub_strand_with_fallback(
            req_data,
            area,
            entry=entry,
            serializer_sub=serializer.validated_data.get("sub_strand"),
        )
        if not area and sub_strand and getattr(sub_strand, "strand", None):
            area = getattr(sub_strand.strand, "area", None)

        topic_title = (
            serializer.validated_data.get("sub_strand_title")
            or _strip_curriculum_numbering(getattr(sub_strand, "title", "") or "")
            or (getattr(area, "name", "") if area else "")
            or "the sub strand"
        )
        strand_title = (
            serializer.validated_data.get("strand_title")
            or _strip_curriculum_numbering(
                getattr(getattr(sub_strand, "strand", None), "title", "") or ""
            )
            or (getattr(area, "name", "") if area else "")
        )

        raw_objectives = serializer.validated_data.get("learning_objectives") or (
            entry.specific_learning_outcomes if entry else ""
        )
        formatted_objectives = _format_numbered_lesson_outcomes(
            raw_objectives, topic_title
        )

        step_1 = (serializer.validated_data.get("step_1") or "").strip()
        step_2 = (serializer.validated_data.get("step_2") or "").strip()
        step_3 = (serializer.validated_data.get("step_3") or "").strip()
        dev_raw = (serializer.validated_data.get("lesson_development") or "").strip()
        if not dev_raw and (step_1 or step_2 or step_3):
            dev_raw = (
                f"Step 1:\n{step_1}\n\n"
                f"Step 2:\n{step_2}\n\n"
                f"Step 3:\n{step_3}"
            )

        conclusion = (serializer.validated_data.get("conclusion") or "").strip()
        extended_activity = (
            serializer.validated_data.get("extended_activity") or ""
        ).strip()
        if not extended_activity and sub_strand:
            extended_activity = _format_sub_strand_non_formal(sub_strand)

        combined_cr = (
            serializer.validated_data.get("conclusion_and_reflection") or ""
        ).strip()
        if not combined_cr and (conclusion or extended_activity):
            combined_cr = (
                f"Conclusion:\n{conclusion}\n\n"
                f"Extended Activity:\n{extended_activity}"
            )

        sub_res_titles = _extract_sub_strand_resource_titles(sub_strand)
        resources_val = (
            serializer.validated_data.get("learning_resources")
            or serializer.validated_data.get("resources_and_notes")
            or ("\n".join(f"• {t}" for t in sub_res_titles) if sub_res_titles else "")
            or ""
        ).strip()

        instance = serializer.save(
            teacher=teacher,
            classroom=classroom,
            area=area,
            sub_strand=sub_strand,
            strand_title=strand_title,
            sub_strand_title=topic_title,
            learning_objectives=formatted_objectives,
            learning_resources=resources_val,
            resources_and_notes=resources_val,
            lesson_development=dev_raw,
            extended_activity=extended_activity,
            conclusion_and_reflection=combined_cr,
        )
        serializer.instance = instance


class LessonPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LessonPlanSerializer
    queryset = LessonPlan.objects.select_related(
        "teacher__user", "classroom", "area", "sub_strand__strand"
    ).prefetch_related("sub_strand__resources")


class LessonPlanAIDraftView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        classroom_id = request.data.get("classroom")
        area_id = request.data.get("area")
        area_name_input = str(request.data.get("area_name") or "").strip()
        grade_label_input = str(request.data.get("grade_label") or "").strip()
        duration = int(request.data.get("duration_minutes") or 40)
        school_name = str(request.data.get("school_name") or "").strip()
        lesson_date = str(request.data.get("lesson_date") or "").strip()
        time_slot = str(request.data.get("time_slot") or "").strip()
        academic_year = request.data.get("academic_year") or timezone.localdate().year
        term = str(request.data.get("term") or "T1").strip()
        teacher_name = str(request.data.get("teacher_name") or "").strip()
        tsc_number = str(request.data.get("tsc_number") or "").strip()
        roll_boys = int(request.data.get("roll_boys") or 0)
        roll_girls = int(request.data.get("roll_girls") or 0)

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
        sub_strand = _resolve_sub_strand_with_fallback(request.data, area)
        if not sub_strand and area:
            sub_strand = (
                CurriculumSubStrand.objects.select_related("strand", "strand__area")
                .prefetch_related("resources")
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
            lesson_date=lesson_date,
            time_slot=time_slot,
            academic_year=academic_year,
            term=term,
            teacher_name=teacher_name,
            tsc_number=tsc_number,
            roll_boys=roll_boys,
            roll_girls=roll_girls,
        )

        if isinstance(result, dict) and sub_strand:
            draft = result.get("draft")
            if isinstance(draft, dict):
                sub_res_titles = _extract_sub_strand_resource_titles(sub_strand)
                if not draft.get("learning_resources") and sub_res_titles:
                    draft["learning_resources"] = "\n".join(
                        f"• {t}" for t in sub_res_titles
                    )
                non_formal = _format_sub_strand_non_formal(sub_strand)
                if non_formal:
                    existing_ext = str(draft.get("extended_activity") or "").strip()
                    draft["extended_activity"] = (
                        f"{existing_ext}\nNon-formal activity:\n{non_formal}".strip()
                        if existing_ext
                        else f"Non-formal activity:\n{non_formal}"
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
        qs = _apply_record_of_work_filters(qs, self.request.query_params)
        return qs.order_by("-id")

    def create(self, request, *args, **kwargs):
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        raw_sub_id = data.get("sub_strand")
        if raw_sub_id not in (None, "", "null", "undefined"):
            try:
                if not CurriculumSubStrand.objects.filter(pk=int(raw_sub_id)).exists():
                    data.pop("sub_strand", None)
            except (TypeError, ValueError):
                data.pop("sub_strand", None)

        raw_entry_id = data.get("scheme_entry")
        if raw_entry_id not in (None, "", "null", "undefined"):
            try:
                if not SchemeWeekEntry.objects.filter(pk=int(raw_entry_id)).exists():
                    data.pop("scheme_entry", None)
            except (TypeError, ValueError):
                data.pop("scheme_entry", None)

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer, raw_request_data=data)

        output_serializer = self.get_serializer(serializer.instance)
        headers = self.get_success_headers(output_serializer.data)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def perform_create(self, serializer, raw_request_data=None):
        req_data = raw_request_data if raw_request_data is not None else self.request.data
        teacher = _get_teacher(self.request.user)
        if not teacher and not self.request.user.is_staff:
            raise PermissionDenied(
                "Authenticated user does not have a Teacher profile."
            )

        classroom = serializer.validated_data.get("classroom")
        area = serializer.validated_data.get("area") or _resolve_or_create_area(
            area_id=req_data.get("area"),
            area_name=req_data.get("area_name", ""),
            grade_label=req_data.get("grade_label", ""),
            classroom=classroom,
        )
        if area:
            _seed_default_strands_for_area(area)

        topic_val = (
            serializer.validated_data.get("topic_or_work_done")
            or req_data.get("topic")
            or req_data.get("sub_strand_title")
            or ""
        ).strip()

        sub_strand = _resolve_sub_strand_with_fallback(
            req_data,
            area,
            serializer_sub=serializer.validated_data.get("sub_strand"),
        )
        if not sub_strand and area and topic_val:
            sub_strand = _resolve_sub_strand_with_fallback(
                {"sub_strand_title": topic_val},
                area,
            )
        if not area and sub_strand and getattr(sub_strand, "strand", None):
            area = getattr(sub_strand.strand, "area", None)

        resolved_topic = (
            topic_val
            or (sub_strand.title if sub_strand else "")
            or "Lesson Covered"
        ).strip()

        date_taught = serializer.validated_data.get("date_taught") or timezone.localdate()
        year_val = int(
            req_data.get("academic_year")
            or serializer.validated_data.get("academic_year")
            or date_taught.year
        )
        term_val = (
            str(
                req_data.get("term")
                or serializer.validated_data.get("term")
                or "T1"
            ).strip()
            or "T1"
        )

        instance = serializer.save(
            teacher=teacher,
            area=area,
            sub_strand=sub_strand,
            academic_year=year_val,
            term=term_val,
            topic_or_work_done=resolved_topic,
        )
        serializer.instance = instance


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
            roster.append(
                {
                    "student_id": st.id,
                    "student_name": _format_learner_full_name(st),
                    "admission_number": st.admission_number,
                    "gender": getattr(st, "gender", "") or "",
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


class LearnerProgressDocxExportView(APIView):
    """Exports filtered Learner Progress records as a Word (.docx) document."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not HAS_DOCX:
            return Response(
                {
                    "detail": "python-docx is not installed on the server. Install python-docx to export .docx files."
                },
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        qp = request.query_params
        classroom_id = qp.get("classroom")
        area_id = qp.get("area")
        sub_strand_id = qp.get("sub_strand")
        term = (qp.get("term") or "T1").strip()
        year_raw = (qp.get("academic_year") or qp.get("year") or "").strip()

        classroom = (
            Classroom.objects.filter(pk=int(classroom_id)).first()
            if classroom_id not in (None, "", "null", "undefined")
            else None
        )
        area = (
            CurriculumArea.objects.filter(pk=int(area_id)).first()
            if area_id not in (None, "", "null", "undefined")
            else None
        )
        sub_strand = (
            CurriculumSubStrand.objects.select_related("strand__area")
            .filter(pk=int(sub_strand_id))
            .first()
            if sub_strand_id not in (None, "", "null", "undefined")
            else None
        )

        qs = LearnerProgressRecord.objects.select_related(
            "student__user", "classroom", "area", "sub_strand__strand"
        )
        if classroom_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(classroom_id=int(classroom_id))
            except (TypeError, ValueError):
                pass
        if area_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(area_id=int(area_id))
            except (TypeError, ValueError):
                pass
        if sub_strand_id not in (None, "", "null", "undefined"):
            try:
                qs = qs.filter(sub_strand_id=int(sub_strand_id))
            except (TypeError, ValueError):
                pass
        elif sub_strand_id == "":
            qs = qs.filter(sub_strand__isnull=True)

        if term:
            qs = qs.filter(term__iexact=term)
        if year_raw:
            try:
                qs = qs.filter(academic_year=int(year_raw))
            except (TypeError, ValueError):
                pass

        records = list(
            qs.order_by("student__admission_number", "student_id", "id")
        )

        docx_bytes = _build_learner_progress_docx_bytes(
            records,
            classroom=classroom,
            area=area,
            sub_strand=sub_strand,
            school_name=qp.get("school_name", ""),
            custom_title=qp.get("title", "") or "LEARNER PROGRESS RECORD",
            teacher_name=qp.get("teacher_name", ""),
            tsc_number=qp.get("tsc_number", ""),
            academic_year=year_raw or str(timezone.localdate().year),
            term_code=term,
            area_name=qp.get("area_name", ""),
            grade_label=qp.get("grade_label", ""),
        )

        slug_parts = ["learner-progress"]
        if area_id:
            slug_parts.append(f"area-{area_id}")
        if classroom_id:
            slug_parts.append(f"class-{classroom_id}")
        if year_raw:
            slug_parts.append(year_raw)
        if term:
            slug_parts.append(term.lower())
        filename = f"{'-'.join(slug_parts)}.docx"

        response = HttpResponse(
            docx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response