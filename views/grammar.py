"""Grammar Academy: authored topics, AI deep dives, and sentence-structure reference."""

from __future__ import annotations

from typing import Any

import streamlit as st

from backend.services import grammar_service
from backend.ui import components
from backend.utils.errors import GermanAIError


SENTENCE_STRUCTURES: list[dict[str, Any]] = [
    {
        "category": "Main clauses",
        "name": "Statement (Aussagesatz) - Verb position 2 (V2)",
        "formula": "Position 1 (subject/other) + conjugated verb (Pos. 2) + middle field + verb part/infinitive (end)",
        "use": "Normal statements. The conjugated verb is always in position 2; only one element comes before it.",
        "examples": [
            ("Ich lerne heute Deutsch.", "I am learning German today."),
            ("Heute lerne ich Deutsch.", "Today I am learning German. (time first, verb still 2nd)"),
            ("In Berlin wohnt meine Schwester.", "My sister lives in Berlin."),
        ],
        "note": "Time-Manner-Place (TeKaMoLo) is a common middle-field order: Ich fahre heute mit dem Bus nach Hause.",
    },
    {
        "category": "Main clauses",
        "name": "Statement with separable verb",
        "formula": "Subject/Pos.1 + conjugated verb stem (Pos. 2) + ... + separable prefix (end)",
        "use": "Separable-prefix verbs split in main clauses and yes/no questions.",
        "examples": [
            ("Ich stehe jeden Tag um 7 Uhr auf.", "I get up at 7 o'clock every day."),
            ("Er ruft seine Mutter an.", "He calls his mother."),
        ],
        "note": "In subordinate clauses the verb is not separated: ..., weil ich jeden Tag aufstehe.",
    },
    {
        "category": "Questions",
        "name": "Yes/No question (Ja/Nein-Frage)",
        "formula": "Conjugated verb (Pos. 1) + subject + middle field + verb part/infinitive (end)?",
        "use": "Questions answered with ja/nein/doch.",
        "examples": [
            ("Lernst du Deutsch?", "Are you learning German?"),
            ("Hast du das Buch gekauft?", "Did you buy the book?"),
            ("Kannst du mir helfen?", "Can you help me?"),
        ],
        "note": "Use 'doch' to answer yes to a negative question: Kommst du nicht? - Doch.",
    },
    {
        "category": "Questions",
        "name": "W-question (W-Frage)",
        "formula": "W-word (Pos. 1) + conjugated verb (Pos. 2) + subject + middle field + end?",
        "use": "Information questions with wer, was, wo, wohin, woher, wann, wie, warum, weshalb, wieso, welche(r/s).",
        "examples": [
            ("Wo wohnst du?", "Where do you live?"),
            ("Warum lernst du Deutsch?", "Why are you learning German?"),
            ("Mit wem gehst du ins Kino?", "Who are you going to the cinema with?"),
        ],
        "note": "Prepositions stay with the W-word: Mit wem...? Worauf wartest du? (wo(r)+preposition for things).",
    },
    {
        "category": "Questions",
        "name": "Indirect question (indirekter Fragesatz)",
        "formula": "Main clause + question word/ob + subject + ... + conjugated verb (end)",
        "use": "Reported/embedded questions; verb goes to the end.",
        "examples": [
            ("Ich weiss nicht, wo er wohnt.", "I don't know where he lives."),
            ("Kannst du mir sagen, wann der Zug kommt?", "Can you tell me when the train comes?"),
            ("Ich frage mich, ob sie heute Zeit hat.", "I wonder whether she has time today."),
        ],
        "note": "Use 'ob' for yes/no indirect questions.",
    },
    {
        "category": "Commands",
        "name": "Imperative",
        "formula": "du: Verb stem (+e) | ihr: verb ihr-form | Sie: Verb + Sie | wir: Verb + wir",
        "use": "Commands, instructions, requests.",
        "examples": [
            ("Lern(e) Deutsch!", "Learn German! (du)"),
            ("Kommt bitte p?nktlich!", "Please come on time! (ihr)"),
            ("Sprechen Sie bitte langsam.", "Please speak slowly. (Sie)"),
            ("Gehen wir ins Kino!", "Let's go to the cinema! (wir)"),
        ],
        "note": "Separable prefix goes to the end: Steh bitte auf! Ruf mich an!",
    },
    {
        "category": "Compound clauses",
        "name": "Coordinating conjunction (Position 0) - two main clauses",
        "formula": "Main clause + und/oder/aber/denn/sondern + main clause (verb still in position 2)",
        "use": "Connects two main clauses without changing word order. Mnemonic: ADUSO (aber, denn, und, sondern, oder).",
        "examples": [
            ("Ich lerne Deutsch, denn ich will in Deutschland arbeiten.", "I'm learning German because I want to work in Germany."),
            ("Er ist m?de, aber er arbeitet weiter.", "He is tired, but he keeps working."),
            ("Ich komme nicht aus Berlin, sondern aus Hamburg.", "I'm not from Berlin, but from Hamburg."),
        ],
        "note": "After 'sondern' there is a correction to a negative first clause. Subject can be omitted if same: Ich komme und (ich) sehe.",
    },
    {
        "category": "Compound clauses",
        "name": "Two-part connectors (mehrteilige Konnektoren)",
        "formula": "entweder...oder / weder...noch / sowohl...als auch / nicht nur...sondern auch / zwar...aber / je...desto",
        "use": "Connect ideas with paired conjunctions.",
        "examples": [
            ("Entweder kommst du mit, oder du bleibst zu Hause.", "Either you come along, or you stay at home."),
            ("Je mehr ich lerne, desto besser spreche ich.", "The more I learn, the better I speak."),
            ("Er spricht nicht nur Deutsch, sondern auch Englisch.", "He speaks not only German but also English."),
        ],
        "note": "In 'je...desto/umso', the clause with 'je' is subordinate (verb end); the 'desto/umso' clause is main (verb position 2 after desto-phrase).",
    },
    {
        "category": "Subordinate clauses",
        "name": "Subordinate clause (Nebensatz) - verb at the end",
        "formula": "Main clause, + subordinator + subject + ... + all verb parts at the end",
        "use": "Dependent clause introduced by a subordinating conjunction.",
        "examples": [
            ("Ich bleibe zu Hause, weil ich krank bin.", "I'm staying home because I'm sick."),
            ("Ich weiss, dass du Recht hast.", "I know that you are right."),
            ("Wenn es regnet, nehme ich einen Schirm.", "When it rains, I take an umbrella."),
        ],
        "note": "Common subordinators: weil, dass, wenn, als, obwohl, damit, w?hrend, bevor, nachdem, seit/seitdem, bis, sobald, sofern, falls, indem, obgleich. Separable verbs join at the end: ..., weil er aufsteht.",
    },
    {
        "category": "Subordinate clauses",
        "name": "Subordinate clause first (inversion in main clause)",
        "formula": "Nebensatz (verb end), + conjugated verb (Pos. 1 of main clause) + subject + ...",
        "use": "When the subordinate clause occupies position 1, the main-clause verb comes immediately after the comma.",
        "examples": [
            ("Weil ich krank bin, bleibe ich zu Hause.", "Because I'm sick, I'm staying home."),
            ("Wenn ich Zeit habe, besuche ich dich.", "If I have time, I'll visit you."),
            ("Obwohl er m?de war, hat er weitergearbeitet.", "Although he was tired, he kept working."),
        ],
        "note": "The whole subordinate clause counts as position 1 of the main clause.",
    },
    {
        "category": "Subordinate clauses",
        "name": "Relative clause (Relativsatz)",
        "formula": "Noun + relative pronoun (der/die/das/welcher...) + ... + verb (end)",
        "use": "Gives extra information about a noun. Relative pronoun gender/number matches the noun; case depends on its role in the relative clause.",
        "examples": [
            ("Der Mann, der dort steht, ist mein Lehrer.", "The man who is standing there is my teacher."),
            ("Das ist das Buch, das ich gekauft habe.", "That is the book that I bought."),
            ("Die Frau, deren Auto rot ist, wohnt nebenan.", "The woman whose car is red lives next door."),
        ],
        "note": "Relative pronouns: der/die/das, den/dem/der/denen, dessen/deren. After prepositions: mit dem..., f?r die... Wo/was can also introduce relative clauses.",
    },
    {
        "category": "Subordinate clauses",
        "name": "dass-clause (content clause)",
        "formula": "Main clause + dass + subject + ... + verb (end)",
        "use": "Reports content after verbs like sagen, glauben, wissen, denken, hoffen, finden.",
        "examples": [
            ("Er sagt, dass er morgen kommt.", "He says that he is coming tomorrow."),
            ("Ich glaube, dass das stimmt.", "I believe that is true."),
            ("Es ist wichtig, dass du p?nktlich bist.", "It is important that you are on time."),
        ],
        "note": "In everyday speech 'dass' is sometimes omitted in informal style, but grammatically the dass-clause is standard.",
    },
    {
        "category": "Infinitive structures",
        "name": "zu + Infinitiv",
        "formula": "Main clause + ,? + zu + infinitive (end) / ... zu + separable verb together (einzukaufen)",
        "use": "Infinitive clause when the subject is the same/clear; replaces a dass-clause in many cases.",
        "examples": [
            ("Ich habe keine Zeit, Deutsch zu lernen.", "I have no time to learn German."),
            ("Er versucht, p?nktlich zu kommen.", "He tries to come on time."),
            ("Ich habe vergessen, dich anzurufen.", "I forgot to call you."),
        ],
        "note": "Separable verbs: prefix + zu + verb written as one word: anzurufen, einzukaufen, aufzustehen.",
    },
    {
        "category": "Infinitive structures",
        "name": "um...zu / ohne...zu / anstatt...zu",
        "formula": "Main clause + um/ohne/anstatt + ... + zu + infinitive (end)",
        "use": "Purpose (um...zu = in order to), missing action (ohne...zu = without), alternative (anstatt...zu = instead of).",
        "examples": [
            ("Ich lerne Deutsch, um in Deutschland zu arbeiten.", "I learn German in order to work in Germany."),
            ("Er geht zur Arbeit, ohne zu fr?hst?cken.", "He goes to work without eating breakfast."),
            ("Anstatt zu lernen, spielt er.", "Instead of studying, he plays."),
        ],
        "note": "Use these when both clauses have the same subject. If subjects differ, use damit/ohne dass/anstatt dass.",
    },
    {
        "category": "Tense and modal brackets",
        "name": "Sentence bracket with modal verb",
        "formula": "Conjugated modal (Pos. 2) + ... + main verb infinitive (end)",
        "use": "Modal verbs (k?nnen, m?ssen, wollen, sollen, d?rfen, m?gen/m?chten) form a bracket.",
        "examples": [
            ("Ich kann gut Deutsch sprechen.", "I can speak German well."),
            ("Wir m?ssen heute einkaufen.", "We have to shop today."),
            ("Er m?chte ein Auto kaufen.", "He would like to buy a car."),
        ],
        "note": "In subordinate clauses: modal goes to the very end after infinitive in some forms? Standard: ..., dass ich Deutsch sprechen kann. (conjugated modal at end).",
    },
    {
        "category": "Tense and modal brackets",
        "name": "Perfekt / Plusquamperfekt (sentence bracket)",
        "formula": "haben/sein conjugated (Pos. 2) + ... + Partizip II (end)  |  hatte/war + ... + Partizip II",
        "use": "Completed actions (Perfekt in speech; Plusquamperfekt for past-before-past).",
        "examples": [
            ("Ich habe Deutsch gelernt.", "I have learned / learned German."),
            ("Sie ist nach Berlin gefahren.", "She went to Berlin."),
            ("Nachdem ich gegessen hatte, ging ich spazieren.", "After I had eaten, I went for a walk."),
        ],
        "note": "Sein-verbs: movement/change of state (gehen, fahren, kommen, werden, sterben...) and sein/bleiben/passieren.",
    },
    {
        "category": "Tense and modal brackets",
        "name": "Futur I / Futur II",
        "formula": "werden conjugated (Pos. 2) + ... + infinitive (end) | werden + ... + Partizip II + haben/sein (end)",
        "use": "Future intention/prediction (Futur I) or assumed/completed future (Futur II).",
        "examples": [
            ("Ich werde morgen Deutsch lernen.", "I will learn German tomorrow."),
            ("Es wird morgen regnen.", "It will rain tomorrow."),
            ("Er wird wohl schon angekommen sein.", "He will probably have already arrived."),
        ],
        "note": "German often uses present tense + time word for future: Morgen lerne ich Deutsch.",
    },
    {
        "category": "Tense and modal brackets",
        "name": "Double infinitive (Ersatzinfinitiv)",
        "formula": "haben + ... + infinitive + modal infinitive (end)",
        "use": "When a modal verb is used in Perfekt, it often takes double infinitive instead of Partizip II.",
        "examples": [
            ("Ich habe das nicht machen k?nnen.", "I couldn't do that."),
            ("Er hat fr?her gehen m?ssen.", "He had to leave earlier."),
            ("Sie hat nicht kommen wollen.", "She didn't want to come."),
        ],
        "note": "In subordinate clauses: ..., weil er das hat machen m?ssen. (haben comes before the double infinitive).",
    },
    {
        "category": "Passive and voice",
        "name": "Passive (Vorgangspassiv) - process",
        "formula": "werden (conjugated) + ... + Partizip II (end)",
        "use": "Focuses on the action, not the doer. Agent can be added with von (+Dativ) or durch (+Akkusativ).",
        "examples": [
            ("Das Buch wird gelesen.", "The book is being read."),
            ("Die T?r wurde ge?ffnet.", "The door was opened."),
            ("Das Auto ist repariert worden.", "The car has been repaired."),
        ],
        "note": "Perfekt passive: ist + Partizip II + worden (not geworden).",
    },
    {
        "category": "Passive and voice",
        "name": "Passive (Zustandspassiv) - state/result",
        "formula": "sein (conjugated) + ... + Partizip II (end)",
        "use": "Describes the result/state after an action is completed.",
        "examples": [
            ("Die T?r ist ge?ffnet.", "The door is open."),
            ("Das Essen ist gekocht.", "The food is cooked."),
            ("Die Arbeit war schon gemacht.", "The work was already done."),
        ],
        "note": "Vorgangspassiv = process (wird ge?ffnet). Zustandspassiv = result (ist ge?ffnet).",
    },
    {
        "category": "Passive and voice",
        "name": "Passive with modal verb",
        "formula": "modal (conjugated) + ... + Partizip II + werden (end)",
        "use": "Possibility/necessity in passive meaning.",
        "examples": [
            ("Das muss heute gemacht werden.", "That must be done today."),
            ("Hier kann Deutsch gelernt werden.", "German can be learned here."),
            ("Die Rechnung soll sofort bezahlt werden.", "The bill should be paid immediately."),
        ],
        "note": "The main verb becomes Partizip II and 'werden' stays in infinitive at the end.",
    },
    {
        "category": "Special structures",
        "name": "Conditional with wenn (real/unreal)",
        "formula": "Wenn + ... + verb (end), + verb (Pos. 1) + subject + ...  OR  main clause + wenn-clause",
        "use": "Conditions. Konjunktiv II for unreal/hypothetical conditions.",
        "examples": [
            ("Wenn ich Zeit habe, komme ich.", "If I have time, I'll come."),
            ("Wenn ich reich w?re, w?rde ich reisen.", "If I were rich, I would travel."),
            ("Wenn ich das gewusst h?tte, w?re ich geblieben.", "If I had known that, I would have stayed."),
        ],
        "note": "Real condition: Pr?sens/Pr?teritum. Unreal present: Konjunktiv II (w?re/h?tte/w?rde + Infinitiv). Unreal past: h?tte/w?re + Partizip II.",
    },
    {
        "category": "Special structures",
        "name": "Verb-first conditional (ohne wenn)",
        "formula": "Conjugated verb (Pos. 1) + subject + ..., + main clause",
        "use": "Conditional meaning without 'wenn'. Common in formal/written German.",
        "examples": [
            ("H?tte ich Zeit, w?rde ich kommen.", "If I had time, I would come."),
            ("Regnet es, bleiben wir zu Hause.", "If it rains, we'll stay at home."),
            ("Solltest du Fragen haben, ruf mich an.", "Should you have questions, call me."),
        ],
        "note": "This is equivalent to a wenn-clause but starts with the verb.",
    },
    {
        "category": "Special structures",
        "name": "Konjunktiv I (indirect speech)",
        "formula": "Er/Sie sagt, er habe/sei/komme ... (Konjunktiv I form) / dass + ... verb end",
        "use": "Neutral reported speech in formal writing/news.",
        "examples": [
            ("Er sagt, er habe keine Zeit.", "He says he has no time."),
            ("Sie meint, sie komme morgen.", "She says she's coming tomorrow."),
            ("Der Sprecher sagte, das Problem sei gel?st.", "The speaker said the problem was solved."),
        ],
        "note": "If Konjunktiv I looks like indicative, German often uses Konjunktiv II: Sie sagten, sie h?tten keine Zeit.",
    },
    {
        "category": "Special structures",
        "name": "Comparative and superlative sentences",
        "formula": "so/gleich + Adj. + wie  |  Adj.-er + als  |  je + comparative ..., desto/umso + comparative ...",
        "use": "Comparisons of equality, inequality, and proportional change.",
        "examples": [
            ("Mein Bruder ist so gross wie ich.", "My brother is as tall as I am."),
            ("Deutsch ist schwieriger als Englisch.", "German is harder than English."),
            ("Je fr?her wir anfangen, desto schneller sind wir fertig.", "The earlier we start, the sooner we finish."),
        ],
        "note": "Use 'als' for unequal comparisons, 'wie' for equal comparisons.",
    },
    {
        "category": "Special structures",
        "name": "Negation (nicht / kein)",
        "formula": "kein + noun (replaces ein) | nicht negates verb/adjective/adverb/specific element (usually late in clause)",
        "use": "Negating nouns, actions, adjectives, or whole clauses.",
        "examples": [
            ("Ich habe kein Auto.", "I don't have a car."),
            ("Ich komme heute nicht.", "I'm not coming today."),
            ("Er wohnt nicht in Berlin.", "He doesn't live in Berlin."),
        ],
        "note": "Nicht goes before the element it negates, but after accusative objects/adverbs of time and before adjectives, prepositional phrases, and the final verb part.",
    },
    {
        "category": "Special structures",
        "name": "da-/wo-compounds and prepositional clauses",
        "formula": "wo(r)+preposition for questions; da(r)+preposition for references; preposition + relative pronoun for people",
        "use": "Referring to things/clauses with prepositions.",
        "examples": [
            ("Worauf wartest du? - Ich warte darauf, dass du kommst.", "What are you waiting for? - I'm waiting for you to come."),
            ("Wof?r interessierst du dich?", "What are you interested in?"),
            ("Der Mann, mit dem ich spreche, ist mein Chef.", "The man I'm talking to is my boss."),
        ],
        "note": "Use wo-/da- compounds for things/ideas (worauf, darauf). Use preposition + pronoun for people (auf wen, auf ihn).",
    },
]


def _render_ai_lesson(lesson: dict[str, Any], context) -> None:
    st.markdown(f"## {lesson.get('title', 'Grammar lesson')}")
    components.bilingual(
        str(lesson.get("intro_en", "")), str(lesson.get("intro_ur", "")), context
    )
    objectives = lesson.get("objectives") or []
    if objectives:
        st.markdown("**You will learn to**")
        st.markdown("\n".join(f"- {item}" for item in objectives))
    structure = str(lesson.get("structure") or "").strip()
    if structure:
        st.code(structure, language="text")

    for index, rule in enumerate(lesson.get("rules") or [], start=1):
        st.markdown(f"**{index}. {rule.get('title', '')}**")
        components.bilingual(
            str(rule.get("explanation_en", "")), str(rule.get("explanation_ur", "")), context
        )

    examples = lesson.get("examples") or []
    if examples:
        st.markdown("#### Examples")
        for index, example in enumerate(examples):
            with st.container(border=True):
                left, right = st.columns([5, 1], vertical_alignment="center")
                with left:
                    st.markdown(f"**{example.get('german', '')}**")
                    st.caption(str(example.get("english", "")))
                    if components.show_urdu(context) and example.get("urdu"):
                        components.urdu_block(str(example["urdu"]))
                    if example.get("note"):
                        st.caption(f"Note: {example['note']}")
                with right:
                    components.speak_button(
                        str(example.get("german", "")),
                        key=f"grammar-ai-{index}",
                        label="Play",
                    )

    mistakes = lesson.get("common_mistakes") or []
    if mistakes:
        st.markdown("#### Watch out for")
        for mistake in mistakes:
            st.markdown(
                f"<div class='mistake-card'><span class='wrong'>X {mistake.get('wrong', '')}</span>"
                f"<span class='right'>-> {mistake.get('right', '')}</span>"
                f"<p>{mistake.get('why_en', '')}</p></div>",
                unsafe_allow_html=True,
            )
            if components.show_urdu(context) and mistake.get("why_ur"):
                components.urdu_block(str(mistake["why_ur"]))

    exercises = lesson.get("exercises") or []
    if exercises:
        st.markdown("#### Practice")
        for index, exercise in enumerate(exercises, start=1):
            with st.expander(f"Exercise {index}: {exercise.get('prompt', '')}"):
                st.markdown(f"**Model answer:** {exercise.get('answer', '')}")
                if exercise.get("explanation"):
                    st.caption(str(exercise["explanation"]))

    summary_en = str(lesson.get("summary_en") or "")
    summary_ur = str(lesson.get("summary_ur") or "")
    if summary_en or summary_ur:
        st.markdown("#### Summary")
        components.bilingual(summary_en, summary_ur, context)


def _render_sentence_structures() -> None:
    st.markdown("### German sentence structures (all types)")
    st.caption(
        "A practical reference for every major German sentence pattern - "
        "independent of CEFR level. Use it alongside the lessons above."
    )
    categories = list(dict.fromkeys(item["category"] for item in SENTENCE_STRUCTURES))
    tabs = st.tabs(categories)
    for tab, category in zip(tabs, categories, strict=False):
        with tab:
            items = [item for item in SENTENCE_STRUCTURES if item["category"] == category]
            for idx, item in enumerate(items):
                with st.expander(item["name"], expanded=(idx == 0)):
                    st.markdown(f"**Formula**  \n`{item['formula']}`")
                    st.markdown(f"**When to use:** {item['use']}")
                    for de, en in item.get("examples", []):
                        st.markdown(f"- **{de}**  \n  {en}")
                    if item.get("note"):
                        st.info(item["note"])


def render() -> None:
    context = components.current_context()
    components.render_flash()
    components.page_header(
        "Grammar Academy",
        "Clear explanations for the structures that matter at A1 and A2 - in English, Urdu or both.",
        eyebrow="Skills",
    )
    level = components.active_level(context)
    structures_tab, topics_tab = st.tabs(["Sentence structures (all types)", "CEFR topics & AI tutor"])

    with structures_tab:
        _render_sentence_structures()

    with topics_tab:
        try:
            topics = grammar_service.topics(context.client, level)
        except GermanAIError as exc:
            st.error(exc.user_message)
            return

        if not topics:
            components.empty_state(
                "No grammar topics yet",
                "Apply the curriculum seeds in Supabase to load the authored grammar topics.",
                icon="",
            )
            return

        st.caption(f"{len(topics)} authored topics for {level} - each one can be expanded by the AI tutor.")

        for topic in topics:
            slug = str(topic.get("slug", ""))
            cache_key = f"ga_grammar_ai_{level}_{slug}"
            with st.expander(f"{topic.get('title', 'Grammar topic')}"):
                st.write(str(topic.get("description", "")))
                points = topic.get("key_points") or []
                if points:
                    st.markdown("\n".join(f"- {point}" for point in points))

                left, right = st.columns([2, 3])
                with left:
                    if st.button(
                        "Explain with AI", key=f"grammar_ai_btn_{level}_{slug}", type="primary"
                    ):
                        if not components.require_ai():
                            continue
                        try:
                            with st.spinner("Building a deeper explanation..."):
                                st.session_state[cache_key] = grammar_service.explain(
                                    context,
                                    topic=str(topic.get("title", "")),
                                    level=level,
                                    authored_context=grammar_service.topic_context(topic),
                                )
                        except GermanAIError as exc:
                            st.error(exc.user_message)
                with right:
                    if st.session_state.get(cache_key):
                        if st.button("Clear AI explanation", key=f"grammar_ai_clear_{level}_{slug}"):
                            st.session_state.pop(cache_key, None)
                            st.rerun()

                lesson = st.session_state.get(cache_key)
                if lesson:
                    st.divider()
                    _render_ai_lesson(lesson, context)

        st.divider()
        st.caption(
            "Authored topics are always available offline. AI deep dives require a configured Groq key."
        )
