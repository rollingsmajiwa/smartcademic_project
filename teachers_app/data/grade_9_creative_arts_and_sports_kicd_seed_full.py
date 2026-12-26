"""Full KICD Rationalized Junior Secondary (Grade 9) Creative Arts and Sports curriculum seed data."""

GRADE = 9
SUBJECT = "Creative Arts and Sports"
CURRICULUM = "KICD Rationalized Junior Secondary (Grade 9)"

_SHARED_NON_FORMAL = [
    "Field visits to cultural, art, music centres and performing theatres",
    "Apprenticeship connections with artists, athletes and sportsmen in the community",
    "Concerts within the school and environs",
    "Project work considering relevant PCIs",
    "Music, Art, Sports and Drama clubs",
    "Sports mini tournaments",
    "Creative Arts exhibitions",
    "School assembly activities and school events",
    "Scout/Girl Guide activities and performing troupes/ensembles",
    "Festivals/inter-house/class competitions and cultural day/week participation",
]

_SHARED_ASSESSMENT_METHODS = [
    "Portfolio Assessment",
    "Individual Reflections and Self-Assessment",
    "Group Presentation and Panel Discussion",
    "Interactive Classroom Display Walkthrough",
    "Individual Written test",
    "Peer Review and Feedback",
    "Practical Demonstrations",
    "Observation Checklist",
    "Creative Expression Assessment",
    "Final Project Evaluation Rubric",
]

APPENDIX_II = {
    "Foundations of Creative Arts and Sports": {
        "Careers in Creative Arts and Sports": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Manilla paper",
                "Colours",
                "ICT devices",
                "Cutting tools",
                "Found/recycled materials",
                "Textbooks on history and significance of creative arts and sports",
                "Videos on evolution and cultural importance in Kenya",
                "Guest speakers (local artists and athletes)",
                "Field trips to museums, art galleries and sports facilities",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Components of Creative Arts and Sports": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Found materials",
                "Sample pictures",
                "Videos",
                "Keyboard",
                "Open field",
                "Charts and diagrams",
                "Online articles",
                "Hands-on activities and collaborative projects",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
    },
    "Creating and Performing in Creative Arts and Sports": {
        "Drawing and Painting": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Art supplies (drawing paper, pencils, coloured pencils, paints)",
                "Art tutorials and demonstrations",
                "Examples of famous paintings and artists",
                "Classroom exhibitions",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Rhythm": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Instructional videos",
                "Interactive worksheets",
                "Notation software tutorials and interactive apps",
                "Printable rhythm worksheets",
                "Improvisation guides and music games",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Athletics and Mosaic": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Athletic equipment (cones, hurdles, shot puts)",
                "Running and field space",
                "Mosaic materials (tiles, glue, backing material)",
                "Demonstration videos",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Melody": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Musical instruments (keyboards, guitars)",
                "Sheet music and notation resources",
                "Listening sessions, group singing and composition exercises",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Rugby": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Rugby equipment (balls, goalposts, cones)",
                "Rugby rules and strategies",
                "Match videos and practical sessions",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Photography": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Digital cameras/smartphones and E-folder storage",
                "Sample photographs showing viewpoints",
                "Field walk surroundings",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Descant Recorder": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Descant recorders",
                "Sheet music and recorder tutorials",
                "Performance videos and group practice sessions",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Play": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Play books and collections",
                "Play-related resources and games",
                "Role-playing scenarios and creative playwriting exercises",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Basketball and Logo Design": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Basketball equipment (balls, hoops, bibs)",
                "Basketball rules and strategies",
                "Graphic design software and tutorials",
                "Combined basketball/logo design projects",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Indigenous Kenyan Craft": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Pottery materials (clay, wheel, glazes)",
                "Tutorials on traditional Kenyan pottery techniques",
                "Examples of Kenyan pottery designs",
                "Weaving materials and frame looms",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Swimming (Optional)": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Swimming pool access and safety measures",
                "Swimming instructors or lifeguards",
                "Swim gear (swimsuits, goggles)",
                "Swimming lessons and practice sessions",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
        "Kenyan Indigenous Games (Optional)": {
            "assessment_methods": list(_SHARED_ASSESSMENT_METHODS),
            "learning_resources": [
                "Traditional Kenyan game materials for tagging and board games",
                "Rules and instructions",
                "Examples of traditional Kenyan tagging games and group sessions",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
    },
    "Appreciation in Creative Arts and Sports": {
        "Analysis of Creative Arts and Sports": {
            "assessment_methods": [
                "Criteria Interpretation",
                "Brainstorming Session",
                "Performance Analysis",
                "Group Analysis and Presentation",
                "Critical Judgement Essays",
                "Peer Review and Feedback",
            ],
            "learning_resources": [
                "Critical analysis tools and frameworks",
                "Worksheets for analysing artistic and sports performances",
                "Class discussions and debates on cultural/social aspects",
                "Research projects on impact in Kenya",
            ],
            "non_formal_activities": list(_SHARED_NON_FORMAL),
        },
    },
}

STRANDS = [
    {
        "order": 1,
        "title": "1.0 Foundations of Creative Arts and Sports",
        "sub_strands": [
            {
                "order": 1,
                "title": "1.1 Careers in Creative Arts and Sports",
                "suggested_lessons": 4,
                "learning_outcomes": (
                    "a) identify careers in Creative Arts and Sports; "
                    "b) illustrate entrepreneurial opportunities in Creative Arts and Sports; "
                    "c) appreciate careers in Creative Arts and Sports."
                ),
                "key_inquiry_questions": "What are the career opportunities related to Creative Arts and Sports?",
                "suggested_activities": (
                    "Research careers using digital/print media; visit actual or virtual spaces "
                    "(theatre, studio, galleries, workshops, sports centres); watch recordings on "
                    "entrepreneurial opportunities; acknowledge talents and career interests."
                ),
            },
            {
                "order": 2,
                "title": "1.2 Components of Creative Arts and Sports",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) describe the elements of a play; "
                    "b) perform activities demonstrating physical fitness components (power, reaction time); "
                    "c) name pitches on the grand stave; "
                    "d) group music notes in 4/4 time incorporating note extension; "
                    "e) construct the scale of F major on a staff; "
                    "f) appreciate the basic elements of Creative Arts and Sports."
                ),
                "key_inquiry_questions": (
                    "1. How does one create harmony in pictorial composition? "
                    "2. Why should athletes avoid performance enhancers? "
                    "3. Why is note extension important in music notation?"
                ),
                "suggested_activities": (
                    "Watch and discuss elements of a play; demonstrate power and reaction time; "
                    "draw grand stave and piano keyboard; construct F major scale (treble/bass); "
                    "write tied/dotted notes; play scales, arpeggios, and sight-read melodies."
                ),
            },
        ],
    },
    {
        "order": 2,
        "title": "2.0 Creating and Performing in Creative Arts and Sports",
        "sub_strands": [
            {
                "order": 1,
                "title": "2.1 Drawing and Painting",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) discuss harmony/unity in a picture; "
                    "b) classify analogous colours on a colour wheel for painting; "
                    "c) illustrate a colour gradation strip for colour harmony; "
                    "d) paint a scenery composition to express harmony/unity; "
                    "e) appreciate own and others' pictures."
                ),
                "key_inquiry_questions": (
                    "1. Why is colour classification important in painting? "
                    "2. How does colour affect mood?"
                ),
                "suggested_activities": (
                    "Observe pictures for texture, colour, and unity; paint colour wheel and "
                    "gradation strips; sketch seascape/landscape; paint thin wash background and "
                    "scenery composition; display in a working portfolio."
                ),
            },
            {
                "order": 2,
                "title": "2.2 Rhythm",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) describe the effect of note extension on rhythmic patterns; "
                    "b) compose a four-bar rhythmic pattern in 4/4 time; "
                    "c) notate four-bar rhythms in 4/4 time from dictation; "
                    "d) appreciate rhythmic patterns for creating interest in Creative Arts and Sports."
                ),
                "key_inquiry_questions": (
                    "1. How can note combinations form rhythms in simple time? "
                    "2. How can one improvise accompaniment patterns for sports?"
                ),
                "suggested_activities": (
                    "Listen/sing/play dotted notes; beat 4/4 time; group notes, compose, and "
                    "notate 4-bar rhythms; sight-read using French rhythm names; play body and "
                    "instrument percussion; build a rhythm portfolio."
                ),
            },
            {
                "order": 3,
                "title": "2.3 Athletics and Mosaic",
                "suggested_lessons": 12,
                "learning_outcomes": (
                    "a) describe phases in Triple Jump; "
                    "b) perform Triple Jump; "
                    "c) identify long-distance races; "
                    "d) perform long-distance running techniques; "
                    "e) explore mosaic characteristics in sample pictures; "
                    "f) create a mosaic pictorial composition on an athletics theme; "
                    "g) acknowledge own and others' efforts."
                ),
                "key_inquiry_questions": (
                    "1. How has long-distance running benefited Kenya? "
                    "2. Why follow triple jump phases? "
                    "3. How can mosaic improve the environment?"
                ),
                "suggested_activities": (
                    "Observe and practise approach, take-off, flight, landing in Triple Jump; "
                    "practise long-distance running safely; analyse mosaic samples; create and "
                    "display an athletics-themed mosaic composition."
                ),
            },
            {
                "order": 4,
                "title": "2.4 Melody",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) describe variation in composing a melody; "
                    "b) compose a four-bar melody in F major and 4/4 time; "
                    "c) notate four-bar melodies in 4/4 time; "
                    "d) perform melodies in F major and 4/4 time; "
                    "e) value melody in Creative Arts and Sports."
                ),
                "key_inquiry_questions": "How can a melody be made interesting?",
                "suggested_activities": (
                    "Discuss phrase variations; perform F major scale and tonic arpeggio; write "
                    "and improvise 2-bar opening/answering phrases; compose 4-bar melodies with "
                    "dynamics (loud/soft); sight-read and review."
                ),
            },
            {
                "order": 5,
                "title": "2.5 Rugby",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) distinguish passes in Rugby; "
                    "b) perform passing skills (spin, pop, basic); "
                    "c) perform kick techniques (place, drop); "
                    "d) value passing and kicking efforts."
                ),
                "key_inquiry_questions": "What are the best ways to advance a ball in Rugby?",
                "suggested_activities": (
                    "Watch games to identify passes and kicks; practise spin, pop, and basic "
                    "passes; practise drop and place kicks; play modified Rugby safely."
                ),
            },
            {
                "order": 6,
                "title": "2.6 Photography",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) identify viewpoints in photography (normal, bird's, worm's); "
                    "b) take photographs of scenery from viewpoints for showcase; "
                    "c) present photographs for appreciation."
                ),
                "key_inquiry_questions": "Which ethical issues should be considered in photography?",
                "suggested_activities": (
                    "Analyse viewpoint samples; conduct field walk for scenic points; capture "
                    "Kenyan scenes; organise in an E-folder; present for reflection and peer feedback."
                ),
            },
            {
                "order": 7,
                "title": "2.7 Descant Recorder",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) identify fingering for F major scale; "
                    "b) play F major scale from staff notation; "
                    "c) perform a solo piece in F major applying correct techniques; "
                    "d) value playing music on the descant recorder."
                ),
                "key_inquiry_questions": "What is the importance of applying technique when playing instrumental music?",
                "suggested_activities": (
                    "Read fingering charts; play F major scale and simple melodies; demonstrate "
                    "pinching and dynamics (crescendo, diminuendo); record performances."
                ),
            },
            {
                "order": 8,
                "title": "2.8 Play",
                "suggested_lessons": 12,
                "learning_outcomes": (
                    "a) describe script format; "
                    "b) create a one-act play addressing a societal issue; "
                    "c) act a role in a play performance; "
                    "d) recognise play performance as a channel for addressing societal issues."
                ),
                "key_inquiry_questions": (
                    "1. How can a play performance be made believable? "
                    "2. Why decorate props for performance?"
                ),
                "suggested_activities": (
                    "Identify script format and play elements; write a short play; select props, "
                    "costumes, and music; warm up, rehearse, and perform; record in a journal."
                ),
            },
            {
                "order": 9,
                "title": "2.9 Basketball and Logo Design",
                "suggested_lessons": 12,
                "learning_outcomes": (
                    "a) perform passes (overhead, bounce, chest); "
                    "b) execute dribbling (high, low); "
                    "c) design a logo for a Basketball team; "
                    "d) appreciate each other's skills."
                ),
                "key_inquiry_questions": (
                    "1. How can a poster communicate effectively? "
                    "2. Why combine passing and dribbling?"
                ),
                "suggested_activities": (
                    "Watch and demonstrate overhead, bounce, and chest passes plus high/low "
                    "dribbling; examine logos; design team logos; play mini-Basketball games."
                ),
            },
            {
                "order": 10,
                "title": "2.10 Indigenous Kenyan Craft",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) describe coil techniques in pottery; "
                    "b) model a vessel using coil method; "
                    "c) make a frame loom for weaving; "
                    "d) weave fabric using 2/1 twill technique; "
                    "e) display and critique woven articles."
                ),
                "key_inquiry_questions": (
                    "1. Why is clay preferred for pottery? "
                    "2. How is fabric woven?"
                ),
                "suggested_activities": (
                    "Prepare clay and coil-build, decorate, shade-dry, and pit-fire a vessel; "
                    "construct a mitre-joint frame loom; weave 2/1 twill fabric; display and critique."
                ),
            },
            {
                "order": 11,
                "title": "2.11.1 Swimming (Optional)",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) describe body position in standing dive and butterfly stroke; "
                    "b) perform standing dive; "
                    "c) perform butterfly stroke; "
                    "d) appreciate swimming as a life skill."
                ),
                "key_inquiry_questions": (
                    "1. How can swimming skills be performed safely? "
                    "2. Why is synchrony important in butterfly stroke?"
                ),
                "suggested_activities": (
                    "Watch demonstrations; demonstrate and practise standing dive, butterfly "
                    "stroke, and their combination safely."
                ),
            },
            {
                "order": 12,
                "title": "2.11.2 Kenyan Indigenous Games (Optional)",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) identify indigenous board games in Kenya; "
                    "b) perform indigenous board games; "
                    "c) perform with background music for enjoyment; "
                    "d) appreciate indigenous board games for mental health."
                ),
                "key_inquiry_questions": (
                    "1. How do indigenous board games enhance mental relaxation? "
                    "2. Why are board games indigenous games?"
                ),
                "suggested_activities": (
                    "Watch demonstrations; demonstrate and practise board games safely; play "
                    "with background musical rhythm."
                ),
            },
        ],
    },
    {
        "order": 3,
        "title": "3.0 Appreciation in Creative Arts and Sports",
        "sub_strands": [
            {
                "order": 1,
                "title": "3.1 Analysis of Creative Arts and Sports",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) analyse a play performance; "
                    "b) examine ethical practices in sports; "
                    "c) analyse a solo vocal piece of music; "
                    "d) critique exhibited artworks for inspiration; "
                    "e) appreciate the role of analysis."
                ),
                "key_inquiry_questions": (
                    "1. Why is analysis important in Creative Arts and Sports? "
                    "2. How does analysis enhance creativity?"
                ),
                "suggested_activities": (
                    "Evaluate plays, anti-doping ethics, solo vocal music (keys C/G/F major, "
                    "time signatures, repeat/dynamics), and gallery artworks; build an art catalogue."
                ),
            },
        ],
    },
]