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



## Problem Breakdown & Computational Thinking

(You can add a flowchart and write the four pillars of computational thinking briefly in bullets)

## Steps to Run

## Hugging Face Link

## Author & AI Acknowledgment
