#!/usr/bin/env python3
"""Produce Brave Heart, Kind Voice paper-cut kids video with VO + captions."""

from __future__ import annotations

import asyncio
import json
import subprocess
import textwrap
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent
SCENES = ROOT / "scenes"
AUDIO = ROOT / "audio"
BUILD = ROOT / "build"
CAPTIONS = ROOT / "captions"
OUT = ROOT / "Brave-Heart-Kind-Voice.mp4"

for d in (AUDIO, BUILD, CAPTIONS):
    d.mkdir(parents=True, exist_ok=True)

# Warm AU narrator; kid voices. An (girl) spoken as "Anne".
VOICES = {
    "narrator": "en-AU-NatashaNeural",
    "an": "en-GB-MaisieNeural",
    "alyssa": "en-US-EmmaNeural",
    "maya": "en-US-AnaNeural",
    "leo": "en-GB-ThomasNeural",
    "teacher": "en-US-JennyNeural",  # warm adult, distinct from AU narrator
    "classmate": "en-GB-LibbyNeural",
}

# Spoken "An" -> "Anne" for TTS; captions keep the spelling "An".
def speak_text(caption: str) -> str:
    out = caption.replace("An's", "Anne's")
    parts = []
    i = 0
    while i < len(out):
        if out.startswith("An", i) and (i == 0 or not out[i - 1].isalpha()) and (
            i + 2 >= len(out) or not out[i + 2].isalpha()
        ):
            parts.append("Anne")
            i += 2
        else:
            parts.append(out[i])
            i += 1
    return "".join(parts)


# (id, speaker, caption_text, image, rate, pitch)
# Slightly slower narration to land nearer 4–5 minutes.
LINES = [
    ("t01", "narrator", "Brave Heart, Kind Voice. When a best friend isn't being fair.", "00-title.jpg", "-8%", "+0Hz"),
    ("t02", "narrator", "Meet An and Alyssa. They are best friends in Prep! An has a very big, kind heart. She loves sharing and wants everyone to be happy.", "01-chalk.jpg", "-8%", "+0Hz"),
    ("t03", "narrator", "Most days, An and Alyssa have fun. But sometimes, Alyssa likes to be the boss of everything—and sometimes, Alyssa can be mean.", "01-chalk.jpg", "-8%", "+0Hz"),
    ("t04", "an", "Alyssa, can I have a turn with the blue chalk now?", "01-chalk.jpg", "-5%", "+10Hz"),
    ("t05", "alyssa", "No! I'm using it. Actually, I don't even want to play with you anymore today, An. Go away!", "02-mean.jpg", "+0%", "+0Hz"),
    ("t06", "narrator", "Ouch. An's kind heart feels heavy and sad. Because An is quiet and gentle, she doesn't like fighting. She wonders, Did I do something wrong? Why is my best friend being mean?", "03-sad.jpg", "-10%", "+0Hz"),
    ("t07", "narrator", "An decides to be polite and walk away. She sees Maya and Leo playing near the sandpit.", "04-approach.jpg", "-8%", "+0Hz"),
    ("t08", "an", "Hi Maya, hi Leo... can I play with you?", "04-approach.jpg", "-5%", "+5Hz"),
    ("t09", "alyssa", "No! Don't play with An! Come play with me instead! Nobody play with An!", "05-block.jpg", "+5%", "+5Hz"),
    ("t10", "narrator", "Oh no. Look at what Alyssa is doing now. Not only did Alyssa say she didn't want to play with An, she is trying to pull other kids away so An has nobody left.", "05-block.jpg", "-8%", "+0Hz"),
    ("t11", "narrator", "An feels her tummy tighten up. She feels lonely and small. When you have a quiet, kind heart, it can feel really scary when someone tries to turn everyone against you.", "06-lonely.jpg", "-10%", "+0Hz"),
    ("t12", "narrator", "Even though An is quiet, An is not powerless. An remembers three things.", "07-heart.jpg", "-8%", "+0Hz"),
    ("t13", "narrator", "One: It is not An's fault. When someone acts mean, that is their mistake, not An's.", "07-heart.jpg", "-8%", "+0Hz"),
    ("t14", "narrator", "Two: Alyssa is not the boss of everyone. Nobody gets to decide who everyone else is friends with!", "07-heart.jpg", "-5%", "+0Hz"),
    ("t15", "narrator", "Three: Quiet kids can get big help. An doesn't have to yell or argue with Alyssa. She has a Quiet Brave Plan!", "07-heart.jpg", "-5%", "+0Hz"),
    ("t16", "narrator", "Watch what An does instead of standing there feeling sad.", "05-block.jpg", "-8%", "+0Hz"),
    ("t17", "narrator", "Step one: Walk away with a calm face.", "08-walkaway.jpg", "-8%", "+0Hz"),
    ("t18", "an", "That's not kind. I'm going to get help.", "08-walkaway.jpg", "-8%", "+5Hz"),
    ("t19", "narrator", "An doesn't argue with Alyssa. She simply turns around and walks away with her head held high.", "08-walkaway.jpg", "-8%", "+0Hz"),
    ("t20", "narrator", "Step two: Tell a yard-duty teacher right away.", "09-teacher.jpg", "-8%", "+0Hz"),
    ("t21", "an", "Excuse me, Ms. Sarah. Alyssa is telling everyone not to play with me. Can you please help me find someone to play with?", "09-teacher.jpg", "-5%", "+5Hz"),
    ("t22", "teacher", "Thank you so much for telling me, An. You did the right thing! No one is allowed to tell other kids not to play with you. Come with me—let's find a fun game!", "09-teacher.jpg", "-5%", "-5Hz"),
    ("t23", "narrator", "Ms. Sarah walks An over to another part of the playground where classmates are playing a game.", "10-join.jpg", "-8%", "+0Hz"),
    ("t24", "teacher", "Hi friends! An would love to join your game. Can she play with you?", "10-join.jpg", "-5%", "-5Hz"),
    ("t25", "classmate", "Yes! Come sit next to me, An! Here, you can have a turn first!", "10-join.jpg", "+5%", "+15Hz"),
    ("t26", "an", "Thank you!", "11-happy.jpg", "+5%", "+15Hz"),
    ("t27", "narrator", "Look at An now! She didn't have to be loud, and she didn't have to be mean back. She used her Quiet Brave Plan, asked a teacher for help, and found kind friends who were happy to share.", "11-happy.jpg", "-8%", "+0Hz"),
    ("t28", "narrator", "Remember, An, having a gentle, kind heart is a wonderful thing. If Alyssa—or anyone else—is ever mean and tries to stop other kids from playing with you:", "12-recap.jpg", "-8%", "+0Hz"),
    ("t29", "narrator", "Don't argue—just turn and walk away.", "12-recap.jpg", "-8%", "+0Hz"),
    ("t30", "narrator", "Remember—you did nothing wrong, and Alyssa isn't the boss of the playground.", "12-recap.jpg", "-8%", "+0Hz"),
    ("t31", "narrator", "Tell a teacher right away. Say, Someone is telling everyone not to play with me. Can you help me?", "12-recap.jpg", "-8%", "+0Hz"),
    ("t32", "narrator", "Because you deserve friends who are always kind to you!", "13-end.jpg", "-8%", "+0Hz"),
]


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


async def synthesize_one(line: tuple) -> Path:
    lid, speaker, text, _image, rate, pitch = line
    out = AUDIO / f"{lid}_{speaker}.mp3"
    if out.exists() and out.stat().st_size > 0:
        return out
    communicate = edge_tts.Communicate(
        speak_text(text),  # "An" spoken as "Anne"
        VOICES[speaker],
        rate=rate,
        pitch=pitch,
    )
    await communicate.save(str(out))
    return out


async def synthesize_all() -> None:
    await asyncio.gather(*(synthesize_one(line) for line in LINES))


def srt_timestamp(seconds: float) -> str:
    if seconds < 0:
        seconds = 0
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


FONTS_DIR = ROOT / "fonts"
# Comic Neue Bold — rounded kids/storybook look (Vooks-ish)
CAPTION_FONT = "Comic Neue"


def wrap_caption(text: str, width: int = 28) -> str:
    return "\n".join(textwrap.wrap(text, width=width)) or text


# Hand-tuned Vooks-style story beats (short, punchy, never a subtitle wall).
PHRASE_OVERRIDES: dict[str, list[str]] = {
    "t01": ["Brave Heart, Kind Voice", "When a best friend isn't being fair"],
    "t02": ["Meet An and Alyssa!", "Best friends in Prep", "An has a big, kind heart"],
    "t03": ["Most days are fun…", "But sometimes Alyssa is bossy", "And sometimes… mean"],
    "t04": ["Alyssa…", "Can I have a turn?", "With the blue chalk?"],
    "t05": ["No!", "I don't want to play with you", "Go away, An!"],
    "t06": ["Ouch.", "An's kind heart feels heavy", "Did I do something wrong?"],
    "t07": ["An walks away politely", "Maya and Leo are playing"],
    "t08": ["Hi Maya, hi Leo…", "Can I play with you?"],
    "t09": ["Don't play with An!", "Come play with me!", "Nobody play with An!"],
    "t10": ["Oh no…", "Alyssa is pulling kids away", "So An has nobody left"],
    "t11": ["An feels lonely and small", "That feels really scary"],
    "t12": ["An is quiet…", "But not powerless!", "Three things to remember"],
    "t13": ["One!", "It is NOT An's fault"],
    "t14": ["Two!", "Alyssa is not the boss"],
    "t15": ["Three!", "Quiet kids can get big help", "Quiet Brave Plan!"],
    "t16": ["Watch what An does…"],
    "t17": ["Step 1", "Walk away with a calm face"],
    "t18": ["That's not kind", "I'm going to get help"],
    "t19": ["No arguing", "Head held high"],
    "t20": ["Step 2", "Tell a teacher right away"],
    "t21": ["Excuse me, Ms. Sarah", "Alyssa is telling everyone", "not to play with me"],
    "t22": ["You did the right thing, An!", "Let's find a fun game"],
    "t23": ["Ms. Sarah helps An", "Find kind friends"],
    "t24": ["An would love to join!", "Can she play with you?"],
    "t25": ["Yes!", "Come sit next to me, An!", "You can go first!"],
    "t26": ["Thank you!"],
    "t27": ["Look at An now!", "Quiet Brave Plan worked", "Kind friends who share"],
    "t28": ["Gentle hearts are wonderful", "If someone turns kids away…"],
    "t29": ["Don't argue", "Just walk away"],
    "t30": ["You did nothing wrong", "Alyssa isn't the boss"],
    "t31": ["Tell a teacher", '"Can you help me?"'],
    "t32": ["You deserve kind friends!"],
}


def chunk_story_phrases(text: str, speaker: str, line_id: str | None = None) -> list[str]:
    """Short Vooks-style on-screen phrases (prefer curated beats)."""
    if line_id and line_id in PHRASE_OVERRIDES:
        return list(PHRASE_OVERRIDES[line_id])

    text = " ".join(text.split())
    parts: list[str] = []
    current = ""
    for ch in text:
        current += ch
        if ch in ".!?":
            parts.append(current.strip())
            current = ""
    if current.strip():
        parts.append(current.strip())

    pieces: list[str] = []
    max_words = 6
    max_chars = 36

    for part in parts:
        words = part.split()
        if len(words) <= max_words and len(part) <= max_chars:
            pieces.append(part)
            continue
        bucket: list[str] = []
        for w in words:
            trial = bucket + [w]
            if len(trial) > max_words or len(" ".join(trial)) > max_chars:
                if bucket:
                    pieces.append(" ".join(bucket))
                bucket = [w]
            else:
                bucket = trial
        if bucket:
            pieces.append(" ".join(bucket))

    # Pull trailing orphans (1–2 words) back into previous phrase
    merged: list[str] = []
    for p in pieces:
        if merged and len(p.split()) <= 2:
            merged[-1] = f"{merged[-1]} {p}".strip()
        else:
            merged.append(p)
    return merged or [text]


def format_vooks_line(phrase: str) -> str:
    """Keep most phrases as one bold story line; wrap only when needed."""
    phrase = phrase.strip()
    words = phrase.split()
    if len(phrase) <= 26 or len(words) <= 5:
        return phrase
    mid = (len(words) + 1) // 2
    return r"\N".join([" ".join(words[:mid]), " ".join(words[mid:])])


def build_timeline() -> list[dict]:
    timeline = []
    t = 0.0
    gap = 0.45  # breath between lines for calmer 4–5 min pacing
    title_hold = 1.0
    end_hold = 1.8

    for i, line in enumerate(LINES):
        lid, speaker, text, image, _rate, _pitch = line
        audio = AUDIO / f"{lid}_{speaker}.mp3"
        dur = ffprobe_duration(audio)
        # Slight holds on title / ending cards for readability
        extra_before = title_hold if i == 0 else 0.0
        extra_after = end_hold if i == len(LINES) - 1 else 0.0
        start = t + extra_before
        end = start + dur + extra_after
        timeline.append(
            {
                "id": lid,
                "speaker": speaker,
                "text": text,
                "image": image,
                "audio": str(audio),
                "start": start,
                "end": end,
                "audio_start": start,
                "audio_dur": dur,
            }
        )
        t = end + gap
    return timeline


def phrase_windows(item: dict) -> list[tuple[float, float, str]]:
    """Distribute short phrases across a spoken line's time window."""
    phrases = chunk_story_phrases(item["text"], item["speaker"], item["id"])
    start = item["start"]
    # Prefer syncing to spoken audio
    span = max(item["audio_dur"], 0.4)
    weights = [max(len(p.split()), 1) for p in phrases]
    total_w = sum(weights)
    cursor = start
    windows = []
    for i, (phrase, w) in enumerate(zip(phrases, weights)):
        share = span * (w / total_w)
        dur = max(0.85, share)
        if i == len(phrases) - 1:
            end = start + span
        else:
            end = min(start + span, cursor + dur)
            remaining_slots = len(phrases) - i - 1
            max_end = start + span - remaining_slots * 0.6
            end = min(end, max(cursor + 0.6, max_end))
        if end <= cursor:
            end = cursor + 0.6
        windows.append((cursor, end, phrase))
        cursor = end
    return windows


def write_srt(timeline: list[dict]) -> Path:
    srt_path = CAPTIONS / "fair-play.srt"
    chunks = []
    n = 1
    for item in timeline:
        for start, end, phrase in phrase_windows(item):
            chunks.append(
                f"{n}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n"
                f"{wrap_caption(phrase, width=28)}\n"
            )
            n += 1
    srt_path.write_text("\n".join(chunks), encoding="utf-8")
    return srt_path


def write_ass(timeline: list[dict]) -> Path:
    """Vooks-style kinetic story text: big outlined phrases in open sky space."""
    ass_path = CAPTIONS / "fair-play.ass"
    # No boxes — thick outline + soft shadow like storybook kinetic type.
    # Align 8 = top-center (empty sky above characters). Colours: &HAABBGGRR
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes
Title: Brave Heart Kind Voice Vooks-style captions

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narrator,{CAPTION_FONT},88,&H00FFFFFF,&H000000FF,&H00402818,&H90000000,-1,0,0,0,100,100,1.5,0,1,8,5,8,160,160,56,1
Style: An,{CAPTION_FONT},104,&H00C8FFE8,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Alyssa,{CAPTION_FONT},104,&H00E0D0FF,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Leo,{CAPTION_FONT},104,&H00B8F0FF,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Maya,{CAPTION_FONT},104,&H00F0D8FF,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Teacher,{CAPTION_FONT},96,&H00FFE8C0,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,1.5,0,1,9,5,8,160,160,52,1
Style: Classmate,{CAPTION_FONT},104,&H00D8FFF0,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Title,{CAPTION_FONT},112,&H00FFF0D0,&H000000FF,&H00301810,&H90000000,-1,0,0,0,100,100,2.5,0,1,11,6,8,180,180,70,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def ass_time(seconds: float) -> str:
        if seconds < 0:
            seconds = 0
        cs = int(round(seconds * 100))
        h, rem = divmod(cs, 360000)
        m, rem = divmod(rem, 6000)
        s, cs = divmod(rem, 100)
        return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"

    style_map = {
        "narrator": "Narrator",
        "an": "An",
        "alyssa": "Alyssa",
        "leo": "Leo",
        "maya": "Maya",
        "teacher": "Teacher",
        "classmate": "Classmate",
    }
    events = []
    for item in timeline:
        style = style_map.get(item["speaker"], "Narrator")
        if item["id"] == "t01":
            style = "Title"
        for start, end, phrase in phrase_windows(item):
            body = format_vooks_line(phrase)
            body = body.replace("{", r"\{").replace("}", r"\}")
            # Bounce pop-in like kids story apps / Vooks kinetic type
            if item["speaker"] == "narrator" and item["id"] != "t01":
                tags = (
                    r"{\fad(90,80)\fscx80\fscy80\t(0,140,\fscx108\fscy108)"
                    r"\t(140,240,\fscx100\fscy100)}"
                )
            else:
                tags = (
                    r"{\fad(60,70)\fscx55\fscy55\t(0,140,\fscx118\fscy118)"
                    r"\t(140,250,\fscx100\fscy100)}"
                )
            events.append(
                f"Dialogue: 0,{ass_time(start)},{ass_time(end)},{style},,0,0,0,,{tags}{body}"
            )
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return ass_path


def make_silent(path: Path, duration: float) -> None:
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=stereo",
            "-t",
            f"{duration:.3f}",
            "-c:a",
            "mp3",
            str(path),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def concat_audio(timeline: list[dict], total_dur: float) -> Path:
    """Build a full-length mixed audio track aligned to timeline."""
    # Convert each clip to wav with padding via adelay is complex; use concat of
    # silence + clip pieces instead.
    parts_dir = BUILD / "audio_parts"
    parts_dir.mkdir(exist_ok=True)
    list_file = BUILD / "audio_concat.txt"
    entries = []
    cursor = 0.0
    part_i = 0

    for item in timeline:
        # silence until this line's audio_start
        gap = item["audio_start"] - cursor
        if gap > 0.01:
            sil = parts_dir / f"sil_{part_i:03d}.mp3"
            make_silent(sil, gap)
            entries.append(sil)
            part_i += 1
            cursor += gap
        # the spoken line
        clip = Path(item["audio"])
        # normalize to stereo 44100
        norm = parts_dir / f"clip_{part_i:03d}.mp3"
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(clip),
                "-ar",
                "44100",
                "-ac",
                "2",
                "-c:a",
                "mp3",
                "-q:a",
                "2",
                str(norm),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        entries.append(norm)
        part_i += 1
        cursor = item["audio_start"] + item["audio_dur"]

    # trailing silence to total
    if total_dur - cursor > 0.05:
        sil = parts_dir / f"sil_{part_i:03d}.mp3"
        make_silent(sil, total_dur - cursor)
        entries.append(sil)

    list_file.write_text(
        "".join(f"file '{p}'\n" for p in entries),
        encoding="utf-8",
    )
    out = BUILD / "full_audio.mp3"
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-c:a",
            "mp3",
            "-q:a",
            "2",
            str(out),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out


def build_video_segments(timeline: list[dict]) -> Path:
    """Create one video segment per line (still image + duration), then concat."""
    segs_dir = BUILD / "segs"
    segs_dir.mkdir(exist_ok=True)
    concat_list = BUILD / "video_concat.txt"
    paths = []

    for i, item in enumerate(timeline):
        dur = item["end"] - item["start"]
        img = SCENES / item["image"]
        seg = segs_dir / f"seg_{i:03d}.mp4"
        # Ken Burns-ish subtle zoom for presence
        # zoom from 1.0 to 1.04 over duration
        frames = max(int(dur * 30), 2)
        vf = (
            f"scale=1920:1080:force_original_aspect_ratio=increase,"
            f"crop=1920:1080,"
            f"zoompan=z='min(1.04,1+0.04*on/{frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,"
            f"format=yuv420p"
        )
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(img),
                "-t",
                f"{dur:.3f}",
                "-vf",
                vf,
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                str(seg),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        paths.append(seg)

    # Also include gaps between segments? Timeline already includes extra holds
    # inside segment durations; gaps between end and next start need fillers.
    # Rebuild with gap segments for accuracy.
    paths = []
    concat_entries = []
    for i, item in enumerate(timeline):
        # gap before this item (from previous end)
        if i == 0:
            pre_gap = item["start"]
        else:
            pre_gap = item["start"] - timeline[i - 1]["end"]
        if pre_gap > 0.05:
            # hold previous image (or title for first)
            hold_img = SCENES / (timeline[i - 1]["image"] if i > 0 else item["image"])
            gap_seg = segs_dir / f"gap_{i:03d}.mp4"
            subprocess.check_call(
                [
                    "ffmpeg",
                    "-y",
                    "-loop",
                    "1",
                    "-i",
                    str(hold_img),
                    "-t",
                    f"{pre_gap:.3f}",
                    "-vf",
                    "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,format=yuv420p",
                    "-r",
                    "30",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "20",
                    str(gap_seg),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            concat_entries.append(gap_seg)

        dur = item["end"] - item["start"]
        img = SCENES / item["image"]
        seg = segs_dir / f"seg_{i:03d}.mp4"
        frames = max(int(dur * 30), 2)
        vf = (
            f"scale=1920:1080:force_original_aspect_ratio=increase,"
            f"crop=1920:1080,"
            f"zoompan=z='min(1.05,1+0.05*on/{frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,"
            f"format=yuv420p"
        )
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-i",
                str(img),
                "-vf",
                vf,
                "-frames:v",
                str(frames),
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                str(seg),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        concat_entries.append(seg)

    concat_list.write_text(
        "".join(f"file '{p}'\n" for p in concat_entries),
        encoding="utf-8",
    )
    video_path = BUILD / "video_no_audio.mp4"
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(video_path),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return video_path


def mux_and_caption(video: Path, audio: Path, ass: Path) -> Path:
    # Escape path for ass filter; fontsdir loads Comic Neue for Vooks-style type
    ass_esc = str(ass).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    fonts_esc = str(FONTS_DIR).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    tmp = BUILD / "final_tmp.mp4"
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-vf",
            f"ass={ass_esc}:fontsdir={fonts_esc}",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(tmp),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    OUT.write_bytes(tmp.read_bytes()) if False else None
    subprocess.check_call(["cp", str(tmp), str(OUT)])
    # also copy to artifacts
    artifacts = Path("/opt/cursor/artifacts/Brave-Heart-Kind-Voice.mp4")
    subprocess.check_call(["cp", str(OUT), str(artifacts)])
    return OUT


def main() -> None:
    print("Synthesizing voiceover…")
    asyncio.run(synthesize_all())
    print("Building timeline…")
    timeline = build_timeline()
    (BUILD / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    total = timeline[-1]["end"] + 0.5
    print(f"Total ~{total:.1f}s ({total/60:.2f} min)")
    srt = write_srt(timeline)
    ass = write_ass(timeline)
    print(f"Captions: {srt}, {ass}")
    print("Building audio…")
    audio = concat_audio(timeline, total)
    print("Building video segments…")
    video = build_video_segments(timeline)
    print("Muxing + burning captions…")
    out = mux_and_caption(video, audio, ass)
    dur = ffprobe_duration(out)
    print(f"Done: {out} ({dur:.1f}s)")


if __name__ == "__main__":
    main()
