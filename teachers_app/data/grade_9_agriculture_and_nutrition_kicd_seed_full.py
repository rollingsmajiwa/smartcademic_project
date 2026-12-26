"""Full KICD Rationalized Junior Secondary (Grade 9) Agriculture and Nutrition curriculum seed data."""

GRADE = 9
SUBJECT = "Agriculture and Nutrition"
CURRICULUM = "KICD Rationalized Junior Secondary (Grade 9)"

_APPENDIX_II_BY_STRAND = {
    "Conservation of Resources": {
        "assessment_methods": [
            "Observation of learning activities",
            "Written tests and assignments",
            "Projects",
            "Oral assessment",
            "Activity journals",
        ],
        "learning_resources": [
            "Digital resources",
            "Print materials (charts, reference books)",
            "Cooking tools and equipment",
            "Cleaning equipment and materials",
            "Selected gardening tools",
            "Selected foodstuffs",
            "General environment for space, samples of soils and plants",
        ],
        "non_formal_activities": [
            "Conduct school community awareness on the conservation of various resources using existing formal interaction forums",
        ],
    },
    "Food Production Processes": {
        "assessment_methods": [
            "Written tests and assignments",
            "Graded observation",
            "Projects",
            "Activity journal",
        ],
        "learning_resources": [
            "Digital devices and print reference materials",
            "General environment for space, soil and samples of plants",
            "Selected garden tools (jembes, fork jembes, spade, panga, slasher, tape measure)",
            "Variety of planting materials",
            "First aid kit",
            "Cooking and cleaning equipment and materials",
            "Samples of animal products (eggs, honey, milk, meat)",
            "Sample crop produce (vegetables)",
            "Small domestic animals (rabbits, poultry, Guinea pigs)",
        ],
        "non_formal_activities": [
            "Prepare and manage a sample kitchen or backyard garden in the school for display",
            "Use existing school forums to display skills and products to extend knowledge and create awareness in the school community",
        ],
    },
    "Hygiene Practises": {
        "assessment_methods": [
            "Written test",
            "Oral assessment on safety when handling animals",
            "Observation of learning",
            "Oral tests",
            "Project",
            "Activity journals",
        ],
        "learning_resources": [
            "Cleaning equipment and materials",
            "Sample clothing and household articles",
            "Detergents, stain removal agents and disinfectants",
            "Digital devices and print reference materials",
            "General school environment",
        ],
        "non_formal_activities": [
            "Use existing school forums to sensitise the school community on hygiene practises",
        ],
    },
    "Production Techniques": {
        "assessment_methods": [
            "Written test",
            "Oral tests",
            "Project",
            "Activity journals",
            "Observation of learning",
            "Written and oral tests",
        ],
        "learning_resources": [
            "Sewing tools (needles, crochet, scissors, tape measure)",
            "Sewing materials (sample fabrics and yarns)",
            "Gardening tools (tape measure, hammer)",
            "General school environment",
            "Worked samples (crocheted and knitted materials)",
            "Sample planting materials",
            "Selected foodstuffs",
        ],
        "non_formal_activities": [
            "Use existing school forums to create awareness and enhance the adoption of various production techniques",
        ],
    },
}

STRANDS = [
    {
        "order": 1,
        "title": "1.0 Conservation of Resources",
        "sub_strands": [
            {
                "order": 1,
                "title": "1.1 Conserving Animal Feed: Hay",
                "suggested_lessons": 12,
                "learning_outcomes": (
                    "a) describe methods of conserving forage in coping with drought; "
                    "b) conserve forage to cope with drought; "
                    "c) adopt conservation of forage in coping with drought."
                ),
                "key_inquiry_questions": "How can hay conservation contribute to coping with drought?",
                "suggested_activities": (
                    "Use digital and print resources to search for and share methods of conserving "
                    "forage (baled haymaking, standing forage, stacking); conserve forage through "
                    "stacking and box-baling using grass and maize stover; discuss and present how "
                    "households can adopt forage conservation."
                ),
            },
            {
                "order": 2,
                "title": "1.2 Conserving Leftover Food",
                "suggested_lessons": 11,
                "learning_outcomes": (
                    "a) explain the importance of conserving leftover food at home; "
                    "b) prepare leftover food to avoid wastage; "
                    "c) embrace the use of leftover food to avoid food wastage."
                ),
                "key_inquiry_questions": "How is leftover food prepared for use to prevent food wastage?",
                "suggested_activities": (
                    "Search and share experiences on the importance of conserving leftover food at "
                    "home; prepare leftover food through reheating or preparing another recipe; make "
                    "presentations on adopted recipes."
                ),
            },
            {
                "order": 3,
                "title": "1.3 Integrated Farming",
                "suggested_lessons": 12,
                "learning_outcomes": (
                    "a) describe components of integrated farming in conserving resources; "
                    "b) make a model of integrated farming for the conservation of resources; "
                    "c) appreciate the importance of integrated farming in the conservation of resources."
                ),
                "key_inquiry_questions": "How can integrated farming conserve resources?",
                "suggested_activities": (
                    "Take an excursion or search for information on integrated farming practices; "
                    "design, sketch, and build a model combining fish rearing, rabbit keeping, "
                    "poultry keeping, and vegetable production on one plot; present relational benefits."
                ),
            },
        ],
    },
    {
        "order": 2,
        "title": "2.0 Food Production Processes",
        "sub_strands": [
            {
                "order": 1,
                "title": "2.1 Organic Gardening",
                "suggested_lessons": 14,
                "learning_outcomes": (
                    "a) explain organic gardening practises in crop production; "
                    "b) grow a crop using organic gardening practises; "
                    "c) appreciate the importance of organic gardening in the production of healthy foods."
                ),
                "key_inquiry_questions": (
                    "1. Why should we practise organic gardening? "
                    "2. How can we produce food crops through organic gardening?"
                ),
                "suggested_activities": (
                    "Search and share organic gardening practices; grow a short-season vegetable, "
                    "legume, or spice crop using organic manure, organic pesticides, mechanical weed "
                    "control, and organic foliar feed; share experiences through class presentations."
                ),
            },
            {
                "order": 2,
                "title": "2.2 Storage of Crop Produce",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) explain ways of preparing storage structures before storing crop produce; "
                    "b) prepare an existing storage structure in readiness for storing crop produce; "
                    "c) manage stored crop produce to reduce spoilage; "
                    "d) show responsibility in managing stored crop produce to reduce spoilage."
                ),
                "key_inquiry_questions": (
                    "1. How can we prepare the facility in readiness for the storage of crop produce? "
                    "2. How should crop produce be managed during storage?"
                ),
                "suggested_activities": (
                    "Search and share ways of preparing storage facilities (containers, store rooms, "
                    "granaries, bags); clean, dust, seal cracks, repair leaks, and control rodents; "
                    "manage stored produce by checking moisture, ventilating, turning, and disposing of spoilage."
                ),
            },
            {
                "order": 3,
                "title": "2.3 Cooking: Using Flour Mixtures",
                "suggested_lessons": 14,
                "learning_outcomes": (
                    "a) identify types of flour mixtures used in food production; "
                    "b) prepare flour mixtures for food production; "
                    "c) make products from various flour mixtures; "
                    "d) appreciate products made from various flour mixtures."
                ),
                "key_inquiry_questions": "How can we make products from flour mixtures?",
                "suggested_activities": (
                    "Use print or digital resources to identify batters and doughs; prepare flour "
                    "mixtures; make pancakes, mandazi, and chapati; display and appreciate finished products."
                ),
            },
        ],
    },
    {
        "order": 3,
        "title": "3.0 Hygiene Practises",
        "sub_strands": [
            {
                "order": 1,
                "title": "3.1 Cleaning Waste Disposal Facilities",
                "suggested_lessons": 9,
                "learning_outcomes": (
                    "a) explain the importance of cleaning waste disposal facilities; "
                    "b) clean waste disposal facilities at the household level; "
                    "c) adopt the use of clean waste disposal facilities at the household level."
                ),
                "key_inquiry_questions": "How does cleaning waste disposal facilities promote hygiene?",
                "suggested_activities": (
                    "Discuss and share experiences on cleaning waste bins, sinks, and open drains; "
                    "clean household waste disposal facilities; maintain them using improvised resources."
                ),
            },
            {
                "order": 2,
                "title": "3.2 Disinfecting Clothing and Household Articles",
                "suggested_lessons": 12,
                "learning_outcomes": (
                    "a) describe methods of disinfecting clothing and household articles; "
                    "b) carry out disinfection of clothing and household articles; "
                    "c) appreciate the importance of disinfecting clothing and household articles."
                ),
                "key_inquiry_questions": "How can we disinfect household articles for hygiene purposes?",
                "suggested_activities": (
                    "Search or observe methods (sunlight, salt, boiling, disinfectants, ironing); "
                    "disinfect aprons, gloves, towels, dust coats, handkerchiefs, and socks; make class presentations."
                ),
            },
        ],
    },
    {
        "order": 4,
        "title": "4.0 Production Techniques",
        "sub_strands": [
            {
                "order": 1,
                "title": "4.1 Grafting in Plants",
                "suggested_lessons": 13,
                "learning_outcomes": (
                    "a) describe grafting as a method of plant propagation; "
                    "b) carry out grafting for various purposes; "
                    "c) take care of the grafted plant to ensure successful union; "
                    "d) appraise grafting for aesthetics, repair, improvement and rejuvenation purposes."
                ),
                "key_inquiry_questions": "Why is grafting done on a plant?",
                "suggested_activities": (
                    "Search information on grafting; graft plants for repair, aesthetics, rejuvenation, "
                    "or improvement; water, protect the union, remove tape after union, and remove "
                    "rootstock buds; discuss and present applications."
                ),
            },
            {
                "order": 2,
                "title": "4.2 Homemade Sun Dryer",
                "suggested_lessons": 13,
                "learning_outcomes": (
                    "a) describe how to make a homemade sun dryer for vegetables; "
                    "b) construct a homemade sun dryer to preserve vegetables; "
                    "c) adopt the use of a homemade sun dryer in the preservation of vegetables."
                ),
                "key_inquiry_questions": "How can innovative technology be used to preserve vegetables?",
                "suggested_activities": (
                    "Search information on homemade sun dryers; sketch and construct one using local "
                    "materials; dry vegetables and promote adoption to the school community."
                ),
            },
        ],
    },
]

# Fan strand-level Appendix II metadata out to every sub-strand in that strand.
APPENDIX_II = {
    strand["title"].split(" ", 1)[1].strip(): {
        sub_strand["title"].split(" ", 1)[1].strip(): {
            "assessment_methods": list(
                _APPENDIX_II_BY_STRAND[strand["title"].split(" ", 1)[1].strip()][
                    "assessment_methods"
                ]
            ),
            "learning_resources": list(
                _APPENDIX_II_BY_STRAND[strand["title"].split(" ", 1)[1].strip()][
                    "learning_resources"
                ]
            ),
            "non_formal_activities": list(
                _APPENDIX_II_BY_STRAND[strand["title"].split(" ", 1)[1].strip()][
                    "non_formal_activities"
                ]
            ),
        }
        for sub_strand in strand["sub_strands"]
    }
    for strand in STRANDS
}