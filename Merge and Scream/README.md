# Algorithm Name

Merge and Scream:

A group wants to know which coasters everyone in it is allowed to ride. Each ride has a minimum height, an intensity score (1 to 10), an optional maximum rider weight, and optional restrictions (heart condition, pregnancy). The user enters the ride list and the group's details, chooses to sort by minimum height or intensity, and the app puts the rides in order and marks which ones the whole group can ride, with the reason when they can't.

Data used: the sample rides are invented for this project. They are not from a real theme park, and the limits are examples only. Users can edit the list, or press Generate random rides, so the app is not tied to one example.

Input data types (stated explicitly):

Rides: a Python list of dicts, each with name (str), height (int, cm), intensity (int, 1-10), max_weight (int, kg, 0 = no limit) and restrictions (list of str).

Group heights: a list of numbers (cm). The shortest rider sets the group limit.

Optional heaviest rider weight (kg) and two tick boxes (heart condition, pregnancy).

Chosen Algorithm: Merge Sort, written by hand in app.py (no sorted(), list.sort() or other sorting library calls anywhere in the app).

Why it fits this problem and data

The task is to put a list of numbers in order, and Merge Sort does that in O(n log n) time for any input, so the speed doesn't depend on a lucky or unlucky starting order.
It is stable: rides with the same height or intensity keep their original order, which makes ties predictable for the user.

It is easy to show step by step: the list is split in halves, and then pairs of sorted halves are merged by repeatedly comparing their front items. That gives clear moments to highlight (the split, each comparison, each finished merge).Quick Sort was not chosen because its worst case is O(n²) and it is not stable by default.

Assumptions and preconditions:

The list does not have to be sorted beforehand. Merge Sort works on any order.Every ride needs a name and a valid number for the field being sorted. 

The app checks this before sorting:blank list, wrong number of values, empty name height outside 30-250 cm, intensity outside 1-10max weight not a whole number or outside 0-300 kg unknown restriction word (only heart and pregnancy are allowed)

rider heights that are not numbers or are out of range
more than 30 rides (keeps the animation readable)
Any problem shows a list of messages saying which line to fix, and nothing is sorted until the input is valid.

What the user sees during the simulation:

Colour	Meaning
Grey	Ride not involved in the current step
Blue	Ride in the left half being merged
Purple	Ride in the right half being merged
Yellow	The two rides being compared right now (the smaller one goes next)
Green	Ride already placed in order in the current merge

A text line under the Step slider explains each step in words, for example "Compare Log Flume (100) with Wild Mouse (107): Log Flume goes first." Dragging the slider moves through every split, comparison and merge. At the end, a ranked table shows each ride in sorted order. Green rows mean the whole group can ride, and red rows give the reason it can't (too short, over the weight limit, or a health restriction).


## Demo video/gif/screenshot of test

![Ride list input](demo-1.png)

![Group heights and sort options](demo-2.png)

![Sorted results table](demo-3.png)

![AI assistant: explanation and ride guide](demo-4.png)

![Full app with weight and health options](demo-5.png)

## Problem Breakdown & Computational Thinking

flowchart TD
  ```mermaid
flowchart TD
    A([Start]) --> B["Input: ride list, group heights, weight, health boxes, sort field, order"]
    B --> C["Press Sort the rides"]
    C --> D{"Input valid?"}
    D -- No --> E["Output: helpful error messages"]
    E --> B
    D -- Yes --> F["Merge Sort: split the list into halves until each piece has 0 or 1 ride"]
    F --> G["Merge two sorted halves: compare front rides, take the smaller, record each step"]
    G --> H{"More merges left?"}
    H -- Yes --> G
    H -- No --> I["Check each ride against the group: height, weight, health"]
    I --> J["Output: step-by-step animation, ranked table, summary"]
    J --> K([End])
```

## Steps to Run

Install Python 3 and open a terminal in the project folder.

Install the requirements (requirements.txt lists gradio):
pip install -r requirements.txt

Start the app:
python app.py

Open the link it prints (usually http://127.0.0.1:7860) in your browser.


Using the app:

Edit the ride list, one ride per line: name, minimum height (cm), intensity (1-10), max weight (kg, 0 = no limit), restrictions. The last two values are optional, and restrictions are separated by | (for example heart|pregnancy).

Enter the heights of everyone in the group, separated by commas.
Optionally enter the heaviest rider's weight and tick any health boxes.

Choose what to sort by and the order, then press Sort the rides.
Drag the Step slider to watch Merge Sort work.

Optional AI Assistant: The app includes an optional AI assistant that uses Google’s Gemini API. It can explain the sorted results in plain language, answer questions about them, and fill in the input boxes from a description typed in everyday words. The sorting, the height checks, and the group safety rules are always done by the program itself, not the AI, and the AI’s answers are checked against those results before they are shown. The Gemini API key is not stored in the code or in this repository. It is read from an environment variable named GEMINI_API_KEY, kept separately on the machine or hosting service running the app. If no key is set, or if the AI call fails, the app shows a standard text explanation instead, so every other feature works without it. Only ride details and the group’s shortest height are sent to the AI. No names, weights, or health details are shared.


## Hugging Face Link

https://merge-and-scream-1.onrender.com

## Author & AI Acknowledgment

 I used an AI assistant (Claude, by Anthropic) within the limits allowed for the assignment. It helped me plan the approach, draft the Merge Sort and Gradio interface code, suggest validation rules and test cases, draft this README, and troubleshoot errors while deploying on GitHub and Render. I chose the problem, merged and edited the code in my own app.py, added the weight and health options, added the optional AI assistant section, ran the test cases, took the screenshots, and deployed the app. I reviewed the code and can explain how the Merge Sort works. The Merge Sort is implemented in app.py and does not use sorted(), list.sort(), or any other sorting library.
