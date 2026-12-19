# Procedural slide generation

## Start with the user's request

Accept an open-ended request in the user's own words. A topic, rough notes, a
question, an audience, data, a sketch, a template or an existing deck can each
be a starting point. The user can combine any of them. For example, “Make a new
slide explaining working memory,” “Build a short talk about X, Y and Z for
beginners,” and “Use these two slides as a template for the results section”
are all valid requests. No corpus example, fixed slide category, structured
specification or ground-truth slide is required.

Follow the requested scope, language, audience and slide count. When the user
leaves the count open, choose the smallest useful sequence. If the user supplies
a template, carry its visual language and layout conventions into the new
content. Treat a style example as separate from a source of facts. Reproduce an
existing slide only when the request calls for it. Without a template, choose a
representation that helps this audience understand the material. Use an
original diagram or a sequence of examples when it helps.

Use only the inputs provided for this task. If the subject or essential facts
are missing, ask for the missing information when possible. Otherwise state
what is missing in the handoff.
Exercise judgment on routine creative choices.

Apply these priorities in order to new slides and edits. Correctness comes first.
Preserve the intended content and structure next. Make styling decisions within
those constraints.

## 1. Verify what the slide communicates

Read the brief and inspect the supplied material. Treat each checkable
connection between text and a visual as a constraint. Inspect the supplied
asset or compute the property from known inputs. Use an authentic asset when
identity matters. Construct a visual directly when its properties are specified.
Resolve conversion discrepancies against the original. Flag unresolved details
and missing evidence in the handoff. Do not guess.

### Design functions writers can actually use

Apply WRITING.md to all new pages. Where the collection contains statistical
evidence, expose reusable functions for the variable types it contains.
Test direct labels with a tie, a long group name and values near both ends.
Keep optional interpretation out of the footer API. For photographs, expose
the original asset as a separate picture with independently editable labels.
Test with an unfamiliar subject and a different aspect ratio.

### Choose the simplest useful form

Decide what a viewer should be able to see, decide or do after one look.
Use the least material that makes that possible. Match the form to the
mental work. For instance, alignment can replace a search for corresponding
items. A visible difference can replace mental arithmetic. A stable earlier
state can replace the need to remember it. A well-chosen specimen may be
more informative than a diagram. These choices are independent. Use only
those the subject needs.

Start with one focus. Add another element only when removing it would
change the interpretation, impair the judgment or lose needed context.
A phrase, a picture, or one value with its unit and comparison can fill
the page. Leave room around it. Avoid redundant encoding, ornamental icons,
unrelated panels, routine arrows and a prescribed takeaway. Preserve
necessary detail in evidence and genuine multi-part comparisons.

For a sequence, decide what becomes possible to understand on each page.
Reuse an example while it helps. Do not spend a page announcing the next
page, restating the last one or repeating a definition in new words.

### Make numbers readable

Decide whether viewers need an exact lookup, a pattern, or the size of
a difference. Expose the appropriate quantity directly. Use the same units,
comparable bases, a common scale and simple tick intervals. Explain any
necessary change of basis. Label nearby. Show both a detailed table and its
chart only when each answers a separate need.

Compute from full-precision values. Round only for display, consistently
within a comparison. Preserve the distinction that matters, including
small effects, uncertainty, genuine ties and signs. Label a change in a
rate in percentage points when subtracting percentages. Give a number a
denominator or time period when needed to interpret it.

### Make the explanation visible

For new explanatory slides, start with the inference the viewer should make.
Choose the most direct representation of that inference. Do not impose a
lesson, activity or presentation sequence on a topic that does not need it.

Use editable objects for the parts that encode quantities or change. Map each relevant quantity,
state or relationship to a visible property. For a process, keep the example
recognizable and show what changes at each step. Hide the explanatory prose
mentally. Can the viewer still see the relationship from the marks and labels?

Learn how the collection uses photography, original illustrations, diagrams,
screenshots and scientific figures. Encode how a picture is framed, paired,
credited, annotated or reused. A paper figure or a panel may be inserted as
an image when it is evidence. Preserve axis labels, legends and attribution.
A generated illustration may explain an unfamiliar object or physical setup.
Never present an invented image as an observation or an exact product photo.
Avoid whole slide screenshots, full paper pages and decorative filler.

Where participation helps, give the audience a concrete judgment, prediction
or action they can perform using the displayed information. Make the result
inspectable. Respect the requested page count and withhold the answer when
the brief asks for an unanswered task. Do not assume how the audience reacted.

### Control the comparison

Identify the intended difference and any required equalities. Hold unrelated
cues constant wherever possible, including fill, stroke, opacity, contrast,
scale, spacing and alignment. Check whether a viewer could answer using an
accidental cue. Across trials, account for changes in density, position or
other variables before attributing an effect to one factor. When recreating
an existing page, preserve its specified appearance and flag conflicts.

### Use a supplied paper or report

Identify the central claim and the evidence that supports it. Find a
concrete way to experience the idea, such as trying one decision faced by a
participant. When showing results, make it possible to read the measured
difference directly from the visual. Keep the demonstration and the reported
result clearly distinguishable, even when both appear on one slide.

Preserve the conditions, measure, direction, magnitude, units and relevant
uncertainty when reported. Identify the supporting source compactly. Never
invent observations, reconstruct missing values from a picture, or imply
causation the source does not establish.

## 2. Preserve the slide’s content and form

Before laying out the slide, identify the roles of its text and visuals, their relative prominence, how they are grouped, and the order in which they should be read. Preserve the intended balance of text and imagery, including deliberate sparsity. Follow the supplied wording and structure where specified. For edits, keep unrelated content and layout stable.

Use the fewest words that preserve the meaning, necessary qualifications, and requested content. Do not add a title, subtitle, caption, explanation, or takeaway by default. Add text only when the brief requires it or when removing it would make the intended meaning unclear. Leave unused space open.

### Remove presentation narration

A common failure is redundant instructional prose. A heading names an action,
the next line repeats it, and another sentence tells viewers where to look
or what happens on the next page. Generic questions, dramatic reveals and
conclusions that simply recite the graphic have the same problem. They can
move unchanged to another topic. Delete them. Do not replace them with a
different slogan. For a real task, preserve the decision, necessary conditions
and response format in the shortest natural wording. Keep a single prompt
where sufficient. Omit the heading if the prompt already identifies the task.
Prefer short noun headings in lectures. In reports make a specific finding
the title only when the evidence supports it. Keep important qualifications.
These rules govern new copy. Reconstruct original wording faithfully.

## 3. Encode and test the relationships

Represent each shared fact once. Derive linked geometry, counts and labels
from the same input. Use shared properties for controls. Keep independently
editable elements separate. Express meaningful spatial relationships in code.
Check the actual objects, including repeated or grouped marks. A caption about
an earlier page must say so if the current graphic shows a different case.

On revision, use the latest rendered pages and review to locate the cause of
each issue in the program. Update the shared helper when the same problem
recurs across slides. Keep intentional differences between slides intact.

Trace one change to a meaningful input. Which marks and labels should change?
Which should remain fixed? If the answer to the activity would change while
the visual stayed identical, revise the representation. Keep the check internal
and report only checks actually performed.

## 4. Discover reusable slide functions when using SDK

Infer recurring visual components and the purposes of whole slides from the
supplied material. Choose names and signatures based on the patterns you find.
No predefined list of slide types is required. Look for differences between
pages that share a layout and similarities in purpose across different layouts.

Keep stable decisions in the functions. Make independent content, quantities
and meaningful variations parameters. Use a visual argument where the same
slide structure can accommodate different diagrams. A new topic should fit an
existing slide function whenever the communicative purpose is the same.

Separate the teaching pattern from its subject. For an activity, identify
what the viewer does, what varies and what determines the answer. When the
brief calls for a new example, use a fresh case that requires the viewer to
apply the new concept. Renaming labels on a familiar exercise is insufficient.

During learning, check whether a later agent could use the public arguments
to demonstrate a different instance without new code.
If it can change only the heading, paragraph or filename, expose the inputs
that determine the visual relationship. Preserve the observed examples.

Observe what the author puts into a heading, what the audience is asked to
do, how much explanation accompanies a figure and what is left for the speaker.
Encode these choices in the function signatures, defaults and composition.
Derive labels and repeated prompts where possible. Preserve wording when
reconstructing an example. Leave new subject matter editable.

Use the same function for multiple examples when possible. Avoid
per-page functions, slide IDs as selectors, arbitrary positioned layer lists,
serialized drawing instructions and full-slide images as substitutes for
reusable functions. Keep the current page order and calls in `build(data)`.
