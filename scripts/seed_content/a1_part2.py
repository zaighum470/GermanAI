"""A1 modules 5-7."""

from __future__ import annotations

from seed_content.base import lesson, module

A1_PART2_MODULES = [
    module(
        "A1",
        5,
        "Everyday German",
        "Family, food, shopping, time and weather — the vocabulary of daily life.",
        "Family, food, shopping, routine, weather",
        [
            lesson(
                "a1-m5-family",
                "Family and people",
                "vocabulary",
                "Talk about your family, ages and relationships.",
                "خاندان اور لوگ",
                [
                    "Name close family members.",
                    "Say how old someone is.",
                    "Use 'mein/meine' with family words.",
                ],
                "Family words are some of the first nouns you need. Learn each word with its article: der Vater, die Mutter, die Eltern (plural).",
                "mein/meine + family noun",
                [
                    ("Close family", "der Vater, die Mutter, der Sohn, die Tochter, der Bruder, die Schwester, die Eltern, die Geschwister."),
                    ("Extended family", "der Großvater, die Großmutter, der Onkel, die Tante, der Cousin, die Cousine."),
                    ("Age", "Ich bin 25 Jahre alt. Mein Bruder ist zehn. Use 'Jahre alt' after a number."),
                ],
                [
                    ("Meine Familie ist klein.", "My family is small.", "میرا خاندان چھوٹا ہے۔"),
                    ("Ich habe zwei Schwestern.", "I have two sisters.", "میری دو بہنیں ہیں۔"),
                    ("Mein Vater ist 55 Jahre alt.", "My father is 55 years old.", "میرے والد 55 سال کے ہیں۔"),
                    ("Meine Großmutter wohnt bei uns.", "My grandmother lives with us.", "میری دادی ہمارے ساتھ رہتی ہیں۔"),
                ],
                [
                    ("Ich bin 25 Jahre.", "Ich bin 25 Jahre alt.", "Add 'alt' when giving an age.", "عمر بتاتے وقت 'alt' لگائیں۔"),
                ],
                [
                    ("multiple_choice", "Which word means 'parents'?", "die Eltern", "Eltern is plural: parents."),
                    ("fill_blank", "Meine ___ heißt Fatima. (mother)", "Mutter", "die Mutter = mother."),
                    ("short_answer", "Say: I have one brother.", "Ich habe einen Bruder.", "Bruder is masculine accusative → einen."),
                ],
            ),
            lesson(
                "a1-m5-food",
                "Food and drink",
                "vocabulary",
                "Order and talk about everyday food, drinks and meals.",
                "کھانا، پینا اور کھانے کے اوقات",
                [
                    "Name common foods and drinks.",
                    "Use 'ich esse' and 'ich trinke'.",
                    "Say what you like and dislike.",
                ],
                "Food vocabulary is best learned in pairs: das Brot, der Käse, das Wasser. Use 'Ich esse gern …' for things you like eating and 'Ich trinke gern …' for drinks.",
                "Ich esse/trinke gern + noun",
                [
                    ("Meals", "das Frühstück, das Mittagessen, das Abendessen. 'Zum Frühstück esse ich …' = For breakfast I eat …"),
                    ("Likes", "gern = gladly. Ich mag … = I like … Use 'nicht gern' for dislike."),
                    ("Container words", "ein Glas Wasser, eine Tasse Kaffee, eine Flasche Milch."),
                ],
                [
                    ("Ich trinke gern Tee.", "I like drinking tea.", "مجھے چائے پینا پسند ہے۔"),
                    ("Zum Frühstück esse ich Brot mit Käse.", "For breakfast I eat bread with cheese.", "ناشتے میں میں پنیر کے ساتھ روٹی کھاتا ہوں۔"),
                    ("Ich mag keinen Kaffee.", "I do not like coffee.", "مجھے کافی پسند نہیں۔"),
                    ("Die Rechnung, bitte.", "The bill, please.", "بل دیجیے۔"),
                ],
                [
                    ("Ich esse gern Wasser.", "Ich trinke gern Wasser.", "Use trinken for drinks, essen for food.", "پانی کے لیے trinken استعمال کریں۔"),
                ],
                [
                    ("multiple_choice", "Which sentence is correct?", "Ich trinke gern Milch.", "Milk is drunk, not eaten."),
                    ("fill_blank", "Zum ___ esse ich ein Ei. (breakfast)", "Frühstück", "das Frühstück = breakfast."),
                    ("short_answer", "Say: I would like a coffee, please.", "Ich möchte einen Kaffee, bitte.", "möchten + accusative."),
                ],
            ),
            lesson(
                "a1-m5-shopping",
                "Shopping and prices",
                "communication",
                "Ask for products, quantities and prices in a shop.",
                "خریداری اور قیمتیں",
                [
                    "Ask where a product is.",
                    "Say how much you want.",
                    "Understand and ask about the price.",
                ],
                "In a German shop, start with 'Entschuldigung' and ask a short question. Quantities use units such as ein Kilo, ein Liter, eine Flasche and ein Stück.",
                "Ich möchte + quantity + product",
                [
                    ("Quantities", "ein Kilo Tomaten, 500 Gramm Käse, ein Liter Milch, eine Flasche Wasser, ein Stück Kuchen."),
                    ("Prices", "Was kostet das? Wie viel kostet das? Das kostet 2,50 Euro."),
                    ("Politeness", "Use 'Ich möchte …' and 'bitte'. 'Ich will' can sound blunt."),
                ],
                [
                    ("Entschuldigung, wo ist das Brot?", "Excuse me, where is the bread?", "معاف کیجیے، روٹی کہاں ہے؟"),
                    ("Ich möchte ein Kilo Äpfel, bitte.", "I would like a kilo of apples, please.", "مجھے ایک کلو سیب چاہیے، براہِ کرم۔"),
                    ("Was kostet die Milch?", "How much does the milk cost?", "دودھ کی قیمت کتنی ہے؟"),
                    ("Kann ich mit Karte bezahlen?", "Can I pay by card?", "کیا میں کارڈ سے ادائیگی کر سکتا ہوں؟"),
                ],
                [
                    ("Ich will ein Kilo Äpfel.", "Ich möchte ein Kilo Äpfel, bitte.", "möchten + bitte is much more polite in a shop.", "دکان میں möchten اور bitte زیادہ شائستہ ہیں۔"),
                ],
                [
                    ("multiple_choice", "How do you ask the price?", "Was kostet das?", "Was kostet = how much does it cost."),
                    ("fill_blank", "Ich möchte ___ Flasche Wasser. (a)", "eine", "Flasche is feminine."),
                    ("short_answer", "Say: I would like 500 grams of cheese.", "Ich möchte 500 Gramm Käse.", "Use the quantity before the product."),
                ],
            ),
            lesson(
                "a1-m5-routine",
                "Time, routine and weather",
                "communication",
                "Tell the time, describe your day and talk about the weather.",
                "وقت، روزمرہ اور موسم",
                [
                    "Ask and tell the time.",
                    "Describe a weekday with time expressions.",
                    "Talk about the weather with 'es ist'.",
                ],
                "Use 'Um wie viel Uhr …?' to ask the time of an action. The weather is impersonal: 'Es ist kalt', 'Es regnet', 'Die Sonne scheint'.",
                "Um + time + verb + …",
                [
                    ("Clock time", "Es ist sieben Uhr. Es ist halb acht = 7:30 (half TO eight). Es ist Viertel nach sieben = 7:15."),
                    ("Daily routine", "Ich stehe auf, frühstücke, fahre zur Arbeit, arbeite, komme nach Hause, koche und schlafe."),
                    ("Weather", "Es ist sonnig, bewölkt, windig, kalt, warm. Es regnet. Es schneit."),
                ],
                [
                    ("Es ist halb acht.", "It is 7:30.", "ساڑھے سات بجے ہیں۔"),
                    ("Ich stehe um sechs Uhr auf.", "I get up at six o'clock.", "میں چھ بجے اٹھتا ہوں۔"),
                    ("Am Nachmittag regnet es oft.", "In the afternoon it often rains.", "دوپہر کے بعد اکثر بارش ہوتی ہے۔"),
                    ("Heute ist es sehr warm.", "Today it is very warm.", "آج بہت گرمی ہے۔"),
                ],
                [
                    ("Es ist halb sieben means 6:30.", "Es ist halb sieben = 6:30.", "German 'halb' points to the next hour: half way TO seven.", "جرمن میں 'halb sieben' کا مطلب ساڑھے چھ ہے۔"),
                ],
                [
                    ("multiple_choice", "What time is 'halb neun'?", "8:30", "halb + next hour = half way to nine."),
                    ("fill_blank", "Es ___ heute. (rain)", "regnet", "Weather verb: es regnet."),
                    ("short_answer", "Say: I get up at 6:30.", "Ich stehe um halb sieben auf.", "halb sieben = 6:30."),
                ],
            ),
        ],
    ),
    module(
        "A1",
        6,
        "Basic Communication",
        "Real-life conversations: introductions, directions, restaurants and appointments.",
        "Introductions, directions, restaurant, appointments",
        [
            lesson(
                "a1-m6-introductions",
                "Introductions and small talk",
                "communication",
                "Introduce yourself, ask simple questions and keep a short conversation going.",
                "تعارف اور مختصر گفتگو",
                [
                    "Give your name, origin and job.",
                    "Ask three follow-up questions.",
                    "End a conversation politely.",
                ],
                "A good introduction has three parts: your name, where you are from and what you do. Then ask the same question back to keep the conversation going.",
                "Ich heiße … · Ich komme aus … · Ich arbeite als …",
                [
                    ("Questions back", "Und du? / Und Sie? is a natural way to return a question."),
                    ("Jobs", "Ich bin Lehrer / Lehrerin. Ich arbeite als Ingenieur / Ingenieurin."),
                    ("Polite endings", "Es war schön, Sie kennenzulernen. Bis bald!"),
                ],
                [
                    ("Hallo, ich heiße Nadia.", "Hello, my name is Nadia.", "ہیلو، میرا نام نادیہ ہے۔"),
                    ("Ich komme aus Spanien und wohne jetzt in Bonn.", "I am from Spain and now live in Bonn.", "میں سپین سے ہوں اور اب بون میں رہتی ہوں۔"),
                    ("Was machst du beruflich?", "What do you do for a living?", "تم پیشے کے لحاظ سے کیا کرتے ہو؟"),
                    ("Und du? Woher kommst du?", "And you? Where are you from?", "اور تم؟ کہاں سے ہو؟"),
                ],
                [
                    ("Ich bin heiße Ali.", "Ich heiße Ali.", "Use either 'Ich bin Ali' or 'Ich heiße Ali', not both.", "یا 'Ich bin' یا 'Ich heiße' استعمال کریں۔"),
                ],
                [
                    ("multiple_choice", "Which question asks about a job?", "Was machst du beruflich?", "beruflich = professionally."),
                    ("fill_blank", "Ich komme ___ Pakistan.", "aus", "kommen aus = come from."),
                    ("short_answer", "Introduce yourself in one sentence.", "Ich heiße … und komme aus …", "Name + origin."),
                ],
            ),
            lesson(
                "a1-m6-directions",
                "Asking for directions",
                "communication",
                "Ask where a place is and understand simple directions.",
                "راستہ پوچھنا اور سمجھنا",
                [
                    "Ask politely for a place.",
                    "Understand left, right, straight ahead and 'bei'.",
                    "Repeat directions to confirm.",
                ],
                "Start with 'Entschuldigung' and ask 'Wo ist …?'. Directions use imperatives such as 'Gehen Sie geradeaus', 'Biegen Sie links ab'.",
                "Entschuldigung, wo ist …?",
                [
                    ("Place words", "der Bahnhof, die Apotheke, der Supermarkt, die Toilette, das Hotel, die Haltestelle."),
                    ("Directions", "links, rechts, geradeaus, die erste Straße links, neben, gegenüber, an der Ecke."),
                    ("Confirm", "Also, die erste Straße rechts? – Ja, genau."),
                ],
                [
                    ("Entschuldigung, wo ist der Bahnhof?", "Excuse me, where is the train station?", "معاف کیجیے، ریلوے اسٹیشن کہاں ہے؟"),
                    ("Gehen Sie geradeaus und dann links.", "Go straight ahead and then left.", "سیدھے جائیں اور پھر بائیں مڑیں۔"),
                    ("Die Apotheke ist neben dem Supermarkt.", "The pharmacy is next to the supermarket.", "فارمیسی سپر مارکیٹ کے ساتھ ہے۔"),
                    ("Ist es weit von hier?", "Is it far from here?", "کیا یہ یہاں سے دور ہے؟"),
                ],
                [
                    ("Wo ist der Toilette?", "Wo ist die Toilette?", "Toilette is feminine, so use die.", "Toilette مونث ہے، اس لیے die آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "What does 'geradeaus' mean?", "straight ahead", "geradeaus = straight ahead."),
                    ("fill_blank", "Die Apotheke ist ___ dem Bahnhof. (next to)", "neben", "neben + dative."),
                    ("short_answer", "Ask politely where the toilet is.", "Entschuldigung, wo ist die Toilette?", "Entschuldigung makes it polite."),
                ],
            ),
            lesson(
                "a1-m6-restaurant",
                "In a restaurant",
                "communication",
                "Order a meal, ask for the bill and handle simple requests.",
                "ریستوران میں آرڈر اور بل",
                [
                    "Ask for a table and a menu.",
                    "Order food and drinks politely.",
                    "Ask for the bill and pay.",
                ],
                "In a restaurant, use 'Ich möchte …' or 'Ich nehme …'. The bill is 'die Rechnung'. 'Zusammen oder getrennt?' asks whether you pay together or separately.",
                "Ich möchte/nehme + accusative · Die Rechnung, bitte.",
                [
                    ("Opening", "Einen Tisch für zwei, bitte. Die Speisekarte, bitte."),
                    ("Ordering", "Ich nehme die Suppe und ein Wasser. Was empfehlen Sie?"),
                    ("Paying", "Die Rechnung, bitte. Zusammen, bitte. Kann ich mit Karte bezahlen?"),
                ],
                [
                    ("Einen Tisch für zwei, bitte.", "A table for two, please.", "دو کے لیے میز، براہِ کرم۔"),
                    ("Ich nehme die Suppe.", "I will have the soup.", "میں سوپ لوں گا۔"),
                    ("Die Rechnung, bitte.", "The bill, please.", "بل دیجیے۔"),
                    ("Das war sehr lecker.", "That was very tasty.", "یہ بہت مزیدار تھا۔"),
                ],
                [
                    ("Ich möchte der Suppe.", "Ich möchte die Suppe.", "The direct object is accusative; feminine stays die.", "مفعول کے ساتھ مونث 'die' ہی رہتا ہے۔"),
                ],
                [
                    ("multiple_choice", "How do you ask for the bill?", "Die Rechnung, bitte.", "Rechnung = bill."),
                    ("fill_blank", "Ich möchte ___ Wasser, bitte. (a)", "ein", "Wasser is neuter."),
                    ("short_answer", "Say: The food was very good.", "Das Essen war sehr gut.", "Use war (Präteritum of sein)."),
                ],
            ),
            lesson(
                "a1-m6-appointments",
                "Appointments and invitations",
                "communication",
                "Make, accept and decline simple appointments.",
                "ملاقات طے کرنا اور دعوت دینا",
                [
                    "Suggest a day and time.",
                    "Accept or decline politely.",
                    "Ask someone to repeat or confirm.",
                ],
                "Use 'Hast du am … Zeit?' for friends and 'Haben Sie am … Zeit?' for formal situations. Decline with a reason: 'Leider habe ich keine Zeit, weil …'.",
                "Hast du am + day + Zeit?",
                [
                    ("Days", "am Montag, am Dienstag, am Mittwoch, am Donnerstag, am Freitag, am Samstag, am Sonntag."),
                    ("Accepting", "Ja, gern. Das passt gut. Um wie viel Uhr?"),
                    ("Declining", "Leider nicht. Ich habe schon einen Termin. Wie wäre es am Freitag?"),
                ],
                [
                    ("Hast du am Freitag Zeit?", "Do you have time on Friday?", "کیا تمہارے پاس جمعے کو وقت ہے؟"),
                    ("Ja, gern. Um wie viel Uhr?", "Yes, gladly. At what time?", "ہاں، خوشی سے۔ کتنے بجے؟"),
                    ("Leider habe ich keine Zeit.", "Unfortunately I have no time.", "بدقسمتی سے میرے پاس وقت نہیں۔"),
                    ("Passt es dir um sieben?", "Does seven work for you?", "کیا سات بجے تمہارے لیے ٹھیک ہے؟"),
                ],
                [
                    ("Ich habe Zeit am Freitag?", "Hast du am Freitag Zeit?", "For a question, the verb comes first.", "سوال میں فعل پہلے آتا ہے۔"),
                ],
                [
                    ("multiple_choice", "How do you accept an invitation?", "Ja, gern.", "gern expresses willingness."),
                    ("fill_blank", "Hast du ___ Samstag Zeit?", "am", "Days use am."),
                    ("short_answer", "Decline politely: I have no time on Monday.", "Leider habe ich am Montag keine Zeit.", "Leider softens the refusal."),
                ],
            ),
        ],
    ),
    module(
        "A1",
        7,
        "A1 Practice",
        "Mixed practice for reading, listening, writing, speaking and the A1 mock exam.",
        "Integrated practice and assessment",
        [
            lesson(
                "a1-m7-reading-listening",
                "Reading and listening strategies",
                "practice",
                "Use simple strategies to understand short A1 texts and audio.",
                "پڑھنے اور سننے کی حکمتِ عملی",
                [
                    "Find key words in a short text.",
                    "Predict content from the title.",
                    "Listen for numbers, names and times.",
                ],
                "You do not need every word. Look for known words, numbers and names. In listening, focus on the question first, then listen for the answer.",
                "Question → key words → answer",
                [
                    ("Skimming", "Read the title and the first sentence. Ask: who, where, when, what?"),
                    ("Scanning", "For a price or time, look only for numbers and currency words."),
                    ("Listening twice", "First listen for the situation, then for the specific detail."),
                ],
                [
                    ("Die Apotheke ist am Marktplatz.", "The pharmacy is on the market square.", "فارمیسی بازار کے چوک پر ہے۔"),
                    ("Der Zug fährt um 14:30 Uhr.", "The train leaves at 14:30.", "ٹرین 14:30 بجے روانہ ہوتی ہے۔"),
                    ("Öffnungszeiten: Montag bis Freitag, 9 bis 18 Uhr.", "Opening hours: Monday to Friday, 9 to 18.", "اوقاتِ کار: پیر تا جمعہ، 9 سے 18 بجے۔"),
                ],
                [
                    ("I must understand every word.", "Focus on the key words and the question.", "For A1, key-word reading is enough; do not panic about unknown words.", "ہر لفظ سمجھنا ضروری نہیں؛ اہم الفاظ پر توجہ دیں۔"),
                ],
                [
                    ("multiple_choice", "A text says 'Die Praxis ist geschlossen'. What does it mean?", "The practice is closed.", "geschlossen = closed."),
                    ("fill_blank", "A ticket says 'Abfahrt 09:15'. What time does it leave?", "09:15", "Abfahrt = departure."),
                    ("short_answer", "Name one strategy for listening.", "Listen for key words / numbers.", "Key words carry the answer."),
                ],
            ),
            lesson(
                "a1-m7-writing",
                "Writing a short message",
                "practice",
                "Write a greeting, an invitation or a short message of 4-6 sentences.",
                "مختصر جرمن پیغام لکھنا",
                [
                    "Use a greeting and a closing.",
                    "Write short, correct main clauses.",
                    "Check articles, verb endings and capitals.",
                ],
                "A1 writing is about clear, short sentences. Plan three points: why you are writing, the key information and a closing. Then check every verb and noun.",
                "Greeting + information + closing",
                [
                    ("Greetings", "Liebe Anna, / Hallo Ben, / Guten Tag Frau Weber,"),
                    ("Closings", "Viele Grüße / Bis bald / Mit freundlichen Grüßen (formal)"),
                    ("Capital letters", "All nouns are capitalised in German: Haus, Zeit, Freund."),
                ],
                [
                    ("Hallo Ben, hast du am Samstag Zeit?", "Hi Ben, do you have time on Saturday?", "ہیلو بین، کیا تمہارے پاس ہفتے کو وقت ہے؟"),
                    ("Wir können um 18 Uhr ins Kino gehen.", "We can go to the cinema at 18:00.", "ہم 18 بجے سنیما جا سکتے ہیں۔"),
                    ("Viele Grüße, Sara", "Best wishes, Sara", "بہت دعائیں، سارہ"),
                ],
                [
                    ("hallo ben, ich habe zeit am samstag.", "Hallo Ben, ich habe am Samstag Zeit.", "Capitalise names and nouns; put the time phrase after the verb.", "نام اور اسم بڑے حروف میں لکھیں۔"),
                ],
                [
                    ("multiple_choice", "Which closing is informal?", "Viele Grüße", "Viele Grüße works with friends and acquaintances."),
                    ("fill_blank", "___ Anna, wie geht es dir?", "Liebe", "Liebe + female name."),
                    ("short_answer", "Write one sentence inviting a friend for coffee.", "Hast du Lust auf einen Kaffee?", "Hast du Lust auf …? = Do you feel like …?"),
                ],
            ),
            lesson(
                "a1-m7-speaking",
                "Speaking with confidence",
                "practice",
                "Prepare and deliver short A1 answers about yourself and your day.",
                "اعتماد سے جرمن بولنا",
                [
                    "Answer five common A1 questions.",
                    "Use filler phrases to gain time.",
                    "Self-correct without stopping.",
                ],
                "Speak in short sentences and do not fear mistakes. Learn five answers by heart: name, origin, home, job/studies and hobby. Use 'Also …' or 'Moment …' while you think.",
                "Question → short answer + one detail",
                [
                    ("Core answers", "Ich heiße …, Ich komme aus …, Ich wohne in …, Ich arbeite als …, In meiner Freizeit …"),
                    ("Gaining time", "Also … / Moment bitte … / Wie sagt man …?"),
                    ("Self-correction", "Ich habe … äh, ich bin … — correct yourself and continue."),
                ],
                [
                    ("In meiner Freizeit lese ich gern.", "In my free time I like reading.", "فرصت کے وقت میں پڑھنا پسند کرتا ہوں۔"),
                    ("Ich arbeite als Verkäufer.", "I work as a sales assistant.", "میں سیلز اسسٹنٹ کے طور پر کام کرتا ہوں۔"),
                    ("Kannst du das bitte wiederholen?", "Can you repeat that, please?", "کیا آپ اسے دوبارہ کہہ سکتے ہیں؟"),
                ],
                [
                    ("Ich bin wohne in Berlin.", "Ich wohne in Berlin.", "Use one verb: either sein or wohnen, not both.", "ایک ہی فعل استعمال کریں۔"),
                ],
                [
                    ("multiple_choice", "Which phrase buys you thinking time?", "Moment bitte …", "Moment bitte = one moment, please."),
                    ("fill_blank", "In meiner ___ spiele ich Fußball. (free time)", "Freizeit", "die Freizeit = free time."),
                    ("short_answer", "Answer: Woher kommst du?", "Ich komme aus …", "Use kommen aus."),
                ],
            ),
            lesson(
                "a1-m7-mock-exam",
                "A1 mock exam",
                "assessment",
                "Practise the format of an A1 exam: reading, listening, writing and speaking.",
                "A1 ماک امتحان",
                [
                    "Understand the four A1 exam parts.",
                    "Manage your time in each part.",
                    "Identify what to revise next.",
                ],
                "A typical A1 exam tests reading, listening, writing and speaking. Do the easy questions first, read the task twice and leave time to check your writing.",
                "Reading → Listening → Writing → Speaking",
                [
                    ("Reading", "Short notices, emails and adverts. Find specific information."),
                    ("Listening", "Short announcements and conversations. Listen twice if allowed."),
                    ("Writing", "A short message or form. Include all required points."),
                    ("Speaking", "Introduce yourself, ask and answer simple questions."),
                ],
                [
                    ("Lesen Sie die Aufgabe genau.", "Read the task carefully.", "ہدایت غور سے پڑھیں۔"),
                    ("Schreiben Sie 4 bis 6 Sätze.", "Write 4 to 6 sentences.", "چار سے چھ جملے لکھیں۔"),
                    ("Sprechen Sie langsam und deutlich.", "Speak slowly and clearly.", "آہستہ اور واضح بولیں۔"),
                ],
                [
                    ("I will write one long complicated sentence.", "Write several short, correct sentences.", "At A1, short correct sentences score better than long risky ones.", "A1 میں مختصر اور درست جملے بہتر ہیں۔"),
                ],
                [
                    ("multiple_choice", "Which part usually comes first in the exam?", "Reading", "Most A1 exams start with reading or listening; check your exam's order."),
                    ("fill_blank", "In writing, include all ___ from the task.", "points / information", "Missing content loses marks."),
                    ("short_answer", "What should you do before writing?", "Read the task twice and plan.", "Planning prevents missing information."),
                ],
            ),
        ],
    ),
]
