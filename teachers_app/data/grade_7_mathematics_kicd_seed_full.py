"""
Complete KICD Rationalized Curriculum Seed Data & Seeder Helper
Subject: Mathematics
Level: Junior School - Grade 7
Source: KICD Junior School Curriculum Design, Mathematics Grade 7 (revised 2024)
Coverage: Strands 1.0 - 5.0 (18 Sub-Strands, 148 Lessons)

Note on lesson counts: the KICD design lists Money as 14 lessons in its summary
table but 12 lessons in the detailed section. 12 is used here (total 148).
Change "suggested_lessons" under 3.7 Money to 14 if you want the stated 150.
"""

from django.db import transaction

MATHEMATICS_GRADE_7_CURRICULUM = [
    # =========================================================================
    # STRAND 1.0: NUMBERS
    # =========================================================================
    {
        "theme": "Strand 1.0: Numbers",
        "strand_order": 1,
        "strand_title": "1.0 Numbers",
        "sub_strand_order": 1,
        "title": "1.1 Whole Numbers",
        "suggested_lessons": 20,
        "key_inquiry_questions": (
            "1. Why do we write numbers in words and/or symbols?\n"
            "2. Where do we write numbers in words or symbols?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand the learner should be able to:\n"
            "a) use place value and total value of digits up to hundreds of millions in real-life\n"
            "b) read and write numbers in symbols up to hundreds of millions in real-life situations\n"
            "c) read and write numbers in words up to millions for fluency\n"
            "d) round off numbers up to the nearest hundreds of millions in real-life situations\n"
            "e) classify natural numbers as even, odd, and prime in different situations\n"
            "f) apply operations of whole numbers in real-life situations\n"
            "g) identify number sequences in different situations\n"
            "h) create number sequence for playing number games\n"
            "i) appreciate the use of whole numbers in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify and write place value and total value of digits using place value apparatus\n"
            "- read and write numbers in symbols on number cards or charts\n"
            "- read and write numbers in words on number cards or charts and practise writing dummy cheques for different sums of money\n"
            "- work in teams to prepare and use place value charts to round off numbers\n"
            "- play a number game, make number cards, sort and classify numbers according to those that are even, odd, or prime\n"
            "- work out or perform 2, 3, or more combined operations in the correct order using digital devices\n"
            "- identify the number patterns to work out number sequences\n"
            "- play games of creating number puzzles that involve number sequences using IT devices or other materials."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": (
            "Place value apparatus\n"
            "Number charts\n"
            "Number cards\n"
            "Multiplication table"
        ),
        "non_formal_activities": (
            "Prepare or improvise number charts and different Place value apparatus."
        ),
    },
    {
        "theme": "Strand 1.0: Numbers",
        "strand_order": 1,
        "strand_title": "1.0 Numbers",
        "sub_strand_order": 2,
        "title": "1.2 Factors",
        "suggested_lessons": 7,
        "key_inquiry_questions": (
            "1. Where do we use factors in day-to-day activities?\n"
            "2. How do we use factors in day-to-day activities?\n"
            "3. How do we apply the GCD and the LCM in day-to-day activities?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) test divisibility of numbers by 2, 3, 4, 5, 6, 8, 9, 10 and 11 in different situations\n"
            "b) express composite numbers as a product of prime factors in different situations\n"
            "c) work out the Greatest Common Divisor (GCD) and the Least Common Multiples (LCM) of numbers by factor method in different situations\n"
            "d) apply the Greatest Common Divisor (GCD) and the Least Common Multiples (LCM) in real-life situations\n"
            "e) reflect on the use of factors in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- determine divisibility of numbers using regrouping and divisibility rule worksheets\n"
            "- write factors of composite numbers by factorisation, factor tree, factor rainbow in charts, colour charts or cards using locally available materials\n"
            "- use factors to determine the LCM and the GCD using number cards or charts\n"
            "- use IT to access factors of numbers including songs/poems or games on divisibility tests\n"
            "- work out application questions and solve problems relating to the GCD and the LCM in real-life situations\n"
            "- use IT to practise working out the GCD and the LCM, for example through matching activities or games."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments"
        ),
        "suggested_resources": "Multiplication tables",
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 1.0: Numbers",
        "strand_order": 1,
        "strand_title": "1.0 Numbers",
        "sub_strand_order": 3,
        "title": "1.3 Fractions",
        "suggested_lessons": 9,
        "key_inquiry_questions": (
            "1. How do we use fractions in daily activities?\n"
            "2. Where do we use fractions in daily activities?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) compare fractions in different situations\n"
            "b) add fractions in different situations\n"
            "c) subtract fractions in different situations\n"
            "d) multiply fractions by a whole number, fraction, and a mixed number in real-life situations\n"
            "e) identify the reciprocals of fractions in different situations\n"
            "f) divide fractions by a whole number, fraction, and a mixed fraction in real-life situations\n"
            "g) divide a whole number by fractions in different situations\n"
            "h) identify number sequences involving fractions in different situations\n"
            "i) create number sequences involving fractions for playing number games\n"
            "j) recognise the use of fractions in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- discuss and arrange fractions in increasing and decreasing order using different strategies\n"
            "- arrange fractions in ascending or descending order using fraction cards\n"
            "- add and subtract fractions in cut-outs, cards, charts, and concrete objects\n"
            "- multiply and divide fractions in cut-outs, cards, charts, and models\n"
            "- use flip cards to discuss reciprocals\n"
            "- play games of creating number puzzles that involve fractions number sequences using IT devices or other materials\n"
            "- create a fraction sequence game that can be used for play and learning\n"
            "- use IT devices to work out operations of fractions."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments"
        ),
        "suggested_resources": "Multiplication tables",
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 1.0: Numbers",
        "strand_order": 1,
        "strand_title": "1.0 Numbers",
        "sub_strand_order": 4,
        "title": "1.4 Decimals",
        "suggested_lessons": 6,
        "key_inquiry_questions": (
            "1. Where are decimals applicable in real-life?\n"
            "2. How do you use decimals in daily activities?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) identify the place value and the total value of digits in decimals in real-life\n"
            "b) multiply decimals by a whole number and by a decimal in real-life situations\n"
            "c) divide decimals by a whole number and by a decimal in real-life situations\n"
            "d) recognise the use of decimals in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- discuss, state, and use the place value and the total value of decimals using place value apparatus and worksheets\n"
            "- multiply and divide decimals using cut-outs, cards, charts, and models\n"
            "- use calculators and other IT devices to work out operations of decimals\n"
            "- play games involving multiplication and division of decimals."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": (
            "Equivalent fraction board\n"
            "Circular and Rectangular cut-outs\n"
            "Counters"
        ),
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 1.0: Numbers",
        "strand_order": 1,
        "strand_title": "1.0 Numbers",
        "sub_strand_order": 5,
        "title": "1.5 Squares and Square Roots",
        "suggested_lessons": 5,
        "key_inquiry_questions": (
            "1. Where do we apply squares and square roots in daily activities?\n"
            "2. How do we apply squares and square roots in daily activities?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) determine the squares of whole numbers, fractions, and decimals by multiplication in different situations\n"
            "b) determine the square roots of whole numbers, fractions, and decimals of perfect squares in different situations\n"
            "c) appreciate the use of squares and square roots in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- work out squares of numbers using grids and charts, long multiplication method, and calculators\n"
            "- work out square roots of numbers using factors method, division method, and calculators\n"
            "- use IT devices to play games involving squares and square roots."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Class activities"
        ),
        "suggested_resources": (
            "Place value charts\n"
            "Number cards"
        ),
        "non_formal_activities": "",
    },

    # =========================================================================
    # STRAND 2.0: ALGEBRA
    # =========================================================================
    {
        "theme": "Strand 2.0: Algebra",
        "strand_order": 2,
        "strand_title": "2.0 Algebra",
        "sub_strand_order": 1,
        "title": "2.1 Algebraic Expressions",
        "suggested_lessons": 5,
        "key_inquiry_questions": "How do we use algebraic expressions in daily activities?",
        "learning_outcomes": (
            "By the end of the sub-strands the learner should be able to:\n"
            "a) form algebraic expressions from real-life situations\n"
            "b) form algebraic expressions from simple algebraic statements in real-life situations\n"
            "c) simplify algebraic expressions in real-life situations\n"
            "d) appreciate the use of algebraic expressions in real-life."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- discuss and classify objects in their immediate environment according to given attributes such as similarities or differences\n"
            "- discuss how to form algebraic expressions from the classified objects\n"
            "- read and interpret algebraic statements to form algebraic expressions\n"
            "- discuss how to simplify algebraic expressions from the classified objects\n"
            "- use IT to work out exercises and activities in algebra or drag-and-drop activities to group similar objects."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": "Information from different sources",
        "non_formal_activities": (
            "Carry out activities involving classifying objects in their immediate environment "
            "according to given attributes such as similarities or differences. This can be done at home. "
            "Take photos and share with the class or school. Use the concept of classification of objects "
            "or things at school and home to be orderly."
        ),
    },
    {
        "theme": "Strand 2.0: Algebra",
        "strand_order": 2,
        "strand_title": "2.0 Algebra",
        "sub_strand_order": 2,
        "title": "2.2 Linear Equations",
        "suggested_lessons": 6,
        "key_inquiry_questions": (
            "1. How do we use linear equations in real-life?\n"
            "2. Why do we use linear equations in real-life?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) form linear equations in one unknown in different situations\n"
            "b) solve linear equations in one unknown in different situations\n"
            "c) apply linear equations in one unknown to real-life situations\n"
            "d) reflect on the use of linear equations in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- role play activities involving equations with one unknown for example weighing using beam balance, and dramatise shopping activities\n"
            "- discuss how to form and solve linear equations generated from role play activities\n"
            "- use IT devices or other resources to form and solve linear equations."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": "Information from different sources",
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 2.0: Algebra",
        "strand_order": 2,
        "strand_title": "2.0 Algebra",
        "sub_strand_order": 3,
        "title": "2.3 Linear Inequalities",
        "suggested_lessons": 8,
        "key_inquiry_questions": (
            "1. How do we use linear inequalities in real-life?\n"
            "2. Why do we use linear inequalities in real-life?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand the learner should be able to:\n"
            "a) apply inequality symbols to inequality statements in learning situations\n"
            "b) form simple linear inequalities in one unknown in different situations\n"
            "c) illustrate simple inequalities on a number line\n"
            "d) form compound inequality statements in one unknown in different situations\n"
            "e) illustrate compound inequalities in one unknown on a number line\n"
            "f) appreciate the use of linear inequalities in real-life."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- use inequality cards to complete simple inequality statements using symbols\n"
            "- use inequality cards/objects to form simple linear inequalities with one unknown\n"
            "- draw and represent simple inequality statements on a number line\n"
            "- use inequality cards to complete compound inequality statements, including examples such as the number of boys and girls in class\n"
            "- draw and represent compound inequality statements on a number line\n"
            "- use IT devices in graphing tools to present solutions to inequalities."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Class activities"
        ),
        "suggested_resources": "Information from different sources",
        "non_formal_activities": "",
    },

    # =========================================================================
    # STRAND 3.0: MEASUREMENTS
    # =========================================================================
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 1,
        "title": "3.1 Pythagorean Relationship",
        "suggested_lessons": 4,
        "key_inquiry_questions": "How do we use Pythagorean relationships in real-life situations?",
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) recognise the sides of a right-angled triangle in different situations\n"
            "b) identify Pythagorean relationships in different situations\n"
            "c) apply Pythagorean relationship to real-life situations\n"
            "d) promote the use of Pythagoras Theorem in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- draw and represent practical cases of right-angled triangles of an object leaning on a wall at different positions and recognise the sides as the hypotenuse, the height, and the base (e.g., a ladder leaning on a wall)\n"
            "- do a variety of activities such as counting squares on different sides of a 3, 4, 5 right-angled triangle, establish the Pythagorean relationship, and practise using other right-angled triangles\n"
            "- work out exercises related to the Pythagorean relationship\n"
            "- create Pythagorean relationship puzzles\n"
            "- use IT devices and other resources to explore the use of Pythagorean relationships in daily life."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out of school/home assignments"
        ),
        "suggested_resources": (
            "Ladder\n"
            "Stairs\n"
            "Square cut-outs\n"
            "1cm squares\n"
            "1m squares"
        ),
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 2,
        "title": "3.2 Length",
        "suggested_lessons": 6,
        "key_inquiry_questions": (
            "1. Why do we use different units of measuring length?\n"
            "2. How do we measure the perimeter of different objects?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) convert units of length from one form to another involving cm, dm, m, Dm, Hm in learning situations\n"
            "b) perform operations involving units of length in different situations\n"
            "c) work out the perimeter of plane figures in different situations\n"
            "d) work out the circumference of circles in different situations\n"
            "e) promote the use of length in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- generate conversion tables involving cm, dm, m, Dm, Hm\n"
            "- carry out different operations involving length\n"
            "- watch videos on correct procedures for measuring length and working out perimeter\n"
            "- use appropriate measuring tools to measure the length of various objects\n"
            "- measure and work out perimeter of different plane figures including combined shapes\n"
            "- measure the circumference and diameter of different circular objects and establish that the relationship between circumference and diameter is Pi\n"
            "- use Pi to practise working out the circumference of circles, using IT devices for calculations where available."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Class activities"
        ),
        "suggested_resources": (
            "Metre Rule\n"
            "1metre ticks\n"
            "Tape measure"
        ),
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 3,
        "title": "3.3 Area",
        "suggested_lessons": 8,
        "key_inquiry_questions": (
            "1. What are plane figures?\n"
            "2. How do we work out the areas of plane figures?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) identify the relationship between square metre (m²) and hectares as units of measuring area\n"
            "b) work out the area of a rectangle, parallelogram, rhombus, and trapezium in different situations\n"
            "c) work out the area of circles in different situations\n"
            "d) calculate the area of borders and combined shapes in real-life situations\n"
            "e) recognize the use of area in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- generate conversion tables involving square metres and hectares as units of measuring area\n"
            "- use cut-outs to find the area of plane figures\n"
            "- watch videos on how to cut-out a circle into small sectors to demonstrate how to derive the formula for the area of a circle\n"
            "- cut out a circle into small sectors and rearrange it to form a rectangle to derive the formula for the area of a circle\n"
            "- practise cutting out the plane figures of combined shapes into different shapes to work out the area."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Out of school/home assignments or activities"
        ),
        "suggested_resources": (
            "Square cut-outs\n"
            "1cm squares\n"
            "1m squares"
        ),
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 4,
        "title": "3.4 Volume and Capacity",
        "suggested_lessons": 8,
        "key_inquiry_questions": (
            "1. Where do we use volume and capacity in daily activities?\n"
            "2. Why do we measure volume?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) identify metre cube (m³) as a unit of volume in measurements\n"
            "b) convert metre cube (m³) into centimeter cube (cm³) and vice versa in different situations\n"
            "c) work out the volume of cubes, cuboids, and cylinders in different situations\n"
            "d) identify the relationship between cm³, m³ and litres in real-life situations\n"
            "e) relate volume to capacity in real-life situations\n"
            "f) work out the capacity of containers in real-life situations\n"
            "g) promote the use of volume and capacity in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- make a cube of sides 1 metre using locally available materials\n"
            "- discuss and work out the conversions of cm cube (cm³) to m cube (m³) and vice versa\n"
            "- collect labeled containers of different volume and capacity from the environment\n"
            "- generate conversion tables of volume and capacity\n"
            "- create models of cubes, cuboids, and cylinders which they will use to work out volume\n"
            "- watch videos on volume and capacity."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Class activities\n"
            "Out of school/home assignments or activities"
        ),
        "suggested_resources": (
            "Cubes\n"
            "Cuboids\n"
            "Cylinders\n"
            "Pyramids\n"
            "Spheres\n"
            "Cut-outs of Rectangles, Circles, and Triangles of different Sizes"
        ),
        "non_formal_activities": (
            "Measure the volume of liquids using containers of different sizes from smallest to biggest. "
            "Relate this to the packaging of goods such as water, milk, and other things in the marketplace "
            "and how this affects consumer awareness and protection."
        ),
    },
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 5,
        "title": "3.5 Time, Distance, and Speed",
        "suggested_lessons": 8,
        "key_inquiry_questions": (
            "1. Why do we relate distance, time and speed?\n"
            "2. What is the importance of speed in daily activities?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) identify units of measuring time in real-life situations\n"
            "b) convert units of time from one form to another in learning situations\n"
            "c) convert units of measuring distance in learning situations\n"
            "d) identify speed as distance covered per unit time in different situations\n"
            "e) work out speed in km/h and m/s in real-life situations\n"
            "f) convert units of speed from kilometers per hour (Km/h) to meters per second (m/s) and vice versa in real-life situations\n"
            "g) reflect on the use of time, distance, and speed in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- use analog or digital clock to tell time in hours, minutes, and seconds and discuss the units of time\n"
            "- create a conversion table on units of time\n"
            "- discuss and estimate distances between two or more points and convert distances in Km to meters and vice versa\n"
            "- engage in activities that involve distance and time such as track events to relate time, distance, and speed\n"
            "- discuss how long they take to travel from home to school, discuss the aspects of distance, and time taken to get to school\n"
            "- practise calculating speed in km/h or m/s\n"
            "- read and interpret a road sign on speed\n"
            "- identify and discuss the importance of speed limiters to ensure road safety\n"
            "- play digital games involving racing or watch marathons."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": (
            "Analogue and Digital clocks\n"
            "Digital watches\n"
            "Stopwatches"
        ),
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 6,
        "title": "3.6 Temperature",
        "suggested_lessons": 6,
        "key_inquiry_questions": (
            "1. How does temperature affect our everyday lives?\n"
            "2. How do we measure temperature?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) describe the temperature conditions of the immediate environment as either warm, hot or cold\n"
            "b) compare temperature using hotter, warmer, colder and same as in different situations\n"
            "c) identify units of measuring temperature as degrees Celsius and Kelvin in different situations\n"
            "d) convert units of measuring temperature from degree Celsius to Kelvin and vice-versa\n"
            "e) work out temperature in degrees Celsius and Kelvin in real-life situations\n"
            "f) use IT devices or other resources to read temperature conditions of different places\n"
            "g) recognise temperature changes in the environment."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- move to the field, observe the temperature in the environment, and discuss the temperature conditions as either warm, hot or cold\n"
            "- discuss and test the temperature of different substances using arbitrary methods like touching, cold, warm, or hot water (exercise caution when dealing with hot substances)\n"
            "- identify and use tools for measuring temperature, for example, thermometers that are in degrees Celsius\n"
            "- work out conversions of temperature from degrees Celsius to Kelvin and vice versa\n"
            "- practise using IT devices or other resources to determine the temperature of different places in degrees Celsius and Kelvin."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": (
            "Thermometer\n"
            "Weather charts"
        ),
        "non_formal_activities": (
            "Record weather changes for some time, for example, a month/term and discuss how this affects "
            "the way one dresses."
        ),
    },
    {
        "theme": "Strand 3.0: Measurements",
        "strand_order": 3,
        "strand_title": "3.0 Measurements",
        "sub_strand_order": 7,
        "title": "3.7 Money",
        "suggested_lessons": 12,
        "key_inquiry_questions": (
            "1. Why do we use money in daily activities?\n"
            "2. What considerations would we make when buying or selling?\n"
            "3. What is involved in mobile money transactions?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) work out profit and loss in real-life situations\n"
            "b) calculate the percentage profit and loss in different situations\n"
            "c) calculate discount and percentage discount of different goods and services\n"
            "d) calculate commission and percentage commission in real-life situations\n"
            "e) interpret bills at home\n"
            "f) prepare bills in real-life situations\n"
            "g) work out postal charges in real-life situations\n"
            "h) identify mobile money services for different transactions\n"
            "i) work out mobile money transactions in real-life situations\n"
            "j) use IT devices or other resources to learn more about money transactions\n"
            "k) recognise the use of money in day-to-day activities."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- role play shopping and selling activities involving profit, loss, discount and commission\n"
            "- work out profit and loss involving different activities and settings\n"
            "- work out the percentage profit/loss from the role play activities\n"
            "- work out discount and percentage discount from model shopping activities\n"
            "- work out commission and percentage commission from the role play activities\n"
            "- identify different types of bills and read the components of bills\n"
            "- prepare bills for different items and expenses\n"
            "- visit a post office to gather information on postal services and charges\n"
            "- work out postal charges of different services\n"
            "- discuss and identify mobile money services\n"
            "- work out mobile money transactions, for example, in sending or receiving money, credit, and savings\n"
            "- generate bills, pay for goods and services, and other online transactions using IT devices."
        ),
        "assessment_methods": (
            "Class written tests\n"
            "Class activities\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": (
            "Price List\n"
            "Classroom shop\n"
            "Electronic money tariffs charts"
        ),
        "non_formal_activities": "",
    },

    # =========================================================================
    # STRAND 4.0: GEOMETRY
    # =========================================================================
    {
        "theme": "Strand 4.0: Geometry",
        "strand_order": 4,
        "strand_title": "4.0 Geometry",
        "sub_strand_order": 1,
        "title": "4.1 Angles",
        "suggested_lessons": 8,
        "key_inquiry_questions": (
            "1. What are angles?\n"
            "2. Where do we use angles in real-life situations?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) relate different types of angles on a straight line in real-life situations\n"
            "b) solve angles at a point in learning situations\n"
            "c) relate angles on a transversal in different situations\n"
            "d) solve angles in a parallelogram in different situations\n"
            "e) identify angle properties of polygons up to hexagons in different situations\n"
            "f) relate interior angles, exterior angles, and the number of sides of a polygon up to hexagons in different situations\n"
            "g) solve angles and sides of polygons up to hexagons in learning situations\n"
            "h) reflect on the use of angles in objects within the environment."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- discuss positions of objects in the immediate environment in relation to angles\n"
            "- draw straight lines with different angles, measure, and relate them\n"
            "- draw different angles at a point, measure, relate, and work out angles at point\n"
            "- draw transversals, measure and relate angles in a transversal\n"
            "- draw parallelograms, measure and relate various angles in a parallelogram\n"
            "- use cut-outs or drawings of different polygons up to hexagon, measure the interior angles, and relate to the number of right angles\n"
            "- use cut-outs or drawings of different polygons up to hexagon, measure interior and exterior angles and relate to the number of sides\n"
            "- work out angles and sides in different polygons up to hexagon\n"
            "- draw angles at a point and in parallelograms using IT devices or other resources."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests\n"
            "Out-of-school/home assignments or activities"
        ),
        "suggested_resources": (
            "Unit angles\n"
            "Protractors\n"
            "Rulers\n"
            "Straight edges"
        ),
        "non_formal_activities": "",
    },
    {
        "theme": "Strand 4.0: Geometry",
        "strand_order": 4,
        "strand_title": "4.0 Geometry",
        "sub_strand_order": 2,
        "title": "4.2 Geometrical Constructions",
        "suggested_lessons": 12,
        "key_inquiry_questions": (
            "1. Where do we use geometric constructions in real-life situations?\n"
            "2. Why do we use geometric constructions?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) measure different angles in learning situations\n"
            "b) bisect angles using a ruler and a pair of compasses only in learning situations\n"
            "c) construct 90°, 45°, 60°, 30° and other angles that are multiples of 7.5° using a ruler and a pair of compasses only in learning situations\n"
            "d) construct different triangles using a ruler and a pair of compasses only in different situations\n"
            "e) construct circles using a ruler and a pair of compasses only in different situations\n"
            "f) recognise use of geometric constructions of different shapes in objects."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- draw and measure different angles\n"
            "- draw and bisect different angles\n"
            "- construct 90°, 45°, 60°, 30° including 120°, 105° and practise drawing angles that are multiples of 7.5° using a pair of compasses and rulers\n"
            "- construct triangles using a pair of compasses and rulers\n"
            "- construct circles using a pair of compasses and rulers\n"
            "- use IT devices on graphics to draw angles and circles, watch videos of bisecting angles and constructing angles and circles."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests"
        ),
        "suggested_resources": (
            "Pair of compasses\n"
            "Rulers"
        ),
        "non_formal_activities": "",
    },

    # =========================================================================
    # STRAND 5.0: DATA HANDLING AND PROBABILITY
    # =========================================================================
    {
        "theme": "Strand 5.0: Data Handling and Probability",
        "strand_order": 5,
        "strand_title": "5.0 Data Handling and Probability",
        "sub_strand_order": 1,
        "title": "5.1 Data Handling",
        "suggested_lessons": 10,
        "key_inquiry_questions": (
            "1. Why do we collect data?\n"
            "2. How do we represent data?\n"
            "3. How do we interpret data?"
        ),
        "learning_outcomes": (
            "By the end of the sub-strand, the learner should be able to:\n"
            "a) state the meaning of data in a learning situation\n"
            "b) collect data from different situations\n"
            "c) draw frequency distribution table of data from different sources\n"
            "d) determine a suitable scale for graphs of data from different situations\n"
            "e) draw pictographs of data from real-life situations\n"
            "f) draw bar graphs of data from different sources\n"
            "g) interpret bar graphs of data from real-life situations\n"
            "h) draw pie charts of data from real-life situations\n"
            "i) interpret pie charts of data from real-life situations\n"
            "j) draw a line graph of data from different situations\n"
            "k) interpret travel graphs from real-life situations\n"
            "l) promote the use of data in real-life situations."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- discuss, collect, and organise data from immediate environment\n"
            "- tally and represent the data in frequency tables\n"
            "- discuss and come up with a suitable scale to represent data in graphs\n"
            "- discuss and use a suitable scale to draw pictographs from data\n"
            "- discuss and use a suitable scale to draw bar graphs from data\n"
            "- discuss and interpret bar graphs of data\n"
            "- discuss and represent data on pie charts\n"
            "- discuss and interpret pie charts of data\n"
            "- use a suitable scale to represent and interpret data from line graphs\n"
            "- discuss and interpret travel graphs from real-life situations\n"
            "- draw pie charts and pictographs, and read data from bar graphs using IT devices or watch videos relating to data."
        ),
        "assessment_methods": (
            "Class activities\n"
            "Class written tests"
        ),
        "suggested_resources": "Data from different sources",
        "non_formal_activities": (
            "Undertake project that may involve data collection and presentation"
        ),
    },
]


def _to_text(value):
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return "\n".join(str(v).strip() for v in value if str(v).strip())
    return str(value).strip()


def _split_lines(value):
    text = _to_text(value)
    if not text:
        return []
    return [line.strip() for line in text.splitlines() if line.strip()]


def _merge_or_get_area(subject_model, subject_name, grade_name):
    matching_areas = list(
        subject_model.objects.filter(
            name__iexact=subject_name,
            grade_label__iexact=grade_name,
        ).order_by("id")
    )
    if matching_areas:
        primary = matching_areas[0]
        if not primary.level_label:
            primary.level_label = "Junior School"
        if hasattr(primary, "is_rationalized"):
            primary.is_rationalized = True
        if hasattr(primary, "curriculum_version"):
            primary.curriculum_version = "KICD Rationalized"
        primary.save()

        for duplicate in matching_areas[1:]:
            for rel in primary._meta.related_objects:
                accessor = rel.get_accessor_name()
                related_manager = getattr(duplicate, accessor, None)
                if related_manager is not None and rel.field.name:
                    related_manager.update(**{rel.field.name: primary})
            duplicate.delete()

        return primary

    created, _ = subject_model.objects.get_or_create(
        name=subject_name,
        grade_label=grade_name,
        defaults={
            "level_label": "Junior School",
            "is_rationalized": True,
            "curriculum_version": "KICD Rationalized",
        },
    )
    return created


def seed_grade_7_mathematics(
    subject_model,
    grade_model,
    strand_model,
    sub_strand_model,
    resource_model=None,
    subject_name="Mathematics",
    grade_name="Grade 7",
    clear_existing=False,
):
    with transaction.atomic():
        area = _merge_or_get_area(subject_model, subject_name, grade_name)

        if clear_existing:
            strand_model.objects.filter(area=area).delete()
            if resource_model is not None:
                resource_model.objects.filter(area=area).delete()
        else:
            valid_strand_titles = {
                item["strand_title"] for item in MATHEMATICS_GRADE_7_CURRICULUM
            }
            strand_model.objects.filter(area=area).exclude(
                title__in=valid_strand_titles
            ).delete()

            # Remove stale sub-strands left over from older data under the same
            # strand titles, so old and new content never mix.
            valid_sub_titles = {
                item["title"] for item in MATHEMATICS_GRADE_7_CURRICULUM
            }
            sub_strand_model.objects.filter(strand__area=area).exclude(
                title__in=valid_sub_titles
            ).delete()

        created_strands = 0
        created_sub_strands = 0
        updated_sub_strands = 0
        created_resources = 0
        updated_resources = 0
        strand_order_map = {}

        for item in MATHEMATICS_GRADE_7_CURRICULUM:
            s_title = item["strand_title"]
            if s_title not in strand_order_map:
                strand_order_map[s_title] = len(strand_order_map) + 1

            strand, s_created = strand_model.objects.update_or_create(
                area=area,
                title=s_title,
                defaults={
                    "order": item.get("strand_order") or strand_order_map[s_title],
                },
            )
            if s_created:
                created_strands += 1

            sub_defaults = {
                "order": item["sub_strand_order"],
                "suggested_lessons": item["suggested_lessons"],
                "key_inquiry_questions": _to_text(item["key_inquiry_questions"]),
                "learning_outcomes": _to_text(item["learning_outcomes"]),
                "suggested_activities": _to_text(item["suggested_activities"]),
            }
            for attr in (
                "assessment_methods",
                "suggested_resources",
                "non_formal_activities",
            ):
                if hasattr(sub_strand_model, attr):
                    sub_defaults[attr] = _to_text(item.get(attr))

            sub_strand, ss_created = sub_strand_model.objects.update_or_create(
                strand=strand,
                title=item["title"],
                defaults=sub_defaults,
            )
            if ss_created:
                created_sub_strands += 1
            else:
                updated_sub_strands += 1

            if resource_model is not None:
                for res_title in _split_lines(item.get("suggested_resources")):
                    _, r_created = resource_model.objects.update_or_create(
                        area=area,
                        sub_strand=sub_strand,
                        title=res_title,
                        defaults={
                            "resource_type": "WORKSHEET",
                            "notes_content": _to_text(item.get("non_formal_activities")),
                        },
                    )
                    if r_created:
                        created_resources += 1
                    else:
                        updated_resources += 1

    return {
        "total_entries": len(MATHEMATICS_GRADE_7_CURRICULUM),
        "created_strands": created_strands,
        "created_sub_strands": created_sub_strands,
        "updated_sub_strands": updated_sub_strands,
        "created_resources": created_resources,
        "updated_resources": updated_resources,
    }