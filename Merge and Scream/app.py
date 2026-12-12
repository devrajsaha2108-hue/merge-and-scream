import html
import json
import os
import random
import re
import gradio as gr
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / ".env")

MAX_RIDES = 30 #keeps the animation readable
MIN_CM, MAX_CM = 30,250 #allowed range for any height
MAX_KG = 300 # allowed range for a rider weight
ALLOWED_RESTRICTIONS = {"heart", "pregnancy"}   # restriction tags a ride may have
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-3.8-flash")
LLM_TIMEOUT = 240  # seconds

SAMPLE_RIDES = """Thunder Loop, 120, 9, 120, heart
Kiddie Carousel, 80, 1, 0,
Wild Mouse, 107, 6, 130, pregnancy
Sky Drop, 140, 10, 130, heart|pregnancy
Log Flume, 100, 4, 0,
Pirate Swing, 110, 5, 120, pregnancy
Mini Mine Train, 90, 3, 0,
Gravity Spiral, 130, 8, 125, heart|pregnancy"""

RIDE_NAMES = ["Thunder Loop", "Kiddie Carousel", "Wild Mouse", "Sky Drop", "Log Flume",
              "Pirate Swing", "Mini Mine Train", "Gravity Spiral", "Twister", "Cyclone",
              "Rapid River", "Dragon Dash", "Star Flyer", "Velocity", "Ghost Screamer",
              "Splash Falls", "Hurricane", "Tornado", "Mega Drop", "Sky Screamer",
              "Lightning Loop", "Thunderbolt", "Wild Rapids", "Aqua Adventure", "Firestorm",
              "Blazing Trail", "Mystic Mountain", "Phantom Flyer", "Cosmic Coaster", "Cobra Curve"]

# colour of each card state in the animation
STATE_COLOURS = {
    "idle": "#e5e7eb",      # not involved right now
    "left": "#bfdbfe",      # left half of the current merge
    "right": "#e9d5ff",     # right half of the current merge
    "compare": "#fde047",   # the two rides being compared
    "merged": "#bbf7d0",    # already placed in order
}
LEGEND = [("idle", "Not involved"), ("left", "Left half"), ("right", "Right half"),
          ("compare", "Being compared"), ("merged", "Placed in order")]

#---input validation---
def parse_rides(text):
    """Parse the input text into a list of rides (dicts) and a list of error messages."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return [], ["Please enter at least one ride."]
    if len(lines) > MAX_RIDES:
        return [], [f"Too many rides provided. Maximum allowed is {MAX_RIDES}."]

    rides, errors = [], []
    for n, line in enumerate(lines, start=1):
        parts = [p.strip() for p in line.split(",")]
        if len(parts) not in (3, 5):
            errors.append(f"Line {n}: Expected 3 or 5 values, got {len(parts)}.")
            continue
        name, height_str, thrill_str = parts[:3]
        if not name:
            errors.append(f"Line {n}: The ride needs a name.")
            continue
        try:
            height = int(height_str)
            thrill = int(thrill_str)
        except ValueError:
            errors.append(f"Line {n}: Height and intensity must be whole numbers.")
            continue
        if not (MIN_CM <= height <= MAX_CM):
            errors.append(f"Line {n}: Height {height} is out of range ({MIN_CM}-{MAX_CM}).")
            continue
        if not (1 <= thrill <= 10):
            errors.append(f"Line {n}: Intensity must be between 1 and 10.")
            continue
            
        max_weight, restrictions = 0, []        # defaults for 3-value lines
        if len(parts) == 5:
            try:
                max_weight = int(parts[3])
            except ValueError:
                errors.append(f"Line {n}: Max weight must be a whole number (0 = no limit).")
                continue
            restrictions = [r.strip().lower() for r in parts[4].split("|") if r.strip()]
            bad = [r for r in restrictions if r not in ALLOWED_RESTRICTIONS]
            if bad:
                errors.append(f"Line {n}: Unknown restriction {bad}. Use heart or pregnancy.")
                continue
        rides.append({"name": name, "height": height, "intensity": thrill,
                      "max_weight": max_weight, "restrictions": restrictions})
    return rides, errors

def parse_heights(text):
    """Turn '120, 95, 160' into a list of numbers. Returns (heights, errors)."""
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if not parts:
        return [], ["Please enter at least one rider height (cm), e.g. 150, 120, 95."]
    heights, errors = [], []
    for p in parts:
        try:
            h = float(p)
        except ValueError:
            errors.append(f"Rider height '{p}' is not a number.")
            continue
        if not MIN_CM <= h <= MAX_CM:
            errors.append(f"Rider height {p} is outside {MIN_CM}-{MAX_CM} cm.")
            continue
        heights.append(h)
    return heights, errors

# ------------------------------------------------------------- Merge Sort
def cells_for(arr, lo, hi, merged, left, i, right, j, compare):
    """Snapshot of the whole list for the animation.
    Inside [lo, hi): merged rides (green), then what is left of each half."""
    cells = [(ride, "idle") for ride in arr[:lo]]
    cells += [(ride, "merged") for ride in merged]
    for idx in range(i, len(left)):
        cells.append((left[idx], "compare" if compare and idx == i else "left"))
    for idx in range(j, len(right)):
        cells.append((right[idx], "compare" if compare and idx == j else "right"))
    cells += [(ride, "idle") for ride in arr[hi:]]
    return cells

def merge_sort(rides, key, field):
    """Sort rides with Merge Sort. Returns (sorted_list, steps).
    Each step is {'cells': [(ride, state), ...], 'msg': text} for the animation.
    `key(ride)` gives the number to sort by."""
    arr = list(rides)       # work on a copy
    steps = []

    def record(cells, msg):
        steps.append({"cells": cells, "msg": msg})

    def merge(lo, mid, hi):
        """Merge the sorted halves arr[lo:mid] and arr[mid:hi]."""
        left, right = arr[lo:mid], arr[mid:hi]
        merged = []
        i = j = 0
        while i < len(left) and j < len(right):          # compare the fronts
            a, b = left[i], right[j]
            if key(a) <= key(b):                          # <= keeps equal rides in order (stable)
                msg = (f"Compare {a['name']} ({a[field]}) with {b['name']} ({b[field]}): "
                       f"{a['name']} goes first.")
                take_left = True
            else:
                msg = (f"Compare {a['name']} ({a[field]}) with {b['name']} ({b[field]}): "
                       f"{b['name']} goes first.")
                take_left = False
            record(cells_for(arr, lo, hi, merged, left, i, right, j, True), msg)
            if take_left:
                merged.append(a)
                i += 1
            else:
                merged.append(b)
                j += 1
        merged += left[i:]                                # one half ran out: copy the rest
        merged += right[j:]
        arr[lo:hi] = merged                               # write the merged block back
        record(cells_for(arr, lo, hi, merged, [], 0, [], 0, False),
               f"Finished merging positions {lo + 1} to {hi}: this block is now in order.")

    def sort(lo, hi):
        if hi - lo <= 1:                                  # 0 or 1 ride is already sorted
            return
        mid = (lo + hi) // 2
        cells = ([(r, "idle") for r in arr[:lo]] + [(r, "left") for r in arr[lo:mid]] +
                 [(r, "right") for r in arr[mid:hi]] + [(r, "idle") for r in arr[hi:]])
        record(cells, f"Split positions {lo + 1} to {hi} into two halves.")
        sort(lo, mid)                                     # sort left half
        sort(mid, hi)                                     # sort right half
        merge(lo, mid, hi)                                # combine them

    sort(0, len(arr))
    return arr, steps
# -------------------------------------------------------------- rendering
def card_html(ride, state):
    return (f"<div style='display:inline-block;margin:4px;padding:8px 10px;border-radius:8px;"
            f"background:{STATE_COLOURS[state]};color:#1a1a1a;border:1px solid #6b7280;"
            f"min-width:110px;font-size:13px;line-height:1.4'>"
            f"<b>{html.escape(ride['name'])}</b><br>Min height: {ride['height']} cm<br>"
            f"Intensity: {ride['intensity']}</div>")

def legend_html():
    chips = "".join(
        f"<span style='display:inline-block;margin:2px 6px 2px 0;padding:3px 8px;border-radius:6px;"
        f"background:{STATE_COLOURS[s]};color:#1a1a1a;border:1px solid #6b7280;font-size:12px'>{label}</span>"
        for s, label in LEGEND)
    return f"<div>{chips}</div>"

def step_html(steps, idx):
    if not steps:
        return "<i>Press 'Sort the rides' to start the simulation.</i>", ""
    idx = max(0, min(int(idx), len(steps) - 1))
    step = steps[idx]
    cards = "".join(card_html(r, s) for r, s in step["cells"])
    return legend_html() + f"<div style='margin-top:8px'>{cards}</div>", \
        f"**Step {idx + 1} of {len(steps)}:** {step['msg']}"

# ------------------------------------------------------------------ AI layer
# The Python code decides (sorting, who can ride). The LLM only explains
# results or helps fill the input boxes. Every answer is checked, and if the
# LLM is missing or contradicts the facts, template text is shown instead.

def call_llm(system, user, max_tokens=400):
    """Ask the LLM (Google Gemini). Returns text, or None if unavailable or failed."""
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai
        from google.genai import types
        #print("check before api is called")
        client = genai.Client(api_key=api_key,
                              http_options=types.HttpOptions(timeout=LLM_TIMEOUT * 1000))
        # max_tokens is not used here: Gemini counts its internal "thinking" against a small
        # limit, which can leave the answer empty. The prompts already ask for short answers.
        #print("api is called successfully")
        reply = client.models.generate_content(
            model=LLM_MODEL, contents=user,
            config=types.GenerateContentConfig(system_instruction=system))
        return (reply.text or "").strip() or None
    except Exception as e:
        print("AI error:", e)
        return None
    

def make_context(sorted_rides, group, sort_by, order):
    """Facts the AI may use. Only the shortest height is shared, no names."""
    rides = [{"name": r["name"], "min_height_cm": r["height"], "intensity": r["intensity"],
              "open_to_whole_group": not blocked_reasons(r, group)} for r in sorted_rides]
    return {"group_limit_cm": group["min_height"], "sorted_by": sort_by, "order": order,
            "open_count": sum(1 for r in rides if r["open_to_whole_group"]),
            "total": len(rides), "rides": rides}

def numbers_in(text):
    return {float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)}

def answer_is_consistent(answer, ctx):
    """Reject answers that contain numbers not in the facts."""
    allowed = numbers_in(json.dumps(ctx)) | {1.0, 2.0, 3.0}
    return numbers_in(answer) <= allowed

def template_explanation(ctx):
    """Plain non-AI explanation used as the fallback."""
    open_rides = [r["name"] for r in ctx["rides"] if r["open_to_whole_group"]]
    closed = [r for r in ctx["rides"] if not r["open_to_whole_group"]]
    text = (f"Your shortest rider is {ctx['group_limit_cm']:g} cm, so "
            f"{ctx['open_count']} of {ctx['total']} rides are open to the whole group")
    text += (": " + ", ".join(open_rides) + ".") if open_rides else "."
    if closed:
        text += " Not open to everyone: " + ", ".join(
            f"{r['name']} (needs {r['min_height_cm']} cm)" for r in closed) + "."
    return text

EXPLAIN_SYSTEM = (
    "You help families at an amusement park. You will receive JSON facts computed by a program. "
    "Explain the results in 3 to 5 friendly sentences. Use ONLY the facts given. Do not change "
    "which rides are open, do not invent numbers, and do not give medical advice. "
    "Mention that ride staff have the final say on height checks.")

def explain_results(ctx):
    if not ctx:
        return "Press **Sort the rides** first, then ask for an explanation."
    answer = call_llm(EXPLAIN_SYSTEM, json.dumps(ctx))
    if answer and answer_is_consistent(answer, ctx):
        return "**AI explanation**\n\n" + answer
    return "**Summary** (AI not available, showing the standard explanation)\n\n" + template_explanation(ctx)

ASK_SYSTEM = (
    "You are a ride guide. Answer the visitor's question using ONLY the JSON facts given. "
    "If the facts do not contain the answer, say you do not know. Keep it under 4 sentences. "
    "Never give medical advice; for health questions tell them to ask a doctor or ride staff.")

def ask_guide(ctx, question):
    if not ctx:
        return "Press **Sort the rides** first so I have results to talk about."
    if not question or not question.strip():
        return "Type a question first, for example: *Which is the most intense ride my group can go on?*"
    prompt = "FACTS:\n" + json.dumps(ctx) + "\n\nQUESTION:\n" + question.strip()[:300]
    answer = call_llm(ASK_SYSTEM, prompt)
    if answer and answer_is_consistent(answer, ctx):
        return answer
    return ("The AI guide is not available right now. Here is the standard summary:\n\n"
            + template_explanation(ctx))

PARSE_SYSTEM = (
    "Convert the user's description into JSON with exactly two keys. "
    "\"rides_text\": one ride per line as `name, minimum height in cm, intensity 1-10` (whole numbers, "
    "intensity 1 = gentle, 10 = extreme). \"heights_text\": rider heights in cm, comma separated. "
    "Return ONLY the JSON object, nothing else. Use null for a key if the description does not contain it.")

def nl_to_inputs(description, current_rides, current_heights):
    """Plain-English description -> the two input boxes (validated by your parsers)."""
    if not description or not description.strip():
        return current_rides, current_heights, "Describe your group and/or rides first."
    raw = call_llm(PARSE_SYSTEM, description.strip()[:800], max_tokens=600)
    if raw is None:
        return current_rides, current_heights, "AI is not available. Please fill the boxes by hand."
    match = re.search(r"\{.*\}", raw, re.S)
    try:
        data = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        data = {}
    rides_text, heights_text = data.get("rides_text"), data.get("heights_text")
    notes = []
    if rides_text:
        _, errs = parse_rides(str(rides_text))
        if errs:
            notes.append("Ride list rejected by the validator: " + "; ".join(errs))
            rides_text = None
    if heights_text:
        _, errs = parse_heights(str(heights_text))
        if errs:
            notes.append("Heights rejected by the validator: " + "; ".join(errs))
            heights_text = None
    if not rides_text and not heights_text:
        return current_rides, current_heights, " ".join(notes) or "I could not find rides or heights in that description."
    if rides_text: notes.append("Ride list filled in.")
    if heights_text: notes.append("Heights filled in.")
    notes.append("Please check the boxes, then press **Sort the rides**.")
    return (rides_text or current_rides), (heights_text or current_heights), " ".join(notes)

def blocked_reasons(ride, group):
    """Return a list of reasons the group can't ride. Empty list = everyone can ride."""
    reasons = []
    if ride["height"] > group["min_height"]:
        reasons.append(f"needs {ride['height']} cm")
    if ride["max_weight"] and group["weight"] > ride["max_weight"]:
        reasons.append(f"weight limit {ride['max_weight']} kg")
    if group["heart"] and "heart" in ride["restrictions"]:
        reasons.append("not recommended with a heart condition")
    if group["pregnant"] and "pregnancy" in ride["restrictions"]:
        reasons.append("not recommended during pregnancy")
    return reasons

def results_html(sorted_rides, group):
    rows = ""
    td = "<td style='color:#1a1a1a'>"
    for rank, ride in enumerate(sorted_rides, start=1):
        reasons = blocked_reasons(ride, group)
        ok = not reasons
        bg = "#bbf7d0" if ok else "#fecaca"
        verdict = "Yes, everyone can ride" if ok else "No: " + html.escape(", ".join(reasons))
        weight = f"{ride['max_weight']} kg" if ride["max_weight"] else "-"
        notes = html.escape(", ".join(ride["restrictions"])) or "-"
        rows += (f"<tr style='background:{bg}'>{td}{rank}</td>{td}{html.escape(ride['name'])}</td>"
                 f"{td}{ride['height']}</td>{td}{ride['intensity']}</td>{td}{weight}</td>"
                 f"{td}{notes}</td>{td}{verdict}</td></tr>")
    head = ("<tr style='background:#374151;color:#fff'><th>Order</th><th>Ride</th>"
            "<th>Min height (cm)</th><th>Intensity</th><th>Max weight</th>"
            "<th>Restrictions</th><th>Can your group ride?</th></tr>")
    return (f"<table style='width:100%;border-collapse:collapse;text-align:left' cellpadding='6'>"
            f"{head}{rows}</table>")
# ------------------------------------------------------------ app actions
def run(rides_text, heights_text, weight, health, sort_by, order):
    empty = ("", "", [], gr.Slider(minimum=0, maximum=1, value=0, step=1), "", "", None)
    rides, ride_errors = parse_rides(rides_text)
    heights, height_errors = parse_heights(heights_text)
    errors = ride_errors + height_errors
    if weight is not None and not (0 <= weight <= MAX_KG):
        errors.append(f"Rider weight must be between 0 and {MAX_KG} kg (or leave it blank).")
    if errors:
        return ("**Please fix these problems:**\n\n" + "\n".join(f"- {e}" for e in errors),) + empty[1:]

    health = health or []
    group = {"min_height": min(heights),       # the shortest rider limits the whole group
             "weight": weight or 0,            # heaviest rider (0 = not given)
             "heart": "Heart condition" in health,
             "pregnant": "Pregnancy" in health}

    field = "height" if sort_by == "Minimum height" else "intensity"
    sign = -1 if order == "High to low" else 1
    sorted_rides, steps = merge_sort(rides, lambda r: sign * r[field], field)

    allowed = sum(1 for r in sorted_rides if not blocked_reasons(r, group))
    n = len(sorted_rides)
    summary = (f"Sorted **{n} ride{'s' if n != 1 else ''}** by **{sort_by.lower()}** ({order.lower()}) "
               f"using Merge Sort in {len(steps)} steps.\n\n"
               f"Your shortest rider is **{group['min_height']:g} cm**, so the group limit is "
               f"{group['min_height']:g} cm: **{allowed} of {n}** "
               f"ride{'s are' if n != 1 else ' is'} open to everyone.")
    if n == 1:
        summary += "\n\n(Only one ride was entered, so there was nothing to reorder.)"
    first_html, first_msg = step_html(steps, 0)
    slider = gr.Slider(minimum=0, maximum=max(len(steps) - 1, 1), value=0, step=1)
    ctx = make_context(sorted_rides, group, sort_by, order)
    return summary, results_html(sorted_rides, group), steps, slider, first_html, first_msg, ctx

def show_step(steps, idx):
    return step_html(steps, idx)

def random_rides():
    names = random.sample(RIDE_NAMES, 8)
    return "\n".join(f"{n}, {random.randrange(80, 150, 5)}, {random.randint(1, 10)}" for n in names)

# -------------------------------------------------------------------- UI
with gr.Blocks(title="Merge & Scream: Coaster Picker") as demo:
    gr.Markdown(
        "# Merge & Scream: Coaster Picker\n"
        "Find the coasters your whole group can ride. **How to use:** (1) edit the ride list, "
        "one ride per line as `name, minimum height (cm), intensity (1-10)`; (2) type everyone's "
        "height in cm, separated by commas; (3) choose what to sort by and press **Sort the rides**; "
        "(4) drag the step slider to watch Merge Sort work.")
    with gr.Row():
        with gr.Column():
            rides_box = gr.Textbox(label="Rides (name, minimum height in cm, intensity 1-10)",
                                   value=SAMPLE_RIDES, lines=9)
            random_btn = gr.Button("Generate random rides")
        with gr.Column():
            heights_box = gr.Textbox(label="Group heights in cm (comma separated)",
                                     value="150, 120, 105")
            weight_box = gr.Number(label="Heaviest rider's weight in kg (optional)", value=None)
            health_box = gr.CheckboxGroup(["Heart condition", "Pregnancy"],
                                          label="Does anyone in the group have...")
            sort_by = gr.Radio(["Minimum height", "Intensity"], value="Minimum height",
                               label="Sort rides by")
            order = gr.Radio(["Low to high", "High to low"], value="Low to high", label="Order")
            sort_btn = gr.Button("Sort the rides", variant="primary")
    summary_out = gr.Markdown()
    gr.Markdown("### Merge Sort simulation")
    steps_state = gr.State([])
    ctx_state = gr.State(None)
    step_slider = gr.Slider(minimum=0, maximum=1, value=0, step=1, label="Step")
    step_msg = gr.Markdown()
    step_out = gr.HTML()
    gr.Markdown("### Final ranking")
    results_out = gr.HTML()

    
    # ---- AI assistant (optional) ----
    with gr.Accordion("AI assistant (optional)", open=False):
        gr.Markdown(
            "The sorting and the height check are done by the program, not the AI. The AI only "
            "explains the results or helps fill in the boxes. Only ride facts and the group's "
            "shortest height are sent to it, never names. If no AI key is set, standard text is shown.")
        explain_btn = gr.Button("Explain my results in plain language")
        explain_out = gr.Markdown()
        question_box = gr.Textbox(label="Ask the ride guide",
                                  placeholder="Which is the most intense ride my group can go on?")
        ask_btn = gr.Button("Ask")
        answer_out = gr.Markdown()
        nl_box = gr.Textbox(label="Or describe your group and rides in your own words",
                            placeholder="We are a family with kids 95 cm and 120 cm and a parent 170 cm. "
                                        "We want to try a gentle log flume (100 cm) and a big drop ride (140 cm).",
                            lines=3)
        nl_btn = gr.Button("Fill the boxes for me")
        nl_msg = gr.Markdown()

        sort_btn.click(run, [rides_box, heights_box, weight_box, health_box, sort_by, order],
                   [summary_out, results_out, steps_state, step_slider, step_out, step_msg, ctx_state])
    step_slider.input(show_step, [steps_state, step_slider], [step_out, step_msg])
    random_btn.click(random_rides, None, rides_box)
    explain_btn.click(explain_results, [ctx_state], [explain_out])
    ask_btn.click(ask_guide, [ctx_state, question_box], [answer_out])
    nl_btn.click(nl_to_inputs, [nl_box, rides_box, heights_box], [rides_box, heights_box, nl_msg])
if __name__ == "__main__":
    port = os.environ.get("PORT")          # Render sets PORT; locally it is not set
    if port:
        demo.launch(server_name="0.0.0.0", server_port=int(port))
    else:
        demo.launch()



