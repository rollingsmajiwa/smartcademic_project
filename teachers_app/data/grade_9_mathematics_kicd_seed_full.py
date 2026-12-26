"""Full KICD Rationalized Junior Secondary (Grade 9) Mathematics curriculum seed data."""

GRADE = 9
SUBJECT = "Mathematics"
CURRICULUM = "KICD Rationalized Junior Secondary (Grade 9)"

APPENDIX_II = {
    "Numbers": {
        "Integers": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
                "Project",
            ],
            "learning_resources": [
                "Number lines, games on charts, number cards, steps, up and down stairs",
            ],
            "non_formal_activities": [
                "Prepare or improvise number line games on charts",
            ],
        },
        "Cubes and cube roots": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Multiplication, cubes, and cube root tables",
            ],
            "non_formal_activities": [],
        },
        "Indices and logarithms": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Mathematical tables, calculators",
            ],
            "non_formal_activities": [],
        },
        "Compound proportions and rates of work": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Digital clocks",
            ],
            "non_formal_activities": [],
        },
    },
    "Algebra": {
        "Matrices": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Information from different sources on the arrangement of items in rows and columns",
            ],
            "non_formal_activities": [
                "Carry out activities involving arranging objects from their immediate environment into rows and columns at school and home; take photos and share with the class",
            ],
        },
        "Equations of a straight line": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Rulers, drawing tools, graph papers/squared books",
            ],
            "non_formal_activities": [],
        },
        "Linear inequalities": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Rulers, drawing tools, graph papers/squared books",
            ],
            "non_formal_activities": [],
        },
    },
    "Measurements": {
        "Area": {
            "assessment_methods": [
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Square cutouts, squares, writing materials",
            ],
            "non_formal_activities": [],
        },
        "Volume of solids": {
            "assessment_methods": [
                "Class written tests",
                "Home or extended assignments or activities",
                "Project",
            ],
            "learning_resources": [
                "Solids such as prisms, pyramids, cones, spheres",
            ],
            "non_formal_activities": [
                "Make models of prisms, pyramids, cones, and spheres for use as learning resources",
            ],
        },
        "Mass, volume, weight, and density": {
            "assessment_methods": [
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Solids such as prisms, pyramids, cones, spheres",
            ],
            "non_formal_activities": [],
        },
        "Time, distance, and speed": {
            "assessment_methods": [
                "Class written tests",
                "Home or extended assignments or activities",
                "Project",
            ],
            "learning_resources": [
                "Clocks, ropes, metre rule, globe, maps, digital devices",
            ],
            "non_formal_activities": [
                "Use digital devices or maps to determine local time of different cities and generate possible travel flight schedules",
            ],
        },
        "Money": {
            "assessment_methods": [
                "Class activities",
                "Home or extended assignments or activities",
                "Project",
            ],
            "learning_resources": [
                "Currency dummies, paper cutouts of foreign currencies",
            ],
            "non_formal_activities": [
                "Prepare dummies or paper cutouts of currencies and role-play currency exchange activities",
            ],
        },
        "Approximation and errors": {
            "assessment_methods": [
                "Class activities",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Rulers, digital clocks",
            ],
            "non_formal_activities": [],
        },
    },
    "Geometry": {
        "Coordinates and graphs": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
            ],
            "learning_resources": [
                "Rulers, plotting/graph paper",
            ],
            "non_formal_activities": [],
        },
        "Scale drawing": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
                "Project",
            ],
            "learning_resources": [
                "Pair of compasses, rulers, straight edges",
            ],
            "non_formal_activities": [
                "Observe structures/objects in school or home compound, estimate distances, and make a scale drawing",
            ],
        },
        "Similarity and enlargement": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
                "Home or extended assignments or activities",
                "Project",
            ],
            "learning_resources": [
                "Similar containers, objects of different sizes",
            ],
            "non_formal_activities": [
                "Collect similar containers, discuss packaging for different quantities, and discuss consumer protection",
            ],
        },
        "Trigonometry": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
            ],
            "learning_resources": [
                "Pair of compasses, rulers, straight edges",
            ],
            "non_formal_activities": [],
        },
    },
    "Data handling and probability": {
        "Data interpretation (Grouped data)": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
            ],
            "learning_resources": [
                "Data from different sources",
            ],
            "non_formal_activities": [],
        },
        "Probability": {
            "assessment_methods": [
                "Class activities",
                "Class written tests",
            ],
            "learning_resources": [
                "Coins, dice, data from different sources",
            ],
            "non_formal_activities": [],
        },
    },
}

STRANDS = [
    {
        "order": 1,
        "title": "1.0 Numbers",
        "sub_strands": [
            {
                "order": 1,
                "title": "1.1 Integers",
                "suggested_lessons": 6,
                "learning_outcomes": (
                    "a) perform basic operations on Integers in different situations; "
                    "b) work out combined operations on Integers in different situations; "
                    "c) apply Integers to real-life situations; "
                    "d) appreciate the use of integers in real-life situations."
                ),
                "key_inquiry_questions": (
                    "1. How do we carry out operations of integers in real-life situations? "
                    "2. How do we apply integers in daily activities?"
                ),
                "suggested_activities": (
                    "Discuss and work out basic/combined operations on integers using number cards and charts; "
                    "play games involving integers; read thermometer temperature changes including below zero; "
                    "use IT tools and print resources."
                ),
            },
            {
                "order": 2,
                "title": "1.2 Cubes and Cube Roots",
                "suggested_lessons": 6,
                "learning_outcomes": (
                    "a) work out cubes of numbers by multiplication in real-life situations; "
                    "b) determine cubes of numbers from mathematical tables in different situations; "
                    "c) determine cube roots of numbers by factor method in different situations; "
                    "d) determine cube roots of numbers from mathematical tables in different situations; "
                    "e) determine cube and cube roots of numbers using a calculator; "
                    "f) apply cubes and cube roots in real-life situations."
                ),
                "key_inquiry_questions": (
                    "1. How do we work out the cubes of numbers? "
                    "2. How do we work out the cube roots of numbers? "
                    "3. Where do we apply cubes and cube roots in real-life situations?"
                ),
                "suggested_activities": (
                    "Use stacks of cubes to demonstrate cube and cube roots; discuss volume of a cube; "
                    "read mathematical tables; use calculators."
                ),
            },
            {
                "order": 3,
                "title": "1.3 Indices and Logarithms",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) express numbers in index form in different situations; "
                    "b) generate the laws of Indices in different situations; "
                    "c) apply the laws of indices in different situations; "
                    "d) relate powers of 10 to common logarithms in different situations; "
                    "e) appreciate the use of indices and logarithms in real-life situations."
                ),
                "key_inquiry_questions": "How do we express numbers in powers?",
                "suggested_activities": (
                    "Identify base and index form; generate and apply laws of indices using multiplication "
                    "and division; relate powers of 10 to common logarithms; use IT or mathematical tables."
                ),
            },
            {
                "order": 4,
                "title": "1.4 Compound Proportions and Rates of Work",
                "suggested_lessons": 9,
                "learning_outcomes": (
                    "a) divide quantities into proportional parts in real-life situations; "
                    "b) relate different proportional parts in real-life situations; "
                    "c) work out compound proportions using the ratio method in different situations; "
                    "d) calculate rates of work in real-life situations; "
                    "e) appreciate the use of compound proportions and rates of work in real-life situations."
                ),
                "key_inquiry_questions": (
                    "1. What are proportions? "
                    "2. Why do we work fast?"
                ),
                "suggested_activities": (
                    "Divide quantities into proportional parts and express as fractions; compare ratios; "
                    "determine compound proportions; calculate rates of work; play games on IT devices."
                ),
            },
        ],
    },
    {
        "order": 2,
        "title": "2.0 Algebra",
        "sub_strands": [
            {
                "order": 1,
                "title": "2.1 Matrices",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) identify a matrix in different situations; "
                    "b) determine the order of a matrix in different situations; "
                    "c) determine the position of items in a matrix in different situations; "
                    "d) determine the compatibility of matrices in addition and subtraction; "
                    "e) carry out addition and subtraction of matrices in real-life situations; "
                    "f) reflect on the use of matrices in real-life situations."
                ),
                "key_inquiry_questions": "How do we use matrices in real-life situations?",
                "suggested_activities": (
                    "Discuss tables (league tables, travel schedules, shopping lists); arrange rows and columns; "
                    "state order (row x column) and element positions; check compatibility and add/subtract matrices."
                ),
            },
            {
                "order": 2,
                "title": "2.2 Equation of a Straight Line",
                "suggested_lessons": 15,
                "learning_outcomes": (
                    "a) identify the gradient in real-life situations; "
                    "b) determine the gradient of a line from two known points; "
                    "c) determine the equation of a straight line given two points; "
                    "d) determine the equation of a straight line from a known point and a gradient; "
                    "e) express the equation of a straight line in the form of y = mx + c; "
                    "f) interpret the equation y = mx + c in different situations; "
                    "g) determine the x and y intercepts of a straight line; "
                    "h) recognize the use of equations of straight lines in real life."
                ),
                "key_inquiry_questions": "How do we use gradient or steepness in our daily activities?",
                "suggested_activities": (
                    "Discuss steepness/gradient using ladders, stairs, hills; find equations from two points "
                    "or point and gradient; rewrite as y = mx + c; find intercepts; use digital devices."
                ),
            },
            {
                "order": 3,
                "title": "2.3 Linear Inequalities",
                "suggested_lessons": 6,
                "learning_outcomes": (
                    "a) solve linear inequalities in one unknown; "
                    "b) represent linear inequalities in one unknown graphically; "
                    "c) represent linear inequality in two unknowns graphically; "
                    "d) apply linear inequalities to real-life situations; "
                    "e) reflect on the use of linear inequalities in real life."
                ),
                "key_inquiry_questions": (
                    "1. How do we represent linear inequalities in graphs? "
                    "2. How do we use linear inequalities in real-life situations?"
                ),
                "suggested_activities": (
                    "Form and solve linear inequalities in one unknown; generate tables of values and graph "
                    "inequalities in one and two unknowns; shade satisfying regions; use graphing tools."
                ),
            },
        ],
    },
    {
        "order": 3,
        "title": "3.0 Measurements",
        "sub_strands": [
            {
                "order": 1,
                "title": "3.1 Area",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) calculate the area of a pentagon and a hexagon in different situations; "
                    "b) work out the surface area of triangular and rectangular-based prisms; "
                    "c) work out the surface area of triangular, rectangular, and square-based pyramids; "
                    "d) calculate the area of a sector and segment of a circle; "
                    "e) work out the surface area of a cone in real-life situations; "
                    "f) calculate the surface area of a sphere in real-life situations; "
                    "g) recognise the use of the area in real-life situations."
                ),
                "key_inquiry_questions": "How do we work out the area of different surfaces?",
                "suggested_activities": (
                    "Use cutouts for pentagons, hexagons, sectors, and segments; sketch nets and compute "
                    "surface areas of prisms, pyramids, cones, and spheres; explore ethno-math patterns."
                ),
            },
            {
                "order": 2,
                "title": "3.2 Volume of Solids",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) work out the volume of triangular and rectangular-based prisms; "
                    "b) calculate the volume of a triangular, rectangular, and square-based pyramid; "
                    "c) work out the volume of a cone in real-life situations; "
                    "d) determine the volume of a frustum in real-life situations; "
                    "e) calculate the volume of a sphere in real-life situations; "
                    "f) promote the use of volume and capacity of different containers in real-life situations."
                ),
                "key_inquiry_questions": (
                    "1. How do we determine the volume of different solids? "
                    "2. How do we use the volume of solids in real-life situations?"
                ),
                "suggested_activities": (
                    "Collect solids/containers; compute volumes of prisms, pyramids, cones, frustums, and "
                    "spheres; cut pyramid models to form frustums; use IT resources."
                ),
            },
            {
                "order": 3,
                "title": "3.3 Mass, Volume, Weight, and Density",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) convert units of mass from one form to another in different situations; "
                    "b) relate mass and weight in real-life situations; "
                    "c) determine mass, volume, and density of different substances; "
                    "d) apply density to real-life situations; "
                    "e) recognise the use of density in daily life."
                ),
                "key_inquiry_questions": "How do you weigh materials and objects?",
                "suggested_activities": (
                    "Discuss weighing instruments and consumer protection; convert mass units; relate mass "
                    "and weight; determine density from mass and volume; use IT devices."
                ),
            },
            {
                "order": 4,
                "title": "3.4 Time, Distance, and Speed",
                "suggested_lessons": 10,
                "learning_outcomes": (
                    "a) work out speed in km/h and m/s in real-life situations; "
                    "b) work out average speed in real-life situations; "
                    "c) determine velocity in real-life situations; "
                    "d) work out acceleration in real-life situations; "
                    "e) identify the longitudes on the globe; "
                    "f) relate longitudes to time on the globe; "
                    "g) determine the local time of places on the earth along different longitudes; "
                    "h) appreciate the use of time and distance in real-life situations."
                ),
                "key_inquiry_questions": (
                    "1. How do we observe speed in daily activities? "
                    "2. Why does time vary in different places of the world?"
                ),
                "suggested_activities": (
                    "Measure distances/times (e.g., track events) for speed, velocity, and acceleration; "
                    "use globes and maps to relate longitudes and compute local time."
                ),
            },
            {
                "order": 5,
                "title": "3.5 Money",
                "suggested_lessons": 7,
                "learning_outcomes": (
                    "a) identify currencies that are used in different countries; "
                    "b) convert currency from one form to another in real-life situations; "
                    "c) determine export duties charged on goods in real-life situations; "
                    "d) determine import duties charged on goods; "
                    "e) work out excise duty charged on goods and services in real-life situations; "
                    "f) calculate value added tax charged on goods and services; "
                    "g) appreciate the use of money in day-to-day activities."
                ),
                "key_inquiry_questions": (
                    "1. Why do we change currencies from one form to another? "
                    "2. How do we determine taxes charged on different goods?"
                ),
                "suggested_activities": (
                    "Compile currency collages; convert Kenya Shillings to/from foreign currencies; "
                    "calculate export/import duties, excise duty, and VAT using receipts."
                ),
            },
            {
                "order": 6,
                "title": "3.6 Approximations and Errors",
                "suggested_lessons": 4,
                "learning_outcomes": (
                    "a) approximate quantities in measurements in different situations; "
                    "b) determine errors using estimations and actual measurements of quantities; "
                    "c) determine percentage errors using actual measurements of quantities; "
                    "d) appreciate approximations and errors in real-life situations."
                ),
                "key_inquiry_questions": "How do we estimate measurements of different quantities?",
                "suggested_activities": (
                    "Estimate and measure length, area, volume, capacity, and mass; compute errors and "
                    "percentage errors; use IT devices and relate to consumer awareness."
                ),
            },
        ],
    },
    {
        "order": 4,
        "title": "4.0 Geometry",
        "sub_strands": [
            {
                "order": 1,
                "title": "4.1 Coordinates and Graphs",
                "suggested_lessons": 6,
                "learning_outcomes": (
                    "a) plot out points on a Cartesian plane; "
                    "b) draw a straight-line graph given an equation; "
                    "c) draw parallel lines on the Cartesian plane; "
                    "d) relate the gradients of parallel lines; "
                    "e) draw perpendicular lines on the Cartesian plane; "
                    "f) relate the gradients of perpendicular lines; "
                    "g) apply graphs of straight lines in a real-life situation."
                ),
                "key_inquiry_questions": (
                    "1. How do we draw graphs of straight lines? "
                    "2. How do we interpret graphs of straight lines?"
                ),
                "suggested_activities": (
                    "Plot points and generate tables of values for straight-line graphs; establish "
                    "gradient relationships for parallel and perpendicular lines."
                ),
            },
            {
                "order": 2,
                "title": "4.2 Scale Drawing",
                "suggested_lessons": 14,
                "learning_outcomes": (
                    "a) identify compass and true bearings in real-life situations; "
                    "b) determine the bearing of a point from another point in real-life situations; "
                    "c) locate a point using bearing and distance in real-life situations; "
                    "d) identify angles of elevation in real-life situations; "
                    "e) determine angles of elevation in different situations; "
                    "f) identify angles of depression in real-life situations; "
                    "g) determine angles of depression in different situations; "
                    "h) apply scale drawing in simple surveying; "
                    "i) appreciate the use of scale drawing in real-life situations."
                ),
                "key_inquiry_questions": "How do we use scale drawing in real life?",
                "suggested_activities": (
                    "Draw compass and true bearings; locate points with bearings/distances; determine "
                    "angles of elevation and depression via scale drawing; apply to simple surveying."
                ),
            },
            {
                "order": 3,
                "title": "4.3 Similarity and Enlargement",
                "suggested_lessons": 8,
                "learning_outcomes": (
                    "a) identify similar figures and their properties; "
                    "b) draw similar figures in different situations; "
                    "c) determine properties of enlargement of different figures; "
                    "d) apply properties of enlargement to draw similar objects and their images; "
                    "e) determine the linear scale factor of similar figures; "
                    "f) promote the use of similarity and enlargement in real-life situations."
                ),
                "key_inquiry_questions": (
                    "1. What are similar objects? "
                    "2. How do we use enlargement in real-life situations?"
                ),
                "suggested_activities": (
                    "Sort similar objects and note properties; scale-draw similar figures; determine "
                    "properties of enlargement and linear scale factor; enlarge figures using IT."
                ),
            },
            {
                "order": 4,
                "title": "4.4 Trigonometry",
                "suggested_lessons": 7,
                "learning_outcomes": (
                    "a) identify angles and sides of right-angled triangles in different situations; "
                    "b) identify Sine, Cosine, and Tangent ratios from a right-angled triangle; "
                    "c) read tables of trigonometric ratios for acute angles; "
                    "d) determine trigonometric ratios of acute angles using calculators; "
                    "e) apply trigonometric ratios to calculate lengths and angles of right-angled triangles; "
                    "f) appreciate the use of trigonometric ratios in real-life situations."
                ),
                "key_inquiry_questions": "What is the relationship between angles and sides in a right-angled triangle?",
                "suggested_activities": (
                    "Identify sides and angles of right-angled triangles; relate sine, cosine, and tangent "
                    "ratios; read mathematical tables and use calculators/IT devices."
                ),
            },
        ],
    },
    {
        "order": 5,
        "title": "5.0 Data Handling and Probability",
        "sub_strands": [
            {
                "order": 1,
                "title": "5.1 Data Interpretation (Grouped Data)",
                "suggested_lessons": 6,
                "learning_outcomes": (
                    "a) determine appropriate class width for grouping data; "
                    "b) draw frequency distribution tables of grouped data; "
                    "c) identify the modal class of grouped data; "
                    "d) calculate the mean of grouped data from real-life situations; "
                    "e) determine the median of grouped data from real-life situations; "
                    "f) appreciate data interpretation in real-life situations."
                ),
                "key_inquiry_questions": "How do we interpret data?",
                "suggested_activities": (
                    "Determine class width and tally frequency distribution tables; identify modal class; "
                    "compute mean and median of grouped data; use IT devices."
                ),
            },
            {
                "order": 2,
                "title": "5.2 Probability",
                "suggested_lessons": 6,
                "learning_outcomes": (
                    "a) perform experiments involving equal and likely outcomes in different situations; "
                    "b) determine the range of probability of an event; "
                    "c) identify mutually exclusive events in real-life situations; "
                    "d) perform experiments of single chance involving mutually exclusive events; "
                    "e) perform experiments involving independent events in different situations; "
                    "f) draw a tree diagram for a single outcome; "
                    "g) appreciate the probability of events occurring in real-life situations."
                ),
                "key_inquiry_questions": "Why is probability important in real-life situations?",
                "suggested_activities": (
                    "Conduct probability experiments; determine range of probability; explore mutually "
                    "exclusive and independent events; draw tree diagrams; use IT resources."
                ),
            },
        ],
    },
]