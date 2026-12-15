"""A2 modules 5-7."""

from __future__ import annotations

from seed_content.base import lesson, module

A2_PART2_MODULES = [
    module(
        "A2",
        5,
        "A2 Vocabulary",
        "Thematic vocabulary for education, work, travel, health, housing and technology.",
        "Topic vocabulary in context",
        [
            lesson(
                "a2-m5-education",
                "Education and learning",
                "vocabulary",
                "Talk about courses, exams and learning goals.",
                "تعلیم اور سیکھنے سے متعلق الفاظ",
                [
                    "Name types of schools and courses.",
                    "Talk about exams and certificates.",
                    "Describe your learning goals.",
                ],
                "Education vocabulary appears in everyday life and in exams. Learn words in phrases: einen Kurs besuchen, eine Prüfung machen, das Zertifikat bekommen.",
                "einen Kurs besuchen · eine Prüfung machen",
                [
                    ("Places", "die Schule, die Universität, die Volkshochschule, der Kurs, der Unterricht."),
                    ("People", "der Lehrer, die Lehrerin, der Student, die Studentin, der Teilnehmer."),
                    ("Actions", "lernen, üben, wiederholen, bestehen, durchfallen, sich anmelden."),
                ],
                [
                    ("Ich besuche einen Deutschkurs an der Volkshochschule.", "I attend a German course at the adult education centre.", "میں ایڈلٹ ایجوکیشن سینٹر میں جرمن کورس کر رہا ہوں۔"),
                    ("Die Prüfung war schwieriger als erwartet.", "The exam was harder than expected.", "امتحان توقع سے مشکل تھا۔"),
                    ("Ich möchte das A2-Zertifikat bekommen.", "I would like to get the A2 certificate.", "میں A2 سرٹیفکیٹ حاصل کرنا چاہتا ہوں۔"),
                ],
                [
                    ("Ich mache einen Kurs.", "Ich besuche einen Kurs.", "Courses are 'besucht', exams are 'gemacht'.", "کورس 'besuchen' سے اور امتحان 'machen' سے ہوتا ہے۔"),
                ],
                [
                    ("multiple_choice", "Which word means 'exam'?", "die Prüfung", "Prüfung = exam."),
                    ("fill_blank", "Ich möchte mich für den Kurs ___. (register)", "anmelden", "sich anmelden = to register."),
                    ("short_answer", "Say: I passed the exam.", "Ich habe die Prüfung bestanden.", "bestehen → bestanden."),
                ],
            ),
            lesson(
                "a2-m5-work",
                "Work and careers",
                "vocabulary",
                "Describe jobs, working hours and simple career plans.",
                "کام اور پیشے",
                [
                    "Name common jobs and workplaces.",
                    "Talk about working hours and conditions.",
                    "Describe a job application.",
                ],
                "Work vocabulary is useful for the workplace and for exam role-plays. Learn the difference between 'die Arbeit' (work), 'der Beruf' (profession) and 'die Stelle' (position).",
                "Ich arbeite als … · Ich suche eine Stelle als …",
                [
                    ("Jobs", "der Arzt / die Ärztin, der Verkäufer, der Ingenieur, der Kellner, die Sekretärin, der Lehrer."),
                    ("Conditions", "die Arbeitszeit, der Vertrag, das Gehalt, die Kollegen, der Chef, die Chefin."),
                    ("Applications", "sich bewerben um, der Lebenslauf, das Bewerbungsschreiben, das Vorstellungsgespräch."),
                ],
                [
                    ("Ich arbeite als Krankenpfleger in einem Krankenhaus.", "I work as a nurse in a hospital.", "میں ہسپتال میں نرس کے طور پر کام کرتا ہوں۔"),
                    ("Die Arbeitszeit ist von acht bis sechzehn Uhr.", "Working hours are from eight to four.", "کام کا وقت آٹھ سے چار بجے تک ہے۔"),
                    ("Ich möchte mich um diese Stelle bewerben.", "I would like to apply for this position.", "میں اس آسامی کے لیے درخواست دینا چاہتا ہوں۔"),
                ],
                [
                    ("Ich bewerbe diese Stelle.", "Ich bewerbe mich um diese Stelle.", "sich bewerben um = to apply for.", "درخواست دینے کے لیے 'sich bewerben um' آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "What is 'das Gehalt'?", "salary", "Gehalt = salary."),
                    ("fill_blank", "Ich arbeite ___ Verkäufer.", "als", "arbeiten als + profession."),
                    ("short_answer", "Say: I am looking for a part-time job.", "Ich suche eine Teilzeitstelle.", "Teilzeit = part-time."),
                ],
            ),
            lesson(
                "a2-m5-travel",
                "Travel and holidays",
                "vocabulary",
                "Book accommodation, describe trips and deal with travel problems.",
                "سفر اور چھٹیاں",
                [
                    "Name accommodation and transport.",
                    "Talk about a trip in the past.",
                    "Report a simple travel problem.",
                ],
                "Travel vocabulary combines transport, accommodation and past narration. Use the Perfekt to report what happened: 'Ich habe den Zug verpasst'.",
                "Ich habe … gebucht / verpasst / besucht",
                [
                    ("Transport", "der Zug, der Bus, das Flugzeug, der Bahnhof, der Flughafen, die Fahrkarte, der Anschluss."),
                    ("Accommodation", "das Hotel, die Pension, die Ferienwohnung, das Zimmer, die Rezeption, die Buchung."),
                    ("Problems", "Ich habe den Zug verpasst. Mein Koffer ist nicht angekommen. Das Hotel war voll."),
                ],
                [
                    ("Wir haben eine Ferienwohnung in Italien gebucht.", "We booked a holiday flat in Italy.", "ہم نے اٹلی میں چھٹیوں کا اپارٹمنٹ بک کیا۔"),
                    ("Der Zug hatte zwanzig Minuten Verspätung.", "The train was twenty minutes late.", "ٹرین بیس منٹ تاخیر سے تھی۔"),
                    ("Ich habe meinen Koffer am Flughafen verloren.", "I lost my suitcase at the airport.", "میں نے اپنا سوٹ کیس ہوائی اڈے پر کھو دیا۔"),
                ],
                [
                    ("Ich habe den Zug verpasst gehabt.", "Ich habe den Zug verpasst.", "The Perfekt needs only one helping verb.", "Perfekt میں ایک ہی معاون فعل آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "What is 'die Verspätung'?", "delay", "Verspätung = delay."),
                    ("fill_blank", "Ich möchte ein Zimmer ___. (book)", "buchen", "buchen = to book."),
                    ("short_answer", "Say: I missed the bus.", "Ich habe den Bus verpasst.", "verpassen → verpasst."),
                ],
            ),
            lesson(
                "a2-m5-health",
                "Health, housing and technology",
                "vocabulary",
                "Handle health appointments, describe your home and use everyday technology words.",
                "صحت، رہائش اور ٹیکنالوجی",
                [
                    "Describe symptoms and make a doctor's appointment.",
                    "Describe rooms, rent and housing problems.",
                    "Use common technology and internet words.",
                ],
                "These three areas appear together in A2 exams. Learn useful chunks: 'Ich habe Kopfschmerzen', 'Die Miete ist hoch', 'Das Internet funktioniert nicht'.",
                "Ich habe …schmerzen · Die Miete ist … · … funktioniert nicht",
                [
                    ("Health", "die Kopfschmerzen, das Fieber, der Husten, die Erkältung, die Tablette, das Rezept, der Termin."),
                    ("Housing", "die Miete, die Nebenkosten, der Vermieter, die Wohnung, der Balkon, die Heizung, der Umzug."),
                    ("Technology", "das Handy, der Laptop, das WLAN, das Passwort, der Bildschirm, die App, funktionieren."),
                ],
                [
                    ("Ich habe seit gestern Kopfschmerzen.", "I have had a headache since yesterday.", "مجھے کل سے سر درد ہے۔"),
                    ("Die Miete ist zu hoch für mich.", "The rent is too high for me.", "میرے لیے کرایہ بہت زیادہ ہے۔"),
                    ("Das WLAN funktioniert nicht. Kannst du mir helfen?", "The Wi-Fi is not working. Can you help me?", "وائی فائی کام نہیں کر رہا۔ کیا آپ مدد کر سکتے ہیں؟"),
                ],
                [
                    ("Ich habe Kopfschmerz.", "Ich habe Kopfschmerzen.", "Use the plural for this common symptom.", "عام طور پر Kopfschmerzen جمع میں آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "Which word means 'rent'?", "die Miete", "Miete = rent."),
                    ("fill_blank", "Die Heizung ___ nicht. (work)", "funktioniert", "funktionieren = to work/function."),
                    ("short_answer", "Say: I need a doctor's appointment.", "Ich brauche einen Termin beim Arzt.", "Termin beim Arzt = doctor's appointment."),
                ],
            ),
        ],
    ),
    module(
        "A2",
        6,
        "Communication Skills",
        "Longer conversations: experiences, plans, health, housing and work.",
        "Past experiences, plans, appointments, emails",
        [
            lesson(
                "a2-m6-experiences",
                "Talking about experiences",
                "communication",
                "Tell a short story about a past experience and react to someone else's story.",
                "ماضی کے تجربات بیان کرنا",
                [
                    "Structure a story with time connectors.",
                    "Use the Perfekt consistently.",
                    "React with 'Das klingt …' and follow-up questions.",
                ],
                "A good A2 story has a setting, two or three events and a reaction. Use zuerst, dann, danach, am Ende. Keep the Perfekt for the events.",
                "zuerst … dann … danach … am Ende",
                [
                    ("Opening", "Letztes Jahr bin ich … gefahren. / Am Wochenende habe ich …"),
                    ("Events", "Zuerst habe ich …, dann sind wir …, danach habe ich …"),
                    ("Reactions", "Das klingt toll! Wie war das? Das hätte ich nicht gedacht."),
                ],
                [
                    ("Letzten Sommer bin ich nach Österreich gefahren.", "Last summer I went to Austria.", "پچھلی گرمیوں میں میں آسٹریا گیا۔"),
                    ("Zuerst haben wir die Altstadt besucht, danach sind wir wandern gegangen.", "First we visited the old town, then we went hiking.", "پہلے ہم پرانے شہر گئے، پھر ہم پیدل سیر پر گئے۔"),
                    ("Am Ende war ich sehr müde, aber glücklich.", "In the end I was very tired but happy.", "آخر میں میں بہت تھکا مگر خوش تھا۔"),
                ],
                [
                    ("Zuerst ich habe gefrühstückt.", "Zuerst habe ich gefrühstückt.", "After a fronted time word, the verb comes second.", "پہلے وقت کے لفظ کے بعد فعل دوسری جگہ آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "Which connector shows the end of a story?", "am Ende", "am Ende = in the end."),
                    ("fill_blank", "___ habe ich die Tickets gekauft. (first)", "Zuerst", "Zuerst = first."),
                    ("short_answer", "Tell one sentence about last weekend in the Perfekt.", "Am Wochenende habe ich …", "Use haben/sein + participle."),
                ],
            ),
            lesson(
                "a2-m6-plans",
                "Plans and invitations",
                "communication",
                "Invite someone, make arrangements and react to a change of plan.",
                "منصوبے اور دعوتیں",
                [
                    "Invite someone with a concrete suggestion.",
                    "Negotiate a time and place.",
                    "React politely when plans change.",
                ],
                "A2 invitations are concrete: 'Hast du Lust, am Samstag ins Kino zu gehen?'. Suggest alternatives with 'Wie wäre es mit …?' and react flexibly.",
                "Hast du Lust, … zu …? · Wie wäre es mit …?",
                [
                    ("Inviting", "Hast du Lust, …? / Ich möchte dich einladen. / Kommst du mit?"),
                    ("Suggesting", "Wie wäre es am Freitag um sieben? / Wir könnten uns im Café treffen."),
                    ("Changing", "Das passt leider nicht. Können wir es verschieben? Mir ist etwas dazwischengekommen."),
                ],
                [
                    ("Hast du Lust, am Samstag ins Kino zu gehen?", "Do you feel like going to the cinema on Saturday?", "کیا تم ہفتے کو سنیما جانا چاہو گے؟"),
                    ("Wie wäre es mit einem Kaffee am Nachmittag?", "How about a coffee in the afternoon?", "دوپہر میں کافی کیسا رہے گا؟"),
                    ("Mir ist etwas dazwischengekommen. Können wir es verschieben?", "Something came up. Can we postpone it?", "کچھ درمیان میں آ گیا۔ کیا ہم اسے مؤخر کر سکتے ہیں؟"),
                ],
                [
                    ("Hast du Lust ins Kino gehen?", "Hast du Lust, ins Kino zu gehen?", "Lust haben needs zu + infinitive.", "Lust haben کے بعد zu + مصدر آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "Which phrase suggests an alternative?", "Wie wäre es mit …?", "Wie wäre es mit = how about."),
                    ("fill_blank", "Hast du Lust, ins Kino ___.", "zu gehen", "zu + infinitive."),
                    ("short_answer", "Postpone politely: Can we move it to Sunday?", "Können wir es auf Sonntag verschieben?", "verschieben = to postpone."),
                ],
            ),
            lesson(
                "a2-m6-doctor",
                "At the doctor's",
                "communication",
                "Describe symptoms, answer questions and understand medical advice.",
                "ڈاکٹر کے پاس",
                [
                    "Describe what hurts and for how long.",
                    "Answer questions about allergies and medication.",
                    "Understand instructions for taking medicine.",
                ],
                "At the doctor's, be specific: where it hurts, since when and how strong. Use 'Es tut weh' for pain and 'Ich bin allergisch gegen …' for allergies.",
                "Ich habe … seit … · Es tut weh.",
                [
                    ("Symptoms", "Ich habe Halsschmerzen. Mir ist schlecht. Ich fühle mich schwach. Es tut hier weh."),
                    ("Questions", "Seit wann haben Sie das? Haben Sie Fieber? Sind Sie allergisch gegen etwas?"),
                    ("Advice", "Nehmen Sie die Tabletten zweimal täglich. Bleiben Sie im Bett. Kommen Sie in drei Tagen wieder."),
                ],
                [
                    ("Mir ist schlecht und ich habe Fieber.", "I feel sick and I have a fever.", "میں بیمار محسوس کر رہا ہوں اور مجھے بخار ہے۔"),
                    ("Es tut hier weh, besonders beim Schlucken.", "It hurts here, especially when swallowing.", "یہاں درد ہے، خاص طور پر نگلتے وقت۔"),
                    ("Nehmen Sie die Tablette nach dem Essen.", "Take the tablet after the meal.", "کھانے کے بعد گولی لیں۔"),
                ],
                [
                    ("Ich bin schlecht.", "Mir ist schlecht.", "Use the dative 'mir ist schlecht' for nausea.", "متلی کے لیے 'mir ist schlecht' کہتے ہیں۔"),
                ],
                [
                    ("multiple_choice", "The doctor asks 'Seit wann?' What do you answer?", "Seit drei Tagen.", "Seit + duration."),
                    ("fill_blank", "Ich bin allergisch ___ Penicillin.", "gegen", "allergisch gegen + accusative."),
                    ("short_answer", "Say: I have a sore throat.", "Ich habe Halsschmerzen.", "Halsschmerzen = sore throat."),
                ],
            ),
            lesson(
                "a2-m6-emails",
                "Formal emails and phone calls",
                "communication",
                "Write a formal email or make a call about housing, work or an appointment.",
                "رسمی ای میل اور فون کال",
                [
                    "Use a formal greeting and closing.",
                    "State your request clearly.",
                    "Ask for confirmation and provide contact details.",
                ],
                "Formal German uses Sie, a clear subject line and a polite request. End with 'Mit freundlichen Grüßen'. On the phone, say who you are and why you are calling.",
                "Betreff: … · Sehr geehrte … · Mit freundlichen Grüßen",
                [
                    ("Opening", "Sehr geehrte Frau Weber, / Sehr geehrter Herr Klein,"),
                    ("Request", "Ich schreibe Ihnen wegen … / Ich möchte gerne wissen, ob … / Könnten Sie mir bitte …?"),
                    ("Closing", "Vielen Dank im Voraus. Mit freundlichen Grüßen, Ali Khan"),
                ],
                [
                    ("Sehr geehrte Frau Weber, ich interessiere mich für die Wohnung.", "Dear Ms Weber, I am interested in the flat.", "محترمہ ویبر، مجھے اس اپارٹمنٹ میں دلچسپی ہے۔"),
                    ("Könnten Sie mir bitte die Miete und die Nebenkosten mitteilen?", "Could you please tell me the rent and additional costs?", "کیا آپ مجھے کرایہ اور اضافی اخراجات بتا سکتی ہیں؟"),
                    ("Vielen Dank im Voraus. Mit freundlichen Grüßen, Ali Khan", "Thank you in advance. Kind regards, Ali Khan", "پیشگی شکریہ۔ نیک تمناؤں کے ساتھ، علی خان"),
                ],
                [
                    ("Hallo Frau Weber, ich will die Wohnung.", "Sehr geehrte Frau Weber, ich interessiere mich für die Wohnung.", "Formal emails avoid 'wollen' and use a polite request.", "رسمی ای میل میں شائستہ الفاظ استعمال کریں۔"),
                ],
                [
                    ("multiple_choice", "Which closing is formal?", "Mit freundlichen Grüßen", "This is the standard formal closing."),
                    ("fill_blank", "___ geehrte Frau Weber,", "Sehr", "Sehr geehrte …"),
                    ("short_answer", "Ask politely for information about the course.", "Könnten Sie mir bitte Informationen über den Kurs schicken?", "Könnten Sie … is polite."),
                ],
            ),
        ],
    ),
    module(
        "A2",
        7,
        "A2 Examination Preparation",
        "Exam strategy and integrated practice for grammar, vocabulary, skills and the mock exam.",
        "Exam practice and strategy",
        [
            lesson(
                "a2-m7-grammar-test",
                "Grammar and vocabulary test",
                "assessment",
                "Practise typical A2 grammar and vocabulary exam tasks.",
                "گرامر اور الفاظ کا امتحانی مشق",
                [
                    "Complete gaps with the correct form.",
                    "Choose the right word or preposition.",
                    "Manage time across mixed tasks.",
                ],
                "A2 grammar tasks test cases, tenses, connectors and prepositions in short contexts. Read the whole sentence before choosing an answer, and check the verb ending.",
                "context → form → check",
                [
                    ("Typical tasks", "Fill in the correct article, verb form, preposition or connector."),
                    ("Tenses", "Decide between present, Perfekt and Präteritum from time words."),
                    ("Checking", "Re-read the sentence: does the verb agree with the subject? Is the case correct?"),
                ],
                [
                    ("Ich habe gestern einen Freund getroffen.", "I met a friend yesterday.", "میں کل ایک دوست سے ملا۔"),
                    ("Wenn ich Zeit habe, gehe ich ins Fitnessstudio.", "When I have time, I go to the gym.", "جب وقت ہوتا ہے تو میں جم جاتا ہوں۔"),
                    ("Sie fährt mit dem Fahrrad zur Arbeit.", "She cycles to work.", "وہ سائیکل سے کام جاتی ہے۔"),
                ],
                [
                    ("Ich habe gestern einen Freund getroffen gehabt.", "Ich habe gestern einen Freund getroffen.", "One helping verb is enough.", "ایک ہی معاون فعل کافی ہے۔"),
                ],
                [
                    ("multiple_choice", "Complete: Ich interessiere mich ___ Musik.", "für", "sich interessieren für + accusative."),
                    ("fill_blank", "Er ___ gestern zu Hause geblieben. (sein)", "ist", "bleiben takes sein in the Perfekt."),
                    ("short_answer", "Complete: Ich lerne Deutsch, ___ ich in Berlin arbeiten will.", "weil", "Reason → weil with verb final."),
                ],
            ),
            lesson(
                "a2-m7-reading-listening",
                "Reading and listening under time pressure",
                "practice",
                "Apply skimming, scanning and prediction strategies to A2 texts and audio.",
                "وقت کی قید میں پڑھنا اور سننا",
                [
                    "Skim a text for the main idea.",
                    "Scan for specific details.",
                    "Predict answers before listening.",
                ],
                "A2 texts are longer but still structured. Read the questions first, underline key words and find the matching paragraph. In listening, the answer often comes after a small pause or a repeated word.",
                "question → key words → evidence",
                [
                    ("True/false tasks", "Look for the exact detail. A text can mention a word but say the opposite."),
                    ("Matching tasks", "Match meaning, not just one shared word."),
                    ("Listening", "Do not stop at an unknown word; keep listening for the answer."),
                ],
                [
                    ("Die Anmeldung ist bis Freitag möglich.", "Registration is possible until Friday.", "رجسٹریشن جمعے تک ممکن ہے۔"),
                    ("Der Kurs findet zweimal pro Woche statt.", "The course takes place twice a week.", "کورس ہفتے میں دو بار ہوتا ہے۔"),
                    ("Leider ist der Aufzug kaputt.", "Unfortunately the lift is broken.", "بدقسمتی سے لفٹ خراب ہے۔"),
                ],
                [
                    ("A word appears in the text, so the answer must be true.", "Check what the sentence actually says about that word.", "Shared vocabulary is not proof; read the full statement.", "مشترک لفظ ثبوت نہیں؛ پورا جملہ پڑھیں۔"),
                ],
                [
                    ("multiple_choice", "What should you read first in a reading task?", "The questions", "Questions guide your reading."),
                    ("fill_blank", "A text says 'Der Kurs ist ausgebucht'. Is there a place?", "No", "ausgebucht = fully booked."),
                    ("short_answer", "Name one listening strategy.", "Predict answers / listen for key words.", "Both are effective."),
                ],
            ),
            lesson(
                "a2-m7-writing",
                "Writing an exam message",
                "practice",
                "Write a complete A2 message that covers all required points.",
                "امتحانی پیغام لکھنا",
                [
                    "Cover every bullet point in the task.",
                    "Use appropriate formal or informal language.",
                    "Check grammar and spelling before submitting.",
                ],
                "In an A2 writing task, every bullet point must appear. Plan for one or two sentences per point, use connectors, and reserve two minutes to check verb endings and capital letters.",
                "greeting + point 1 + point 2 + point 3 + closing",
                [
                    ("Planning", "Underline the three or four content points. Number them in your plan."),
                    ("Language", "Use weil, deshalb, trotzdem and time connectors to link sentences."),
                    ("Checking", "Check: verb second, verb final after weil, capitalised nouns, correct greeting."),
                ],
                [
                    ("Ich schreibe Ihnen, weil ich einen Termin brauche.", "I am writing because I need an appointment.", "میں لکھ رہا ہوں کیونکہ مجھے ملاقات چاہیے۔"),
                    ("Außerdem möchte ich wissen, wie lange der Kurs dauert.", "I would also like to know how long the course lasts.", "میں یہ بھی جاننا چاہتا ہوں کہ کورس کتنا لمبا ہے۔"),
                    ("Bitte antworten Sie mir bis Freitag.", "Please reply to me by Friday.", "براہِ کرم جمعے تک جواب دیں۔"),
                ],
                [
                    ("I will write one sentence for all points.", "Write one or two sentences per content point.", "Examiners award points for each covered content point.", "ہر نکات کے لیے الگ جملہ لکھیں۔"),
                ],
                [
                    ("multiple_choice", "What happens if you miss a bullet point?", "You lose content marks.", "Content points are marked separately."),
                    ("fill_blank", "Link a reason with ___.", "weil", "weil gives a reason."),
                    ("short_answer", "Name one thing to check before submitting.", "Verb endings / capital letters / all points covered.", "Any of these checks."),
                ],
            ),
            lesson(
                "a2-m7-speaking-mock",
                "Speaking and the A2 mock exam",
                "assessment",
                "Practise the speaking tasks and complete a full mock exam.",
                "بولنے کی مشق اور A2 ماک امتحان",
                [
                    "Introduce yourself and ask questions.",
                    "Describe a picture or a topic.",
                    "Plan and complete a mock exam.",
                ],
                "The A2 speaking exam usually includes introductions, questions about a topic and planning something together. Speak in full sentences, ask a question back and use polite forms.",
                "introduce → ask → describe → plan",
                [
                    ("Part 1", "Introduce yourself: name, origin, job, hobby, German course."),
                    ("Part 2", "Ask and answer questions about a everyday topic: shopping, travel, health, work."),
                    ("Part 3", "Plan something together: a trip, a party, a visit. Suggest, accept and decline."),
                ],
                [
                    ("Ich würde gern am Wochenende einen Ausflug machen.", "I would like to go on a trip at the weekend.", "میں ہفتے کے آخر میں سیر پر جانا چاہوں گا۔"),
                    ("Was hältst du davon, wenn wir uns um zehn Uhr treffen?", "What do you think about meeting at ten?", "کیا خیال ہے کہ ہم دس بجے ملیں؟"),
                    ("Das ist eine gute Idee. Ich bringe etwas zu essen mit.", "That is a good idea. I will bring some food.", "یہ اچھا خیال ہے۔ میں کھانا لاؤں گا۔"),
                ],
                [
                    ("I will only answer with one word.", "Answer in full sentences and add one detail.", "Full sentences demonstrate grammar and vocabulary.", "مکمل جملوں میں جواب دیں۔"),
                ],
                [
                    ("multiple_choice", "What should you do in a planning task?", "Make suggestions and react to your partner.", "Planning is interactive."),
                    ("fill_blank", "___ hältst du davon? (What do you think?)", "Was", "Was hältst du davon?"),
                    ("short_answer", "Invite your partner to meet on Saturday.", "Wollen wir uns am Samstag treffen?", "A natural invitation."),
                ],
            ),
        ],
    ),
]
