"""
Complete KICD Rationalized Curriculum Seed Data & Seeder Helper
Subject: English
Level: Junior School — Grade 7
Coverage: Themes 1.0 – 15.0 (75 Sub-Strands)
"""

import re
from django.db import models, transaction

ENGLISH_GRADE_7_CURRICULUM = [
    # =========================================================================
    # THEME 1.0: PERSONAL RESPONSIBILITY
    # =========================================================================
    {
        "theme": "Theme 1.0: Personal Responsibility",
        "strand_order": 1,
        "strand_title": "1.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "1.1.1 Conversational Skills: Polite Language",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why is it important to use polite language in communication?\n"
            "2. How can you show politeness when interacting with others?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify polite words and expressions used in conversations,\n"
            "b) use polite expressions in varied social contexts,\n"
            "c) appreciate the role of polite language in maintaining harmonious relationships."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to recorded or live dialogues to identify polite words and expressions,\n"
            "- role-play telephone and face-to-face conversations using polite language,\n"
            "- compile and display charts of polite expressions for peer review."
        ),
    },
    {
        "theme": "Theme 1.0: Personal Responsibility",
        "strand_order": 2,
        "strand_title": "1.2 Reading",
        "sub_strand_order": 1,
        "title": "1.2.1 Extensive Reading: Independent Reading",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why should we read widely?\n"
            "2. What factors do you consider when selecting reading materials?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) select appropriate reading materials from print and digital sources,\n"
            "b) read grade-appropriate texts independently for information and enjoyment,\n"
            "c) value independent reading for lifelong learning."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- preview titles, covers, and blurbs to select suitable reading materials,\n"
            "- read independently and record new words and summaries in a reading log,\n"
            "- recommend reading materials to peers."
        ),
    },
    {
        "theme": "Theme 1.0: Personal Responsibility",
        "strand_order": 3,
        "strand_title": "1.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "1.3.1 Word Classes: Nouns",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to classify nouns accurately?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify common, proper, concrete, and abstract nouns in texts,\n"
            "b) use different types of nouns correctly in sentences,\n"
            "c) appreciate the role of nouns in clear communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify and categorize nouns from passages on personal responsibility,\n"
            "- complete word puzzles and substitution tables,\n"
            "- construct sentences using varied classes of nouns."
        ),
    },
    {
        "theme": "Theme 1.0: Personal Responsibility",
        "strand_order": 4,
        "strand_title": "1.4 Reading",
        "sub_strand_order": 1,
        "title": "1.4.1 Intensive Reading: Trickster Narratives",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What makes trickster narratives interesting?\n"
            "2. What lessons can we learn from trickster narratives?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify characters and traits in trickster narratives,\n"
            "b) explain moral lessons from trickster stories,\n"
            "c) relate narrative events to real life,\n"
            "d) appreciate oral narratives."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read and narrate trickster narratives,\n"
            "- analyze traits of trickster and dupe characters,\n"
            "- dramatize scenes and discuss moral lessons in relation to real life."
        ),
    },
    {
        "theme": "Theme 1.0: Personal Responsibility",
        "strand_order": 5,
        "strand_title": "1.5 Writing",
        "sub_strand_order": 1,
        "title": "1.5.1 Handwriting: Legibility and Neatness",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is neat and legible handwriting important?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) describe features of legible and neat handwriting,\n"
            "b) write texts legibly and neatly,\n"
            "c) value good handwriting in written communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- examine samples of legible handwriting noting letter formation, spacing, and alignment,\n"
            "- copy and compose short paragraphs neatly,\n"
            "- peer-review handwriting samples for legibility and neatness."
        ),
    },

    # =========================================================================
    # THEME 2.0: SCIENCE AND HEALTH EDUCATION
    # =========================================================================
    {
        "theme": "Theme 2.0: Science and Health Education",
        "strand_order": 1,
        "strand_title": "2.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "2.1.1 Oral Presentations: Oral Narratives",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can one make an oral narrative presentation captivating?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify features of oral narrative performance,\n"
            "b) apply verbal and non-verbal cues when performing oral narratives,\n"
            "c) appreciate oral storytelling techniques."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- watch or listen to recorded oral narratives,\n"
            "- practice voice modulation, gestures, facial expressions, and audience engagement,\n"
            "- perform oral narratives in class."
        ),
    },
    {
        "theme": "Theme 2.0: Science and Health Education",
        "strand_order": 2,
        "strand_title": "2.2 Reading",
        "sub_strand_order": 1,
        "title": "2.2.1 Intensive Reading: Simple Poems",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How do poems differ from prose texts?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify structural features of simple poems (stanzas, lines, rhyme),\n"
            "b) explain messages in poems,\n"
            "c) recite poems expressively,\n"
            "d) appreciate poetry."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read and recite poems on science and health,\n"
            "- identify stanzas, rhyming words, and main ideas,\n"
            "- discuss themes and messages in groups."
        ),
    },
    {
        "theme": "Theme 2.0: Science and Health Education",
        "strand_order": 3,
        "strand_title": "2.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "2.3.1 Word Classes: Nouns (Count, Non-count, Singular and Plural)",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why do some nouns change form in the plural while others do not?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) distinguish between count and non-count nouns,\n"
            "b) form singular and plural nouns correctly,\n"
            "c) use singular and plural nouns accurately in sentences."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- classify count and non-count nouns from health passages,\n"
            "- practice regular and irregular plural transformations,\n"
            "- complete gap-fill exercises and construct sentences."
        ),
    },
    {
        "theme": "Theme 2.0: Science and Health Education",
        "strand_order": 4,
        "strand_title": "2.4 Reading",
        "sub_strand_order": 1,
        "title": "2.4.1 Intensive Reading: Class Reader",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What makes a storybook enjoyable to read?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the setting and plot elements in a class reader,\n"
            "b) explain events in read sections,\n"
            "c) appreciate reading class readers."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read chapters of a class reader aloud and silently,\n"
            "- discuss time and place setting,\n"
            "- summarize key events and share personal reflections."
        ),
    },
    {
        "theme": "Theme 2.0: Science and Health Education",
        "strand_order": 5,
        "strand_title": "2.5 Writing",
        "sub_strand_order": 1,
        "title": "2.5.1 Mechanics of Writing: Punctuation Marks",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How do punctuation marks affect the meaning of a sentence?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify full stops, exclamation marks, and question marks in texts,\n"
            "b) punctuate sentences accurately,\n"
            "c) appreciate the role of punctuation in clarity."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- spot punctuation marks in passages,\n"
            "- punctuate unpunctuated texts,\n"
            "- compose and peer-edit short paragraphs using target punctuation marks."
        ),
    },

    # =========================================================================
    # THEME 3.0: HYGIENE
    # =========================================================================
    {
        "theme": "Theme 3.0: Hygiene",
        "strand_order": 1,
        "strand_title": "3.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "3.1.1 Listening for Information and the Main Idea",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can you identify the main idea in a spoken text?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the main idea and specific information from listening texts,\n"
            "b) summarize key points from oral texts,\n"
            "c) value attentive listening."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to audio recordings or talks on hygiene,\n"
            "- note main ideas and supporting facts,\n"
            "- answer oral comprehension questions and share summaries."
        ),
    },
    {
        "theme": "Theme 3.0: Hygiene",
        "strand_order": 2,
        "strand_title": "3.2 Reading",
        "sub_strand_order": 1,
        "title": "3.2.1 Reading for Information and Meaning",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can we determine the meaning of unfamiliar words while reading?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) read hygiene-related passages for specific information,\n"
            "b) infer meanings of unfamiliar words from context,\n"
            "c) answer comprehension questions accurately."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- scan texts for specific facts,\n"
            "- use contextual clues and dictionaries to define new words,\n"
            "- complete comprehension exercises and vocabulary charts."
        ),
    },
    {
        "theme": "Theme 3.0: Hygiene",
        "strand_order": 3,
        "strand_title": "3.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "3.3.1 Verbs and Tense (Regular and Irregular Verbs)",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How do regular and irregular verbs differ in forming the past tense?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify regular and irregular verbs in texts,\n"
            "b) form past tense forms accurately,\n"
            "c) use regular and irregular verbs correctly in sentences."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- sort verbs from passages into regular and irregular lists,\n"
            "- build verb tense charts,\n"
            "- construct sentences and play verb-form matching games."
        ),
    },
    {
        "theme": "Theme 3.0: Hygiene",
        "strand_order": 4,
        "strand_title": "3.4 Reading",
        "sub_strand_order": 1,
        "title": "3.4.1 Intensive Reading: Poetry",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why do poets repeat certain words or lines in a poem?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify structure and repetition in poems,\n"
            "b) explain messages conveyed in poems,\n"
            "c) perform poems with appropriate rhythm and expression."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read and recite poems on hygiene,\n"
            "- analyze stanza structure and poetic devices,\n"
            "- compose and perform short group poems."
        ),
    },
    {
        "theme": "Theme 3.0: Hygiene",
        "strand_order": 5,
        "strand_title": "3.5 Writing",
        "sub_strand_order": 1,
        "title": "3.5.1 Writing Narrative Paragraphs",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What are the key parts of a well-structured paragraph?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify topic, supporting, and concluding sentences in a paragraph,\n"
            "b) write coherent narrative paragraphs,\n"
            "c) value organized paragraph writing."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- analyze model paragraphs to identify topic and supporting sentences,\n"
            "- plan ideas using mind maps,\n"
            "- draft and peer-review narrative paragraphs on hygiene."
        ),
    },

    # =========================================================================
    # THEME 4.0: LEADERSHIP
    # =========================================================================
    {
        "theme": "Theme 4.0: Leadership",
        "strand_order": 1,
        "strand_title": "4.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "4.1.1 Selective Listening",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to listen selectively for specific information?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) distinguish relevant from irrelevant details in a listening text,\n"
            "b) extract specific information from oral presentations,\n"
            "c) value focused listening."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to speeches or broadcasts on leadership to pick out targeted details,\n"
            "- complete listening grids and discuss key takeaways with peers."
        ),
    },
    {
        "theme": "Theme 4.0: Leadership",
        "strand_order": 2,
        "strand_title": "4.2 Reading",
        "sub_strand_order": 1,
        "title": "4.2.1 Intensive Reading",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How do reading strategies help us understand a text better?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) apply reading strategies (skimming, scanning, prediction) to comprehension passages,\n"
            "b) answer direct and inferential questions,\n"
            "c) appreciate intensive reading."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- preview titles and headings to predict content,\n"
            "- skim for main ideas and scan for facts in leadership passages,\n"
            "- answer comprehension questions."
        ),
    },
    {
        "theme": "Theme 4.0: Leadership",
        "strand_order": 3,
        "strand_title": "4.3 Grammar",
        "sub_strand_order": 1,
        "title": "4.3.1 Verbs and Tense",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it necessary to indicate when an activity takes place?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify verbs in the simple present and simple past tense in a text,\n"
            "b) write sentences using the simple present tense,\n"
            "c) write sentences using the simple past tense,\n"
            "d) advocate appropriate use of tense in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- underline verbs in simple present and simple past tense in a text,\n"
            "- reflect on the formation of simple present and simple past tense forms of verbs,\n"
            "- construct and share sentences on issues including leadership using verbs in the appropriate tense,\n"
            "- type constructed sentences using a digital device,\n"
            "- search online or offline for verbs in simple present and simple past tense from varied texts,\n"
            "- complete sentences using the correct tense of given verbs,\n"
            "- create and display charts showing words in simple present and past tense,\n"
            "- play language games using present and past tense verbs."
        ),
    },
    {
        "theme": "Theme 4.0: Leadership",
        "strand_order": 4,
        "strand_title": "4.4 Reading",
        "sub_strand_order": 1,
        "title": "4.4.1 Intensive Reading: Class Readers",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What would you consider when selecting a storybook to read?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the main characters in a text,\n"
            "b) explain how the characters make the story flow,\n"
            "c) make predictions based on the title and the sections read,\n"
            "d) appreciate the role of characters in the class reader."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read a section of a class reader and identify the main characters,\n"
            "- discuss predictions made from the title and sections read,\n"
            "- participate in a reader's theatre and read portions of the class reader,\n"
            "- outline things done by each character studied in the section,\n"
            "- discuss how characters make the story flow,\n"
            "- write a summary about how the main characters make the story flow."
        ),
    },
    {
        "theme": "Theme 4.0: Leadership",
        "strand_order": 5,
        "strand_title": "4.5 Writing",
        "sub_strand_order": 1,
        "title": "4.5.1 Paragraphing: Using examples and incidents",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can you organise your ideas logically?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) outline examples and incidents to include in a paragraph,\n"
            "b) create a well-developed paragraph using examples and incidents,\n"
            "c) appreciate the importance of well-written paragraphs in writing."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- share ideas on examples and incidents to include in a paragraph,\n"
            "- collaborate with peers to develop a paragraph on leadership using ideas from earlier discussion,\n"
            "- present paragraphs in class for peer review,\n"
            "- use mind maps to generate examples and incidents for sample paragraphs,\n"
            "- compose a paragraph based on suggested examples and incidents."
        ),
    },

    # =========================================================================
    # THEME 5.0: FAMILY
    # =========================================================================
    {
        "theme": "Theme 5.0: Family",
        "strand_order": 1,
        "strand_title": "5.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "5.1.1 Pronunciation: Sounds and Word Stress",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to articulate sounds correctly?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the consonant and vowel sounds in words,\n"
            "b) articulate consonants and vowel sounds for oral fluency,\n"
            "c) distinguish the meaning of words on the basis of stress,\n"
            "d) advocate the role of correct pronunciation in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- pronounce consonant sounds /p/, /b/, /k/ and /g/ from a text,\n"
            "- practise saying short /i/ and long /i:/ sounds in pairs,\n"
            "- watch and listen to an audio-visual recording featuring selected consonants and vowel sounds,\n"
            "- make a recording with peers featuring learned sounds,\n"
            "- practise saying words with /p/ as in pin, /b/ as in bean, /k/ as in kin, /g/ as in goat, /i/ as in bin, and /i:/ as in seen correctly,\n"
            "- distinguish word meaning based on stress (e.g., project [verb], project [noun])."
        ),
    },
    {
        "theme": "Theme 5.0: Family",
        "strand_order": 2,
        "strand_title": "5.2 Reading",
        "sub_strand_order": 1,
        "title": "5.2.1 Synonyms and Antonyms",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why do we use antonyms and synonyms?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify synonyms and antonyms of words from written texts,\n"
            "b) spell synonyms and antonyms correctly for writing fluency,\n"
            "c) use synonyms and antonyms in sentences,\n"
            "d) appreciate the importance of correct use of words in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- use reference materials such as an encyclopaedia and dictionary to locate synonyms and antonyms,\n"
            "- check meaning and pronunciation of synonyms and antonyms in a dictionary,\n"
            "- search for synonyms and antonyms from print and digital texts,\n"
            "- create a crossword puzzle using synonyms and antonyms and share it online,\n"
            "- use synonyms and antonyms in sentences,\n"
            "- match words with antonyms from a list,\n"
            "- practise pronouncing synonyms and antonyms in pairs,\n"
            "- design and display a chart with correctly spelled synonyms and antonyms."
        ),
    },
    {
        "theme": "Theme 5.0: Family",
        "strand_order": 3,
        "strand_title": "5.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "5.3.1 Comparative and Superlative Adjectives",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to make comparisons in life?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify comparative and superlative adjectives in texts,\n"
            "b) use comparative and superlative adjectives in communication,\n"
            "c) acknowledge the value of comparative and superlative forms of adjectives in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify comparative and superlative adjectives from texts in pairs,\n"
            "- search online or offline for examples of comparative and superlative adjectives,\n"
            "- construct sentences using comparative and superlative adjectives,\n"
            "- play language games featuring adjectives,\n"
            "- use a substitution table to complete sentences featuring comparative and superlative adjectives,\n"
            "- use flashcards to categorise comparative and superlative adjectives,\n"
            "- work with peers to compare items in the environment using comparative and superlative adjectives."
        ),
    },
    {
        "theme": "Theme 5.0: Family",
        "strand_order": 4,
        "strand_title": "5.4 Reading",
        "sub_strand_order": 1,
        "title": "5.4.1 Intensive Reading: Oral Narratives",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to learn about heroes in society?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify heroic characters in legends,\n"
            "b) explain the moral lessons in legends,\n"
            "c) discuss why legends are important in various communities,\n"
            "d) relate the characters in the legends to real life."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- predict actions of characters in legends,\n"
            "- read a heroic narrative (legends) aloud in turns,\n"
            "- identify characters in legends and discuss heroic acts,\n"
            "- relate legends to their actions and identify moral lessons,\n"
            "- reflect on impact of actions on society and use a mind map to show community benefits,\n"
            "- research community needs addressed through reading legend narratives and collaborate to develop legend narratives."
        ),
    },
    {
        "theme": "Theme 5.0: Family",
        "strand_order": 5,
        "strand_title": "5.5 Writing",
        "sub_strand_order": 1,
        "title": "5.5.1 Functional Writing: Friendly Letters",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why do we write friendly letters?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the parts of a friendly letter,\n"
            "b) compose a friendly letter using the correct format,\n"
            "c) appreciate the role of friendly letters in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read sample friendly letters and identify/underline their parts,\n"
            "- create a friendly letter individually and exchange with a peer for feedback,\n"
            "- incorporate peer feedback, type on a digital device or display on a chart for class feedback."
        ),
    },

    # =========================================================================
    # THEME 6.0: DRUG AND SUBSTANCE ABUSE
    # =========================================================================
    {
        "theme": "Theme 6.0: Drug and Substance Abuse",
        "strand_order": 1,
        "strand_title": "6.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "6.1.1 Conversation Skills",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. How can you ensure that you do not dominate in a conversation?\n"
            "2. How can drug and substance abuse contribute to road crashes?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify verbal and non-verbal forms of polite interruptions,\n"
            "b) apply turn-taking skills in different speaking contexts,\n"
            "c) use verbal and non-verbal cues to interrupt a conversation politely,\n"
            "d) acknowledge the importance of politeness in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- watch a live or recorded dialogue depicting turn-taking skills and interrupting politely,\n"
            "- practise interrupting politely and turn taking in pairs and with peers,\n"
            "- watch short videos or listen to a radio talk show and pick out polite words/expressions,\n"
            "- post polite expressions on sticky notes/flashcards and create posters on drug abuse and road safety."
        ),
    },
    {
        "theme": "Theme 6.0: Drug and Substance Abuse",
        "strand_order": 2,
        "strand_title": "6.2 Reading",
        "sub_strand_order": 1,
        "title": "6.2.1 Reading: Fluency",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to read fluently?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify instances of expressive reading from a print or digital text,\n"
            "b) read a text at the right speed, accurately and with expression,\n"
            "c) appreciate the importance of reading fluency in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- view video clips of well-read scripts or news clips and comment on speed, accuracy, and expression,\n"
            "- brainstorm effective reading ways and qualities of a good reader,\n"
            "- read texts aloud with expression, accuracy, and appropriate speed; peer-review, do readers' theatre, choral verse, and timed reading."
        ),
    },
    {
        "theme": "Theme 6.0: Drug and Substance Abuse",
        "strand_order": 3,
        "strand_title": "6.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "6.3.1 Word Classes: Adverbs",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to describe where, when and how events happen?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify adverbs of time, place, and manner in texts,\n"
            "b) use adverbs of time, place, and manner in different contexts,\n"
            "c) acknowledge the value of adverbs of manner, time, and place in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read print or non-print texts on drug and substance abuse in pairs and identify adverbs of time, place, and manner,\n"
            "- categorise adverbs from word lists or flashcards and construct sentences,\n"
            "- use adverbs in a role play, hot seating, simulation, story, or dialogue (and record if possible)."
        ),
    },
    {
        "theme": "Theme 6.0: Drug and Substance Abuse",
        "strand_order": 4,
        "strand_title": "6.4 Reading",
        "sub_strand_order": 1,
        "title": "6.4.1 Oral literature: Songs",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How are songs similar to poems?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify repeated words and phrases in lullabies,\n"
            "b) use appropriate techniques when performing lullabies,\n"
            "c) pick out key messages communicated in lullabies,\n"
            "d) appreciate the importance of lullabies in real life."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to audio or view videos of lullabies and identify repetition and characters,\n"
            "- perform and record a lullaby, pick out key messages, and discuss functions of lullabies,\n"
            "- compose, sing, and record lullabies from the immediate environment in class."
        ),
    },
    {
        "theme": "Theme 6.0: Drug and Substance Abuse",
        "strand_order": 5,
        "strand_title": "6.5 Writing",
        "sub_strand_order": 1,
        "title": "6.5.1 Commonly Misspelt Words",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can we improve our spelling?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) recognise commonly misspelt words in texts,\n"
            "b) use commonly misspelt words correctly in written texts,\n"
            "c) value the relationship between accurate spelling and effective written communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify words difficult to spell correctly and search textbooks/online sources for commonly misspelt words,\n"
            "- correct wrong spellings of irregular plurals (knife-knives, ox-oxen, fox-foxes, child-children, thief-thieves, lady-ladies, monkey-monkeys) and -ing verbs from final -e (love-loving, dine-dining),\n"
            "- explain effects of correct spelling and play spelling games such as crossword puzzles."
        ),
    },

    # =========================================================================
    # THEME 7.0: NATURAL RESOURCES – FORESTS
    # =========================================================================
    {
        "theme": "Theme 7.0: Natural Resources – Forests",
        "strand_order": 1,
        "strand_title": "7.1 Listening and Speaking",
        "sub_strand_order": 2,
        "title": "7.1.2 Listening Comprehension: Listening for Details",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What factors interfere with one's ability to listen well?\n"
            "2. How can you tell that people are listening attentively?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify clues that signal details from a listening text,\n"
            "b) take detailed notes on a listening text,\n"
            "c) acknowledge the importance of listening for details."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify signposts introducing details: addition (first, also, moreover), emphasis (an important note, especially, particularly), comparison (like, similarly, just as), contrast (but, however, on the other hand), illustration (for example, for instance, such as), and cause-and-effect (because, therefore, so that),\n"
            "- note detail types (numbers, figures, points, facts, examples, people, places, behaviour, opinions),\n"
            "- listen to an oral presentation on natural resources (e.g., forests), take notes, role-play, and compare/revise/display notes."
        ),
    },
    {
        "theme": "Theme 7.0: Natural Resources – Forests",
        "strand_order": 2,
        "strand_title": "7.2 Reading",
        "sub_strand_order": 1,
        "title": "7.2.1 Independent Reading: Visuals",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why are pictures and photographs important in written texts?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify types of information conveyed by visuals for comprehension,\n"
            "b) interpret visuals for information,\n"
            "c) appreciate the importance of visual interpretation skills in different texts."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- list visuals such as road signs, photographs, billboards, national flag, and Kenyan currency,\n"
            "- interpret information conveyed (stories, messages, feelings/emotions, relationships, mood),\n"
            "- answer comprehension questions, apply reading strategies, create stories/songs from visuals, and discuss visual literacy."
        ),
    },
    {
        "theme": "Theme 7.0: Natural Resources – Forests",
        "strand_order": 3,
        "strand_title": "7.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "7.3.1 Personal and Possessive Pronouns",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why should we avoid unnecessary repetition?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) distinguish between personal and possessive pronouns in sentences,\n"
            "b) use personal and possessive pronouns in sentences appropriately,\n"
            "c) appreciate the value of proper use of pronouns."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- pick out personal and possessive pronouns from texts on natural resources in pairs,\n"
            "- construct sentences and write a paragraph using personal and possessive pronouns,\n"
            "- complete substitution/completion tables and draw a chart of singular/plural subjective and objective personal pronouns for peer review."
        ),
    },
    {
        "theme": "Theme 7.0: Natural Resources – Forests",
        "strand_order": 4,
        "strand_title": "7.4 Reading",
        "sub_strand_order": 1,
        "title": "7.4.1 Characters in Class Readers",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. How can you tell the difference between a main and a minor character in a story?\n"
            "2. How would you describe the behaviour of your classmates?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify minor characters in a text,\n"
            "b) discuss the relationships between different minor characters in the text,\n"
            "c) appreciate the place of minor characters in the class reader."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read and identify minor characters in a class reader,\n"
            "- search for words and phrases describing character relationships and discuss how they relate,\n"
            "- hot seat minor characters to bring out relationships and link reactions to relationships."
        ),
    },
    {
        "theme": "Theme 7.0: Natural Resources – Forests",
        "strand_order": 5,
        "strand_title": "7.5 Writing",
        "sub_strand_order": 1,
        "title": "7.5.1 Composition: The Writing Process",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How does one write a good composition?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) outline the steps in the writing process,\n"
            "b) write a narrative composition following the writing process,\n"
            "c) acknowledge the role of writing fluency in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- watch a video of learners going through the writing process and read well-written samples,\n"
            "- map out the writing process (prewriting, drafting, editing, revising, publishing) on a mind map,\n"
            "- write a narrative composition on natural resources/saving forests and share digitally for peer review."
        ),
    },

    # =========================================================================
    # THEME 8.0: TRAVEL
    # =========================================================================
    {
        "theme": "Theme 8.0: Travel",
        "strand_order": 1,
        "strand_title": "8.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "8.1.1 Listening Comprehension: Explanatory Narratives",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What are the functions of oral narratives?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the characters from a listening text,\n"
            "b) sequence the events in explanatory narratives,\n"
            "c) explain the moral lessons in an explanatory narrative,\n"
            "d) acknowledge the importance of listening comprehension in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to a recording of an explanatory narrative and retell the story,\n"
            "- dramatise dialogues, role-play storytelling, and sequence events,\n"
            "- identify moral lessons, discuss character behaviour, and create/share an explanatory narrative."
        ),
    },
    {
        "theme": "Theme 8.0: Travel",
        "strand_order": 2,
        "strand_title": "8.2 Reading",
        "sub_strand_order": 1,
        "title": "8.2.1 Intensive Reading",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. How can you identify the message in a poem?\n"
            "2. What can we do to ensure we are safe during travel?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) distinguish main ideas from supporting details from poems,\n"
            "b) use contextual clues to infer the meaning of words and phrases in a text,\n"
            "c) make connections between events in a poem and real life,\n"
            "d) summarise events in a poem,\n"
            "e) answer direct and inferential questions from poems,\n"
            "f) acknowledge the role of intensive reading in lifelong learning."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- visualise and predict events in poems and infer vocabulary from context,\n"
            "- answer direct and inferential questions and summarise poem events,\n"
            "- write a poem on curbing road crashes, create word puzzles, and relate issues to real life."
        ),
    },
    {
        "theme": "Theme 8.0: Travel",
        "strand_order": 3,
        "strand_title": "8.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "8.3.1 Simple Prepositions",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. How do we show the relationship between words?\n"
            "2. How can you tell that a vehicle is safe to use during travel?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify different types of prepositions,\n"
            "b) use prepositions in sentences,\n"
            "c) attest to the importance of well-formed sentences in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify simple prepositions (agent, instrument, and direction) in texts and video clips,\n"
            "- complete substitution tables, match collocating words, and construct sentences on safe PSV features,\n"
            "- create crossword puzzles with simple prepositions and collocations and share online/on charts."
        ),
    },
    {
        "theme": "Theme 8.0: Travel",
        "strand_order": 4,
        "strand_title": "8.4 Reading",
        "sub_strand_order": 1,
        "title": "8.4.1 Intensive Reading: Poetry",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why are human characters important in poetry?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the human characters in a set of poems,\n"
            "b) use adjectives to describe the traits of human characters in a set of poems,\n"
            "c) appreciate the importance of human characters in poetry."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read a poem and identify human characters and their actions/words,\n"
            "- search for adjectives describing character traits and post on sticky notes,\n"
            "- role-play and record a poem and relate human characters to real-life lessons."
        ),
    },
    {
        "theme": "Theme 8.0: Travel",
        "strand_order": 5,
        "strand_title": "8.5 Writing",
        "sub_strand_order": 1,
        "title": "8.5.1 Composition Writing: Self-Assessment",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why is it important to assess writing?\n"
            "2. How can one improve their composition writing skills?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify narrative composition self-assessment steps,\n"
            "b) draft and evaluate narrative introductions, bodies, and conclusions,\n"
            "c) value assessment in improving writing."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- research self- and peer-assessment criteria for narrative compositions,\n"
            "- write a travel/road-safety narrative composition,\n"
            "- evaluate structure, grammar, spelling, and punctuation using a checklist."
        ),
    },

    # =========================================================================
    # THEME 9.0: HEROES AND HEROINES - KENYA
    # =========================================================================
    {
        "theme": "Theme 9.0: Heroes and Heroines - Kenya",
        "strand_order": 1,
        "strand_title": "9.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "9.1.1 Pronunciation: Consonant and Vowel Sounds",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why should you pronounce words correctly?\n"
            "2. Why do people find it difficult to pronounce some words?\n"
            "3. In what ways can one improve own pronunciation?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) articulate /t/, /d/, /l/, /r/ consonants and /ʊ/, /u:/ vowels,\n"
            "b) use word stress to distinguish meaning and word class,\n"
            "c) value accurate oral pronunciation."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to and practise target consonant and vowel sounds via audio/video clips, tongue twisters, and chants/songs,\n"
            "- classify words by stressed syllables and word class."
        ),
    },
    {
        "theme": "Theme 9.0: Heroes and Heroines - Kenya",
        "strand_order": 2,
        "strand_title": "9.2 Reading",
        "sub_strand_order": 1,
        "title": "9.2.1 Grade-appropriate fiction materials",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why is it important to read fictional materials?\n"
            "2. What should you consider when selecting fictional texts for reading?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) select suitable fiction texts using cover, blurb, and title cues,\n"
            "b) read and retell stories for comprehension and enjoyment,\n"
            "c) appreciate the role of fiction."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- preview fiction texts on heroes/heroines and societal themes,\n"
            "- discuss plot and character elements, retell or dramatize scenes, and relate themes to real life."
        ),
    },
    {
        "theme": "Theme 9.0: Heroes and Heroines - Kenya",
        "strand_order": 3,
        "strand_title": "9.3 Grammar In Use",
        "sub_strand_order": 1,
        "title": "9.3.1 Conjunctions",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How are the words and, but and, or used in conversation?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify conjunctions 'and', 'but', and 'or' in texts,\n"
            "b) use them accurately in sentences,\n"
            "c) value proper conjunction use in speech and writing."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- explore usage of 'and', 'but', and 'or' in texts and substitution tables,\n"
            "- construct sentences and write or share short dialogues/stories on Kenyan heroes."
        ),
    },
    {
        "theme": "Theme 9.0: Heroes and Heroines - Kenya",
        "strand_order": 4,
        "strand_title": "9.4 Reading",
        "sub_strand_order": 1,
        "title": "9.4.1 Intensive reading: Class Reader",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What marks the climax of a story?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) explain the sequence of events in a class reader,\n"
            "b) note event order and character roles,\n"
            "c) appreciate reading literary works for insight and enjoyment."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read class reader sections and map event sequences on charts,\n"
            "- outline character actions and story flow, dramatize scenes, and discuss real-life parallels and resolutions."
        ),
    },
    {
        "theme": "Theme 9.0: Heroes and Heroines - Kenya",
        "strand_order": 5,
        "strand_title": "9.5 Writing",
        "sub_strand_order": 1,
        "title": "9.5.1 Creative writing: Narrative compositions",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Which things make a narrative composition memorable?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify features of creative narrative compositions,\n"
            "b) write clear narrative compositions (200-240 words) on varied topics,\n"
            "c) value writing in everyday life."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- examine narrative features (focused title, strong hook/conclusion, character and setting details, dialogue, logical flow, word choice, sentence variety),\n"
            "- read samples, plan chain stories in groups, and write narratives on historical or current topics."
        ),
    },

    # =========================================================================
    # THEME 10.0: MUSIC
    # =========================================================================
    {
        "theme": "Theme 10.0: Music",
        "strand_order": 1,
        "strand_title": "10.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "10.1.1 Oral Presentations: Delivering Speeches",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can one deliver a speech effectively?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify occasions for speeches,\n"
            "b) apply oral presentation techniques including body language,\n"
            "c) value effective speech delivery skills."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- discuss speech occasions and presentation features and review recorded speeches,\n"
            "- rehearse and deliver short speeches (e.g., on the importance of music) and record/discuss performances."
        ),
    },
    {
        "theme": "Theme 10.0: Music",
        "strand_order": 2,
        "strand_title": "10.2 Reading",
        "sub_strand_order": 1,
        "title": "10.2.1 Study Skills: Note Making",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What is the importance of note-making in reading?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify main and supporting points in texts,\n"
            "b) make organized notes from written texts,\n"
            "c) connect note-making with effective reading."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- review note-making format (headings, subheadings, main/supporting points, keywords),\n"
            "- extract key points and keywords from texts including music texts and build mind maps and templates."
        ),
    },
    {
        "theme": "Theme 10.0: Music",
        "strand_order": 3,
        "strand_title": "10.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "10.3.1 Determiners",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How do we indicate that something belongs to somebody?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify articles (a, an, the) and possessives (my, our, your, his, her, their) in texts,\n"
            "b) use them accurately in sentences,\n"
            "c) value proper determiner usage."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- spot and underline articles and possessives in texts, fix article errors, play matching/word games, and write sentences,\n"
            "- compose and record a song on children's rights using target determiners."
        ),
    },
    {
        "theme": "Theme 10.0: Music",
        "strand_order": 4,
        "strand_title": "10.4 Reading",
        "sub_strand_order": 1,
        "title": "10.4.1 Characters and their traits",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What is the relevance of oral narratives in modern society?\n"
            "2. What should one consider when collecting narratives among people of varied socio-cultural backgrounds?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify characters in monster narratives,\n"
            "b) explain character traits,\n"
            "c) connect monster narratives to real life,\n"
            "d) appreciate their value."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- explore monster/ogre narrative features and symbolism,\n"
            "- share narratives from the community, discuss character traits and health/real-life lessons, and dramatize/record scenes."
        ),
    },
    {
        "theme": "Theme 10.0: Music",
        "strand_order": 5,
        "strand_title": "10.5 Writing",
        "sub_strand_order": 1,
        "title": "10.5.1 Functional Writing: Packing and Shopping lists",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What should one consider when grouping items in a packing list?\n"
            "2. Why should a shopping list be prepared?\n"
            "3. What is the importance of a packing list?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify ways of grouping items in packing and shopping lists,\n"
            "b) write packing lists for events,\n"
            "c) prepare contextual shopping lists,\n"
            "d) value list-making in daily life."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- examine sample packing and shopping lists and their parts,\n"
            "- group items logically, complete packing list templates, and price shopping list items against a budget in pairs."
        ),
    },

    # =========================================================================
    # THEME 11.0: PROFESSIONS
    # =========================================================================
    {
        "theme": "Theme 11.0: Professions",
        "strand_order": 1,
        "strand_title": "11.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "11.1.1 Interviews",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why are interviews important?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify reasons for sitting an interview,\n"
            "b) articulate points and respond confidently during oral interviews,\n"
            "c) seek clarification during presentations,\n"
            "d) appreciate the value of interviews for school placement and scholarships."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- review audio/video clips of school placement and scholarship interviews,\n"
            "- discuss why interviews matter,\n"
            "- conduct, role-play, and record mock interviews in pairs or small groups."
        ),
    },
    {
        "theme": "Theme 11.0: Professions",
        "strand_order": 2,
        "strand_title": "11.2 Reading",
        "sub_strand_order": 1,
        "title": "11.2.1 Extensive Reading: Non-Fiction materials",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why should we read non-fiction materials?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify engaging print or digital non-fiction texts,\n"
            "b) read grade-appropriate non-fiction independently,\n"
            "c) recommend informative texts to peers,\n"
            "d) value reading for general understanding."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- source and read varied print/digital non-fiction texts,\n"
            "- infer word meanings, skim for main ideas, scan for specific details, and maintain a reading log."
        ),
    },
    {
        "theme": "Theme 11.0: Professions",
        "strand_order": 3,
        "strand_title": "11.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "11.3.1 Formation of Adjectives",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. How are adjectives formed?\n"
            "2. Why should we use adjectives correctly?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) recognise adjectives in texts,\n"
            "b) construct simple sentences using adjectives formed from nouns and verbs,\n"
            "c) value proper adjective usage."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- explore tutorials and texts to spot adjectives derived from nouns and verbs,\n"
            "- form adjectives, write simple sentences with peers, and play word games like scrabble and code puzzles."
        ),
    },
    {
        "theme": "Theme 11.0: Professions",
        "strand_order": 4,
        "strand_title": "11.4 Reading",
        "sub_strand_order": 1,
        "title": "11.4.1 Intensive reading: Dilemma Narratives",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What are the qualities of a good narrator?\n"
            "2. How can narratives contribute to decision making?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) describe characters and recognise closing formulas in dilemma narratives,\n"
            "b) relate narrative lessons to real-life experiences,\n"
            "c) appreciate dilemma narratives."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read dilemma narratives, examine character traits and closing formulas, chart event sequences,\n"
            "- dramatize scenes, watch adaptations, and connect lessons to real life."
        ),
    },
    {
        "theme": "Theme 11.0: Professions",
        "strand_order": 5,
        "strand_title": "11.5 Writing",
        "sub_strand_order": 1,
        "title": "11.5.1 Spelling antonyms, synonyms, and numbers",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why is it important to tell the synonyms and antonyms of words?\n"
            "2. Why is it important to write numbers in words?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) recognise and accurately write antonyms, synonyms, and numbers in words within texts,\n"
            "b) appreciate their role in effective writing."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- identify antonyms, synonyms, and written numbers in texts,\n"
            "- complete dictation exercises and research/compile antonym and synonym lists for peer assessment."
        ),
    },

    # =========================================================================
    # THEME 12.0: TRADITIONAL FASHION
    # =========================================================================
    {
        "theme": "Theme 12.0: Traditional Fashion",
        "strand_order": 1,
        "strand_title": "12.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "12.1.1 Listening: Views/ Opinions",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why is it important to express one's opinion?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) list ways of expressing views/opinions across contexts,\n"
            "b) use opinion expressions accurately for a given text,\n"
            "c) value expressing views as a lifelong communication skill."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- research opinion expressions and identify opinion phrases in oral narratives,\n"
            "- role-play characters expressing views, discuss feelings toward narrative issues, and chart feeling words."
        ),
    },
    {
        "theme": "Theme 12.0: Traditional Fashion",
        "strand_order": 2,
        "strand_title": "12.2 Reading",
        "sub_strand_order": 1,
        "title": "12.2.1 Intensive Reading-Comprehension",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can we tell the meaning of words and phrases in a text?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify main ideas in a text,\n"
            "b) infer word meanings using contextual clues,\n"
            "c) describe characters, ideas, or events,\n"
            "d) appreciate reading comprehension for lifelong learning."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read passages (including on traditional fashion), spot keywords, infer meanings from context,\n"
            "- share mental images and character/event role-plays, answer questions, and suggest titles."
        ),
    },
    {
        "theme": "Theme 12.0: Traditional Fashion",
        "strand_order": 3,
        "strand_title": "12.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "12.3.1 Phrasal Verbs",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why should we use phrasal verbs correctly?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify phrasal verbs formed from 'put', 'come', and 'give' in texts,\n"
            "b) use them correctly in sentences,\n"
            "c) value phrasal verbs in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- find phrasal verbs with 'put', 'come', and 'give' in texts and record meanings on charts,\n"
            "- complete gap-fills, research additional examples, and construct sentences."
        ),
    },
    {
        "theme": "Theme 12.0: Traditional Fashion",
        "strand_order": 4,
        "strand_title": "12.4 Reading",
        "sub_strand_order": 1,
        "title": "12.4.1 Class Reader: Main Ideas",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why do people read story books?\n"
            "2. What is the importance of reading a short story?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify main ideas in read class reader sections,\n"
            "b) discuss and relate lessons to real life,\n"
            "c) appreciate literature for critical thinking."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read class reader sections aloud in turns, dramatize events, chart main event sequences,\n"
            "- discuss lessons in groups and watch adapted dramatizations."
        ),
    },
    {
        "theme": "Theme 12.0: Traditional Fashion",
        "strand_order": 5,
        "strand_title": "12.5 Writing",
        "sub_strand_order": 1,
        "title": "12.5.1 The Writing Process: Dialogues",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What should we consider before writing a dialogue?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) outline dialogue format,\n"
            "b) apply the writing process to write dialogues,\n"
            "c) value the writing process in building writing skills."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- examine and dramatize sample dialogues, study dialogue format, complete traditional-fashion dialogue exercises,\n"
            "- draft, peer-edit, revise, and publish short dialogues."
        ),
    },

    # =========================================================================
    # THEME 13.0: LAND TRAVEL
    # =========================================================================
    {
        "theme": "Theme 13.0: Land Travel",
        "strand_order": 1,
        "strand_title": "13.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "13.1.1 Listening Comprehension: Extensive Listening",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can we tell the main message in a song?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify key issues in songs on land travel,\n"
            "b) listen attentively to land travel songs,\n"
            "c) use song vocabulary accurately,\n"
            "d) value extensive listening in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to recorded and live songs on local/international land travel,\n"
            "- note key issues on wall charts, infer word meanings from context, answer questions, and sing choral songs."
        ),
    },
    {
        "theme": "Theme 13.0: Land Travel",
        "strand_order": 2,
        "strand_title": "13.2 Reading",
        "sub_strand_order": 1,
        "title": "13.2.1 Intensive Reading: Comprehension Strategies",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What is the importance of reading a passage?\n"
            "2. What makes people write passages?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify and summarise key ideas from passages,\n"
            "b) visualise events and deduce word meanings from context,\n"
            "c) answer factual and inferential questions,\n"
            "d) value comprehension strategies."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- read passages on land travel (safety, road types, road agencies),\n"
            "- discuss views, infer vocabulary, complete oral/written questions, and paraphrase key ideas."
        ),
    },
    {
        "theme": "Theme 13.0: Land Travel",
        "strand_order": 3,
        "strand_title": "13.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "13.3.1 Sentences: Simple Sentences",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What is the role of sentences in a text?\n"
            "2. What constitutes a simple sentence?\n"
            "3. How do you determine what to include in a sentence?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify simple sentences in varied texts,\n"
            "b) construct simple sentences on diverse issues,\n"
            "c) value varied sentence use in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- pick out simple sentences from land-travel poems, stories, and texts,\n"
            "- build simple sentences via chain stories, substitution tables, mind maps, and short dialogues shared online/offline."
        ),
    },
    {
        "theme": "Theme 13.0: Land Travel",
        "strand_order": 4,
        "strand_title": "13.4 Reading",
        "sub_strand_order": 1,
        "title": "13.4.1 Oral Literature: Praise Songs",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why do we sing?\n"
            "2. What are the qualities of a good singer?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify praise song purposes and occasions,\n"
            "b) discuss singer-subject relationships,\n"
            "c) perform local praise songs collaboratively,\n"
            "d) appreciate praise songs."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- listen to recorded or live praise songs,\n"
            "- discuss purpose, relationships, and singer traits,\n"
            "- perform praise songs from the immediate environment in class."
        ),
    },
    {
        "theme": "Theme 13.0: Land Travel",
        "strand_order": 5,
        "strand_title": "13.5 Writing",
        "sub_strand_order": 1,
        "title": "13.5.1 Creative Writing: Narrative Composition",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. What makes a story memorable?\n"
            "2. What is the importance of using idioms in communication?\n"
            "3. How can we respond effectively to a road crash that occurs in our vicinity?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) explain target idioms in context,\n"
            "b) write narrative compositions using those idioms,\n"
            "c) value idioms in creative writing."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- verify meanings of idioms ('biting off more than you can chew', 'own up to something', 'having a lot on your plate', 'call it a day', 'piece of cake', 'hold your tongue') in dictionaries,\n"
            "- practise using them in sentences and write road-crash response narratives incorporating them."
        ),
    },

    # =========================================================================
    # THEME 14.0: SPORTS - OUTDOOR GAMES
    # =========================================================================
    {
        "theme": "Theme 14.0: Sports - Outdoor Games",
        "strand_order": 1,
        "strand_title": "14.1 Listening",
        "sub_strand_order": 1,
        "title": "14.1.1 Consonant Sounds and Intonation",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can one learn to correctly pronounce words?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify and pronounce /v/, /f/, /n/, and /ŋ/ sounds in words and sentences,\n"
            "b) use proper intonation for yes/no and wh-questions,\n"
            "c) value clear pronunciation and intonation."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- practise /v/, /f/, /n/, and /ŋ/ via tongue twisters, outdoor-game recordings, and peer audio/video clips,\n"
            "- model and practise yes/no and wh-question intonation in conversations."
        ),
    },
    {
        "theme": "Theme 14.0: Sports - Outdoor Games",
        "strand_order": 2,
        "strand_title": "14.2 Reading",
        "sub_strand_order": 1,
        "title": "14.2.1 Study Skills: Summarising",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why is it important to summarise information?\n"
            "2. What factors should one consider when summarising an event?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the main ideas in texts,\n"
            "b) write a summary of ideas from varied texts,\n"
            "c) appreciate the importance of summarising information in a given context."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- brainstorm on the steps to follow when writing a summary of a text,\n"
            "- read a print or non-print text on varied issues, including outdoor games, and underline the main ideas,\n"
            "- make notes from the underlined sentences and use them to make a rough draft,\n"
            "- use the rough draft to make a fair copy,\n"
            "- share the summaries through charts for peer review,\n"
            "- collaborate with peers to check and make corrections on the written summarised pieces,\n"
            "- discuss the purpose of making summaries."
        ),
    },
    {
        "theme": "Theme 14.0: Sports - Outdoor Games",
        "strand_order": 3,
        "strand_title": "14.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "14.3.1 Subject-Verb Agreement",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How do we construct sentences?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify sentence subjects and verbs,\n"
            "b) construct sentences with accurate subject-verb agreement,\n"
            "c) affirm the importance of subject-verb agreement."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- spot subjects and verbs in outdoor-game texts and note number and person rules,\n"
            "- label agreement in sentences and write/display outdoor-sports sentences on charts for peer review."
        ),
    },
    {
        "theme": "Theme 14.0: Sports - Outdoor Games",
        "strand_order": 4,
        "strand_title": "14.4 Reading",
        "sub_strand_order": 1,
        "title": "14.4.1 Features of style",
        "suggested_lessons": 2,
        "key_inquiry_questions": "Why do we use stylistic devices in writing?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify dialogue, similes, and metaphors in texts,\n"
            "b) use them in guided contexts,\n"
            "c) value style in literary works."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- find and illustrate dialogue, similes, and metaphors in stories and the class reader,\n"
            "- role-play and record dialogues, write sentences with similes/metaphors, and discuss real-life use."
        ),
    },
    {
        "theme": "Theme 14.0: Sports - Outdoor Games",
        "strand_order": 5,
        "strand_title": "14.5 Writing",
        "sub_strand_order": 1,
        "title": "14.5.1 Descriptive Writing (200 – 240 words)",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What do you consider when describing something?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify features of a person, a thing, or a place that can be described,\n"
            "b) write a descriptive composition on a given subject,\n"
            "c) underscore the importance of creative writing in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- collaborate with peers to view videos or pictures of people, things or places and list the features of each that can be described in an essay,\n"
            "- search online and offline for words and expressions that can be used to describe different features like weather, emotions, events, and characters,\n"
            "- explain the difference between descriptive writing and other forms of writing,\n"
            "- read samples of descriptive essays and classify the features that are described and the expressions used in a graphic form for sharing,\n"
            "- create a descriptive composition of between 200 to 240 words on an interesting topic like outdoor sports and display it in a gallery for peer review and revision."
        ),
    },

    # =========================================================================
    # THEME 15.0: TOURIST ATTRACTION SITES - KENYA
    # =========================================================================
    {
        "theme": "Theme 15.0: Tourist Attraction Sites - Kenya",
        "strand_order": 1,
        "strand_title": "15.1 Listening and Speaking",
        "sub_strand_order": 1,
        "title": "15.1.1 Oral Reports",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can you make an oral report presentation interesting?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) outline the organisation of an oral report of events within the classroom,\n"
            "b) present an oral report on events that occur within the classroom,\n"
            "c) enjoy delivering and listening to oral reports in various contexts."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- brainstorm the content and organisation of an oral report e.g. introduction, body, and conclusion,\n"
            "- search online and offline in pairs, the steps for conducting an oral report e.g. research, compile (write), rehearse, and report (present/deliver),\n"
            "- role-play methods of delivering oral reports such as clear pronunciation, voice projection, tonal variation, use of non-verbal cues, and use of visuals,\n"
            "- use flashcards to prepare speaking notes for the reports,\n"
            "- simulate an oral report preparation and delivery procedure and video or audio record themselves,\n"
            "- watch or listen to the recorded reports and evaluate them in terms of strengths and weaknesses."
        ),
    },
    {
        "theme": "Theme 15.0: Tourist Attraction Sites - Kenya",
        "strand_order": 2,
        "strand_title": "15.2 Reading",
        "sub_strand_order": 1,
        "title": "15.2.1 Reading Fluency",
        "suggested_lessons": 2,
        "key_inquiry_questions": "How can you improve your reading fluency?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) recognise the use of fluency strategies in the reading process,\n"
            "b) apply fluency strategies while reading,\n"
            "c) appreciate the role of reading fluency in communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- watch and listen to videos of students reading fluently and discuss what makes them good readers,\n"
            "- search online and offline for different reading fluency strategies such as previewing and predicting, skimming, scanning, and ignoring unknown words and share with peers,\n"
            "- watch or listen to sample reading clips and simulate the model reading as they apply reading strategies,\n"
            "- practise, with peers, timed reading, accurate reading, and reading with expression on issues like tourist attraction sites in Kenya,\n"
            "- assess peers' reading based on the aspects of fluency – accuracy, speed, reading,\n"
            "- record sample readers in class and save the recordings on a digital device."
        ),
    },
    {
        "theme": "Theme 15.0: Tourist Attraction Sites - Kenya",
        "strand_order": 3,
        "strand_title": "15.3 Grammar in Use",
        "sub_strand_order": 1,
        "title": "15.3.1 Affirmative and Negative Sentences",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. When do we use affirmative statements?\n"
            "2. When do we use negative statements?\n"
            "3. Why is it important to use the right sentence when saying something?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) differentiate between affirmative and negative sentences in spoken and written contexts,\n"
            "b) construct affirmative and negative sentences in varied contexts,\n"
            "c) acknowledge the expressive role of sentences in effective communication."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- search online and offline for the differences between affirmative and negative sentences and share them with peers,\n"
            "- role-play a dialogue with affirmative and negative sentences and record themselves,\n"
            "- watch/listen to a conversation on issues like tourist sites in Kenya and pick out the affirmative and negative sentences,\n"
            "- sort jumbled up sentences into affirmative and negative sentences,\n"
            "- construct affirmative and negative sentences,\n"
            "- share sentences made in the form of charts for peer review."
        ),
    },
    {
        "theme": "Theme 15.0: Tourist Attraction Sites - Kenya",
        "strand_order": 4,
        "strand_title": "15.4 Reading",
        "sub_strand_order": 1,
        "title": "15.4.1 Poetry",
        "suggested_lessons": 2,
        "key_inquiry_questions": (
            "1. Why would you use a poem instead of a story to pass information?\n"
            "2. What makes a poem interesting to read?\n"
            "3. What kind of ideas can one convey using a poem?"
        ),
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) identify the subject matter of a poem,\n"
            "b) analyse ideas in the poem,\n"
            "c) reiterate the role of poetry in passing information."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- collaborate with peers to recite poems for enjoyment and outline the subject matter,\n"
            "- search online and offline for ways of determining ideas in a poem, such as studying the title, the persona, the events, and the choice of words,\n"
            "- discuss how the use of repetition and other styles can help bring out the ideas in the poem,\n"
            "- collaborate with peers to pick a poem and identify the ideas brought out and share their findings with peers through charts or graphic organisers for review,\n"
            "- dramatise a poem displaying ideas generated from it using placards and record their performances."
        ),
    },
    {
        "theme": "Theme 15.0: Tourist Attraction Sites - Kenya",
        "strand_order": 5,
        "strand_title": "15.5 Writing",
        "sub_strand_order": 1,
        "title": "15.5.1 Functional Writing: Notices and Posters",
        "suggested_lessons": 2,
        "key_inquiry_questions": "What kind of messages do posters convey?",
        "learning_outcomes": (
            "By the end of the Sub Strand, the learner should be able to:\n"
            "a) outline the format of presenting notices and posters,\n"
            "b) design notices and posters on current issues,\n"
            "c) acknowledge the role of notices and posters in disseminating information."
        ),
        "suggested_activities": (
            "The learner is guided to:\n"
            "- collect posters and notices online or offline on tourist attraction sites in Kenya and display them in class,\n"
            "- brainstorm the format for presenting notices and posters,\n"
            "- study samples of notices and posters presented in class and label features of format,\n"
            "- differentiate between a poster and a notice in writing,\n"
            "- discuss and select issue(s) that can be addressed by notices and posters including matters relating to tourist attraction sites in Kenya,\n"
            "- design a notice and a poster on the selected issue using the model format and display for peer review,\n"
            "- keep the revised notice and poster in their portfolio."
        ),
    },
]


def _to_text(value):
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return "\n".join(str(v) for v in value)
    return str(value)


def _extract_theme_number(theme_str):
    match = re.search(r"theme\s*(\d+)", str(theme_str or ""), flags=re.I)
    return int(match.group(1)) if match else 0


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
                if not isinstance(rel, models.ManyToOneRel):
                    continue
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


def seed_grade_7_english(
    subject_model,
    grade_model,
    strand_model,
    sub_strand_model,
    subject_name="English",
    grade_name="Grade 7",
    clear_existing=False,
):
    with transaction.atomic():
        area = _merge_or_get_area(subject_model, subject_name, grade_name)

        if clear_existing:
            strand_model.objects.filter(area=area).delete()
        else:
            valid_strand_titles = {
                item["strand_title"] for item in ENGLISH_GRADE_7_CURRICULUM
            }
            strand_model.objects.filter(area=area).exclude(
                title__in=valid_strand_titles
            ).delete()

        created_strands = 0
        created_sub_strands = 0
        updated_sub_strands = 0
        strand_order_map = {}

        for item in ENGLISH_GRADE_7_CURRICULUM:
            s_title = item["strand_title"]
            theme_num = _extract_theme_number(item.get("theme", ""))
            raw_strand_order = int(item.get("strand_order") or 0)
            computed_order = (
                (theme_num * 100 + raw_strand_order)
                if theme_num and raw_strand_order
                else (raw_strand_order or (len(strand_order_map) + 1))
            )

            if s_title not in strand_order_map:
                strand_order_map[s_title] = computed_order
            else:
                strand_order_map[s_title] = min(
                    strand_order_map[s_title], computed_order
                )

            strand, s_created = strand_model.objects.update_or_create(
                area=area,
                title=s_title,
                defaults={
                    "order": strand_order_map[s_title],
                },
            )
            if s_created:
                created_strands += 1

            _, ss_created = sub_strand_model.objects.update_or_create(
                strand=strand,
                title=item["title"],
                defaults={
                    "order": item["sub_strand_order"],
                    "suggested_lessons": item["suggested_lessons"],
                    "key_inquiry_questions": _to_text(item["key_inquiry_questions"]),
                    "learning_outcomes": _to_text(item["learning_outcomes"]),
                    "suggested_activities": _to_text(item["suggested_activities"]),
                },
            )
            if ss_created:
                created_sub_strands += 1
            else:
                updated_sub_strands += 1

    return {
        "total_entries": len(ENGLISH_GRADE_7_CURRICULUM),
        "created_strands": created_strands,
        "created_sub_strands": created_sub_strands,
        "updated_sub_strands": updated_sub_strands,
    }