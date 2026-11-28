#!/usr/bin/env python3
"""Produce The Fair-Play Rule paper-cut kids video with VO + captions."""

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
OUT = ROOT / "The-Fair-Play-Rule-v2.mp4"

for d in (AUDIO, BUILD, CAPTIONS):
    d.mkdir(parents=True, exist_ok=True)

# Warm AU narrator; kid voices. An (girl) spoken as "Anne"; Leo same Prep age.
VOICES = {
    "narrator": "en-AU-NatashaNeural",
    "an": "en-GB-MaisieNeural",  # young girl (An / Anne)
    "alyssa": "en-US-EmmaNeural",  # girl who likes to lead (no crown)
    "leo": "en-GB-ThomasNeural",  # Prep-age boy — higher pitch below
}

# Spoken "An" -> "Anne" for TTS; captions keep the spelling "An".
def speak_text(caption: str) -> str:
    # Order matters: An's before An; word-boundary style replacements.
    out = caption.replace("An's", "Anne's")
    # Replace standalone An (not inside Anne/Alyssa/and/etc.)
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
# rate/pitch as edge-tts strings
LINES = [
    ("t01", "narrator", "The Fair-Play Rule. A story about being a good friend.", "00-title.jpg", "-5%", "+0Hz"),
    ("t02", "narrator", "Meet An and Alyssa. They are best friends in Prep! They love playing together at recess. Today, they are building a giant castle.", "01-building-castle.jpg", "+0%", "+0Hz"),
    ("t03", "an", "Yay! I'm going to put the red block on top!", "01-building-castle.jpg", "+8%", "+15Hz"),
    ("t04", "alyssa", "No, An! Don't touch the red blocks. Only I get the red blocks. You have to go find yellow ones. And I'm the Queen, so you have to do everything I say!", "02-bossy-moment.jpg", "+0%", "+5Hz"),
    ("t05", "narrator", "Uh oh. An really wanted to use the red block. An's tummy feels a little squiggly. An thinks, if I say no, Alyssa might get mad at me. So An just goes along with it.", "02-bossy-moment.jpg", "-5%", "+0Hz"),
    ("t06", "an", "Okay, Alyssa. Whatever you say.", "02-bossy-moment.jpg", "-8%", "-5Hz"),
    ("t07", "narrator", "A little later, An brings back the yellow blocks.", "03-yellow-blocks.jpg", "+0%", "+0Hz"),
    ("t08", "an", "Look, Alyssa! I found the yellow ones!", "03-yellow-blocks.jpg", "+10%", "+15Hz"),
    ("t09", "alyssa", "Actually, you can't play anymore. This is a one-person castle now. Go away!", "03-yellow-blocks.jpg", "+0%", "+0Hz"),
    ("t10", "narrator", "Ouch. That really hurt An's feelings. An feels sad and left out. Sometimes, even best friends forget how to play fair. When a friend is being bossy or leaving you out, what can you do?", "04-left-out.jpg", "-8%", "+0Hz"),
    ("t11", "narrator", "An remembers the Fair-Play Rule: Good friends take turns choosing, and good friends include each other. You don't have to yell, and you don't have to be mean back. You can use a calm, strong voice and walk away!", "05-fairplay-badge.jpg", "+0%", "+0Hz"),
    ("t12", "an", "That's not very fair, Alyssa. If we can't take turns, I'm going to go play with someone else.", "06-calm-voice.jpg", "-5%", "+5Hz"),
    ("t13", "an", "Hi Leo! Can I play with you?", "07-find-leo.jpg", "+5%", "+10Hz"),
    ("t14", "leo", "Sure, An! Do you want to go first, or should I?", "07-find-leo.jpg", "+12%", "+45Hz"),
    ("t15", "an", "Let's take turns!", "08-take-turns.jpg", "+10%", "+15Hz"),
    ("t16", "alyssa", "Hey An... sorry I was being bossy. Can I play with you and Leo?", "09-apology.jpg", "-10%", "-5Hz"),
    ("t17", "an", "Yes! As long as we all share and take turns picking the game.", "09-apology.jpg", "+0%", "+5Hz"),
    ("t18", "alyssa", "Deal!", "10-all-three.jpg", "+5%", "+5Hz"),
    ("t19", "narrator", "Look how happy An is now! Remember, if a friend is being bossy or leaving you out, you have three superpowers.", "10-all-three.jpg", "+0%", "+0Hz"),
    ("t20", "narrator", "One: Use a calm, strong voice. I don't like that. Let's take turns.", "11-recap.jpg", "+0%", "+0Hz"),
    ("t21", "narrator", "Two: Walk away without fighting. I'm going to go play somewhere else.", "11-recap.jpg", "+0%", "+0Hz"),
    ("t22", "narrator", "Three: Find a kind friend who plays fair!", "11-recap.jpg", "+5%", "+0Hz"),
    ("t23", "narrator", "Because your voice matters, too!", "12-end.jpg", "-5%", "+0Hz"),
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
    "t01": ["The Fair-Play Rule", "A story about being a good friend"],
    "t02": [
        "Meet An and Alyssa!",
        "Best friends in Prep",
        "They love playing together",
        "Today… a giant castle!",
    ],
    "t03": ["Yay!", "Red block on top!"],
    "t04": [
        "No, An!",
        "Only I get the red blocks",
        "You find the yellow ones",
        "I'm the Queen!",
        "Do everything I say!",
    ],
    "t05": [
        "Uh oh…",
        "An's tummy feels squiggly",
        "What if Alyssa gets mad?",
        "So An goes along with it",
    ],
    "t06": ["Okay, Alyssa…", "Whatever you say"],
    "t07": ["A little later…", "An brings the yellow blocks"],
    "t08": ["Look, Alyssa!", "I found the yellow ones!"],
    "t09": ["You can't play anymore", "One-person castle!", "Go away!"],
    "t10": [
        "Ouch.",
        "That really hurt",
        "An feels left out",
        "What can you do?",
    ],
    "t11": [
        "The Fair-Play Rule!",
        "Good friends take turns",
        "Good friends include each other",
        "Use a calm, strong voice",
        "Or walk away",
    ],
    "t12": [
        "That's not very fair, Alyssa",
        "If we can't take turns…",
        "I'll play with someone else",
    ],
    "t13": ["Hi Leo!", "Can I play with you?"],
    "t14": ["Sure, An!", "Want to go first?", "Or should I?"],
    "t15": ["Let's take turns!"],
    "t16": ["Hey An…", "Sorry I was being bossy", "Can I play too?"],
    "t17": ["Yes!", "As long as we all share", "And take turns"],
    "t18": ["Deal!"],
    "t19": ["Look how happy An is!", "Three superpowers…"],
    "t20": ["Superpower One!", "A calm, strong voice"],
    "t21": ["Superpower Two!", "Walk away kindly"],
    "t22": ["Superpower Three!", "Find a fair friend!"],
    "t23": ["Your voice matters too!"],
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
    gap = 0.28  # short pause between lines
    title_hold = 0.6
    end_hold = 1.2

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
Title: Fair-Play Rule Vooks-style captions

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narrator,{CAPTION_FONT},88,&H00FFFFFF,&H000000FF,&H00402818,&H90000000,-1,0,0,0,100,100,1.5,0,1,8,5,8,160,160,56,1
Style: An,{CAPTION_FONT},104,&H00C8FFE8,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Alyssa,{CAPTION_FONT},104,&H00E0D0FF,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
Style: Leo,{CAPTION_FONT},104,&H00B8F0FF,&H000000FF,&H00201A10,&H90000000,-1,0,0,0,100,100,2,0,1,10,6,8,160,160,52,1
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
    artifacts = Path("/opt/cursor/artifacts/The-Fair-Play-Rule-v2.mp4")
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
