import argparse
import asyncio
import json
import os
import subprocess
import edge_tts


def get_duration(path: str) -> float:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


async def synthesize_scenes(scenes: list, voice: str, rate: str, audio_dir: str):
    meta = {}
    raw_words = {}

    for sc in scenes:
        sid = sc["id"]
        text = sc["vo_text"]
        mp3_path = os.path.join(audio_dir, f"{sid}.mp3")
        wav_path = os.path.join(audio_dir, f"{sid}.wav")

        communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
        words = []
        with open(mp3_path, "wb") as audio_file:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_file.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append(
                        {
                            "word": chunk["text"],
                            "rel": round(chunk["offset"] / 10_000_000.0, 3),
                            "dur": round(chunk["duration"] / 10_000_000.0, 3),
                        }
                    )

        subprocess.run(
            ["ffmpeg", "-y", "-i", mp3_path, "-ar", "44100", "-ac", "2", wav_path],
            capture_output=True,
            check=True,
        )
        dur = get_duration(wav_path)
        meta[sid] = {"text": text, "wav": f"{sid}.wav", "duration": round(dur, 3)}
        raw_words[sid] = words
        print(f"{sid}: {dur:.3f}s ({len(words)} words) -> {text}")

    return meta, raw_words


def build_timeline_and_mix(scenes: list, meta: dict, raw_words: dict, audio_dir: str):
    timeline = {}
    word_timings = {}
    cursor = 0.0

    for idx, sc in enumerate(scenes):
        sid = sc["id"]
        vo_dur = meta[sid]["duration"]
        vo_start = round(cursor + 0.12, 3)
        vo_end = round(vo_start + vo_dur, 3)
        trans_type = sc.get("trans_type", "end" if idx == len(scenes) - 1 else "push_left")
        trans_dur = float(sc.get("trans_dur", 0.0 if trans_type == "end" else 0.35))
        hold_after = float(sc.get("hold_after", 1.1 if trans_type == "end" else 0.32))

        scene_end = round(vo_end + hold_after, 3)
        timeline[sid] = {
            "scene_start": round(cursor, 3),
            "vo_start": vo_start,
            "vo_end": vo_end,
            "vo_dur": vo_dur,
            "scene_end": scene_end,
            "trans_type": trans_type,
            "trans_dur": trans_dur,
        }
        word_timings[sid] = [
            {
                "word": w["word"],
                "rel": w["rel"],
                "abs": round(vo_start + w["rel"], 3),
                "dur": w["dur"],
            }
            for w in raw_words[sid]
        ]
        step = trans_dur * 0.72 if trans_type == "push_left" else trans_dur
        cursor = round(scene_end + step, 3)

    last_id = scenes[-1]["id"]
    total_dur = timeline[last_id]["scene_end"]
    timeline["_total_duration"] = total_dur

    with open(os.path.join(audio_dir, "vo_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    with open(os.path.join(audio_dir, "scene_timing.json"), "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=2, ensure_ascii=False)
    with open(os.path.join(audio_dir, "word_timings.json"), "w", encoding="utf-8") as f:
        json.dump(word_timings, f, indent=2, ensure_ascii=False)

    inputs = []
    filter_parts = []
    mix_inputs = []
    for idx, sc in enumerate(scenes):
        sid = sc["id"]
        wav_path = os.path.join(audio_dir, meta[sid]["wav"])
        inputs.extend(["-i", wav_path])
        delay_ms = int(round(timeline[sid]["vo_start"] * 1000))
        filter_parts.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms}[a{idx}]")
        mix_inputs.append(f"[a{idx}]")

    filter_complex = (
        ";".join(filter_parts)
        + f";{''.join(mix_inputs)}amix=inputs={len(scenes)}:duration=longest:normalize=0,apad=whole_dur={total_dur}[outa]"
    )

    out_wav = os.path.join(audio_dir, "vo_full.wav")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[outa]",
            "-t",
            str(total_dur),
            "-ar",
            "44100",
            "-ac",
            "2",
            out_wav,
        ],
        check=True,
    )
    print(f"Built {out_wav} ({total_dur:.3f}s)")


def main():
    parser = argparse.ArgumentParser(description="Generate edge-tts VO, word timings, and stitched audio.")
    parser.add_argument("--project-dir", required=True, help="Path to video project directory containing scenes.json")
    args = parser.parse_args()

    project_dir = os.path.abspath(args.project_dir)
    scenes_path = os.path.join(project_dir, "scenes.json")
    audio_dir = os.path.join(project_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    with open(scenes_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    voice = cfg.get("voice", "id-ID-ArdiNeural")
    rate = cfg.get("rate", "+8%")
    scenes = cfg["scenes"]

    meta, raw_words = asyncio.run(synthesize_scenes(scenes, voice, rate, audio_dir))
    build_timeline_and_mix(scenes, meta, raw_words, audio_dir)


if __name__ == "__main__":
    main()
