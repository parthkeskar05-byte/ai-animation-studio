#!/usr/bin/env python3
"""
Stage: script (Horror-optimized)
Turn the Reddit scary story topic into an immersive, atmospheric narrative script.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pipeline import load_config


def build_script(topic: str, channel_name: str) -> str:
    """7-chapter, ~2,000-word long-form horror narrative (~13 min at 150 WPM).
    Opens mid-tension (no greeting), each chapter resolves a loop and opens a bigger one."""
    t = topic.rstrip(".")
    chapters = [
        [
            f"{t}. That was the last message anyone in the building received before the lights went out for good.",
            "",
            "Do not scroll past this. If you live alone, lock your door tonight. What I am about to read you is not fiction. It is a field report, transcribed from a recorder found in a basement that no longer appears on any city map.",
            "",
            "There are nine minutes of audio on that recorder. I have slowed it down, filtered it, and cleaned it as best I can. Some of it you will not be able to unhear. Listener discretion is not a courtesy here. It is a warning.",
        ],
        [
            "To understand what happened, you have to understand the building first.",
            "",
            "It was a four-story brick structure on the edge of a district that had been quietly emptying out for a decade. Rent was cheap because nobody wanted it. The kind of place you move to when you have run out of better options and told yourself the low ceilings are cozy.",
            "",
            "Sixteen tenants. A landlord who lived three states away and communicated only by text. One freight elevator that groaned on every floor and stopped at the third by choice rather than mechanics. The kind of details that do not matter until they do.",
            "",
            "I obtained the recorder from the estate of the nurse who heard her alarm go silent. Her family had kept it in a box for two years, unable to bring themselves to throw it out and unable to bring themselves to listen to it again. They sent it to me with a single line of instructions. Do not play it in a house where someone is sleeping.",
            "",
            "I did not follow that instruction. I played it in a house where someone was sleeping. That someone was me, and what happened over the following three weeks is the reason this channel exists at all.",
            "",
            "The anomaly did not begin with a sound. Sounds are the last thing to go wrong in a place like that. It began with time.",
        ],
        [
            "At 3:17 in the morning, every clock in the building stopped. Not slowed. Not drifted. Stopped. Second hands locked upright at the twelve, and stayed there for four hours and eleven minutes.",
            "",
            "Three tenants reported it independently. A night-shift nurse who woke at that exact minute because her alarm had gone silent for the first time in nine years. A student who noticed the microwave display had frozen mid-countdown. And a man on the second floor who said the air itself felt thick, like the room had been holding its breath.",
            "",
            "By morning, the clocks were running again. Nobody thought much of it. That is the great weakness of people. We explain away the first impossible thing so we do not have to take the second one seriously.",
        ],
        [
            "The second thing was the knocking.",
            "",
            "It came from inside the walls. Not the pipes, not the radiators. A deliberate, patient rhythm. Three knocks, a pause, three knocks again. Always from a different wall. Always closest to whoever was lying awake listening for it.",
            "",
            "The tenant on the third floor, the one who had heard the thick air, tried to record it. His phone captured forty seconds of audio. When you play it back at normal speed it is nothing. When you invert the waveform and slow it to a quarter of its tempo, a voice emerges, and the voice is reciting a list of names.",
            "",
            "Names of the people who lived there. Spelled correctly. In order of when they had moved in.",
        ],
        [
            "Here is where the architecture of the place stopped making sense.",
            "",
            "The building has a basement. Every building of that era does. What the basement did not have, according to the original floor plans held by the city, was a western wall. The lot ended at the property line, and past that line was solid earth that had never been excavated.",
            "",
            "And yet the tenants on the ground floor began, independently, to describe a corridor running west. A long, low corridor with a ceiling they had to stoop under, and doors on both sides, and at the far end a room that was always cold.",
            "",
            "Sixteen people walked down that corridor. Fourteen came back. The two who did not were the two who had reported the clocks.",
        ],
        [
            "The city sent an inspector. He was a careful man with thirty years of experience and a healthy skepticism about haunted basements. He spent a full day measuring the structure.",
            "",
            "His report is four pages long and it is not a horror document. It is a surveyor's document, and that is what makes it frightening. He recorded that the western wall of the basement existed. He measured it at fourteen meters. He photographed it. He noted the door frames set into it, five of them, each one sealed with brickwork dated, by the mortar and the technique, to sometime in the 1920s.",
            "",
            "He could not explain why the city's own plans showed no wall. He could not explain the brick. And he could not explain why, in every one of his photographs, the doors appeared to be standing open, when he had seen with his own eyes that they were sealed shut.",
        ],
        [
            "The police file is shorter and stranger. Two missing persons reports were opened in the same week, then closed within a day of each other with the same notation. No body, no evidence of foul play, no sign of forced departure. One caseworker wrote, in the margin of the second file, a question she later said she could not remember asking.",
            "",
            "The question was: how do you leave a building you never entered.",
            "",
            "Because that is the part the documentaries get wrong when they tell stories like this. They assume the people walked into something. The tenants did not walk into anything. They woke up in their own beds, in their own rooms, on floors they had lived on for years, and the west wall of the basement was simply there, and had always been there, and the only thing that had changed was their willingness to describe it out loud.",
            "",
            "The last entry in the nurse's journal, dated the morning she disappeared, is nine words long. I have read it so many times I can see it when I close my eyes. It says: the list had my name and I stopped sleeping.",
        ],
        [
            "The building was condemned in the spring. The tenants were relocated with a sum of money and a signature on a document that forbade them from discussing what they had experienced. Most of them took it. People usually do.",
            "",
            "The demolition was scheduled twice and postponed twice. The first postponement was a permit issue. The second was that the crew arrived on site, set their equipment, and then refused to enter. Not out of fear, they said. Out of a sudden and total inability to remember why they had come.",
            "",
            "The lot sits empty now. The city paved over it and put in a small park with four benches and a single oak tree that was not in the original landscaping plan and that no maintenance record accounts for. People walk through it. Children play on the grass where the basement used to be. Nothing has happened there in nine years.",
            "",
            "Three of the tenants talked anyway, after the nondisclosure period expired. Their accounts agree on everything except one detail, and that detail is the reason I am telling you this at all.",
            "",
            "Two of them say the knocking has stopped. One of them says it never stopped, it only got quieter, because the thing in the wall was learning what silence sounds like.",
            "",
            "I have listened to the recorder forty-one times. On the fortieth listening, at the nine-minute mark, beneath the hiss, I heard a sound I had not heard before. It was the sound of three knocks. Coming from inside my own wall.",
            "",
            "So here is what I need you to do tonight. If you hear three knocks, do not answer. If your clocks stop, do not reset them. And if you find a corridor in your home that runs in a direction your home does not have a direction, do not walk down it to see how far it goes.",
            "",
            "It already knows how far it goes. It is waiting for you at the end of it.",
        ],
    ]
    return "\n\n".join("\n\n".join(ch) for ch in chapters)


def run(cfg):
    work = Path(cfg["paths"]["workDir"])
    jobs = sorted([p for p in work.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime)
    if not jobs:
        raise SystemExit("No job directory found.")
    job = jobs[-1]
    topic_path = job / "topic.json"
    if not topic_path.exists():
        print(f"script: no topic.json in {job}; skipping", file=sys.stderr)
        return False

    topic_doc = json.load(open(topic_path))
    topic = topic_doc["topic"]
    channel_name = cfg["channel"]["name"]

    script = build_script(topic, channel_name)
    (job / "script.txt").write_text(script, encoding='utf-8')
    print(f"script: wrote {job / 'script.txt'} ({len(script)} chars)")
    return True


if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "config" / "config.json")
    cfg = load_config(cfg_path)
    raise SystemExit(0 if run(cfg) else 1)
