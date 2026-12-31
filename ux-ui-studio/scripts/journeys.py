"""Journey skeletons for journey.mjs, one set per artifact recipe.

Every `<...>` is a placeholder for a real label or text in the build; journey.mjs refuses to run a journey
that still contains one, so an unedited skeleton can never be reported as a pass. Steps use the one-line form.
"""


def journey(name, *steps, **options):
    return {"name": name, **options, "steps": list(steps)}


HONEST = "honest"
CHANGED = "changed"
FIRST_SCREEN = journey("First visit opens on the task", "in view <main field, record or canvas of the task>")
UNDO = journey("Undo the main action", "click <main action>", CHANGED, "click Undo", "see <original value is back>")
SAVED = journey("Work is still there after a reload", "click <main action>", "see <new value>", "reload", "see <new value>")
NO_RESULT = journey("No result and way back", "fill <search or filter> = zzzz", "see <no-result message>", "click <clear search or filters>", "see <an item from the full list>")
FORM = [
    journey("Complete the task", "click <entry action on the first screen>", "fill <required field> = <valid value>", "click <continue or submit>", "see <the entered value on review or confirmation>", HONEST),
    journey("Invalid input is explained and kept", "click <entry action on the first screen>", "fill <field with a rule> = <invalid value>", "click <continue or submit>", "see <error that says how to fix it>", "value <field with a rule> = <invalid value>"),
    journey("Go back without losing input", "click <entry action on the first screen>", "fill <required field> = <valid value>", "click <continue or submit>", "click <back or edit>", "value <required field> = <valid value>"),
]
CONTENT = [
    journey("Reach the detail a visitor came for", "click <main pathway>", "see <heading or fact on the destination>"),
    journey("Contact or next step", "click <contact or main call to action>", "see <real contact route or form>", HONEST),
]

JOURNEYS = {
    "dashboard": [
        FIRST_SCREEN,
        journey("Find the problem and act on it", "click <filter or exception>", CHANGED, "click <affected record>", "see <detail that explains the problem>", "click <main action>", "click <choice or confirm>", "see <new value shown in the record itself>", HONEST),
        UNDO, NO_RESULT],
    "ai-workspace": [
        FIRST_SCREEN,
        journey("Ask and get a usable, sourced answer", "fill <question or task> = <a question the supplied material answers>", "click <send>", "wait 2000", "see <the correct fact>", "see <source name>"),
        journey("Out-of-scope question reaches a person", "fill <question or task> = <a question the material does not answer>", "click <send>", "wait 2000", "see <plain statement that it does not know>", "see <human contact route>"),
        journey("Still useful without the model", "fill <question or task> = <a question the supplied material answers>", "click <send with no model or key configured>", "wait 2000", "see <the matching passage or the human route>")],
    "expert-tool": [FIRST_SCREEN, journey("Edit an object and undo", "click <object>", "fill <property> = <new value>", CHANGED, "click Undo", "value <property> = <old value>"), SAVED],
    "public-site": CONTENT + [NO_RESULT],
    "content-site": CONTENT + [NO_RESULT],
    "commerce": [journey("Buy one item", "click <product>", "click <option>", "click <add to cart>", CHANGED, "click <cart>", "see <correct total>", "click <checkout>", "see <first checkout field or review>", HONEST),
        journey("Change the cart", "click <add to cart>", "click <cart>", "click <remove>", "see <empty-cart message>")],
    "transaction": FORM,
    "mobile-app": [FIRST_SCREEN, journey("Main task", "click <item>", "click <main action>", CHANGED, "see <result where the user will look for it>", HONEST), UNDO, NO_RESULT, SAVED],
    "marketing": [journey("Main call to action goes somewhere real", "click <main call to action>", "see <form, booking step or contact route it promises>", HONEST), FORM[0], FORM[1]],
    "portfolio": CONTENT,
    "product-interface": [
        FIRST_SCREEN,
        journey("Create or edit, then find it again", "click <create or edit>", "fill <field> = <value>", "click <save>", "see <value in the list or record>", HONEST),
        journey("Destructive action can be cancelled", "click <delete or remove>", "click Cancel", "see <the item still listed>"), UNDO, NO_RESULT, SAVED],
    "existing-interface": [journey("Reported failure is gone", "click <control named in the report>", "see <correct result>"), journey("Neighbouring path still works", "click <adjacent control>", CHANGED)],
    "brand-assets": [], "presentation": [journey("Move through the deck", "press ArrowRight", CHANGED, "press ArrowLeft", CHANGED)],
}

COMMON = [
    "The first screen's main call to action reaches the task itself, not a section that only describes it.",
    "After an action, the changed value appears in the record it changed, not only in a toast.",
    "Reversible actions offer undo; destructive ones offer a visible Cancel and name what will be lost.",
    "Nothing says a message was sent, a payment taken or a booking made unless it was, or the page says it is a demo.",
    "Missing values read as words (Never, None yet, Not set), never blank, null or 0.",
]
OPENS_ON_TASK = "A first visit with nothing saved shows the working task (a ready blank document, labelled samples, or the add form beside an empty list), not only a message and a button."
BEHAVIOUR = {
    "ai-workspace": [OPENS_ON_TASK, "Without a model or key, answer from the supplied material by local search and label it; never end at 'not configured'.", "A human route is visible at all times and repeated in every 'I don't know' answer."],
    "transaction": ["One control per step reads as 'go forward'; label pagers specifically ('Later dates', not 'Next').", "Unavailable choices cannot be selected, and say why.", "The whole path works from the keyboard."],
    "commerce": ["Totals are complete before commitment.", "Unavailable options say so before the user picks them."],
    "marketing": ["If the page asks people to book, buy or join, build that step or link to a real one."],
    "product-interface": [OPENS_ON_TASK, "Requested settings and sections are findable without guessing which tab hides them.", "Bulk actions state how many items they affect before running."],
    "expert-tool": [OPENS_ON_TASK],
    "mobile-app": [OPENS_ON_TASK],
    "dashboard": [OPENS_ON_TASK, "Row actions work from the row and from the detail view with the same result."],
}


def journey_tests(artifact):
    return {"journeys": JOURNEYS[artifact], "must_hold": COMMON + BEHAVIOUR.get(artifact, []),
        "how": "Replace every <placeholder> with real labels, drop what the request excludes, add what it adds, then run scripts/journey.mjs."}
