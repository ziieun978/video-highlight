import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw


def hms(sec):
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def frame_diffs(video_path, step):
    # 영상을 읽어 step 프레임마다 직전 샘플과의 평균 밝기 차이를 (초, 변화량, 프레임)으로 돌려준다
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise SystemExit(f"영상을 열 수 없습니다: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    prev = None
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (21, 21), 0)
            if prev is not None:
                yield idx / fps, float(cv2.absdiff(prev, gray).mean()), frame
            prev = gray
        idx += 1
    cap.release()


def detect_events(samples, threshold):
    # 임계값을 연속으로 넘는 샘플을 이벤트 하나로 묶고, 변화량이 가장 큰 프레임을 대표로 남긴다
    events, cur = [], None
    for sec, diff, frame in samples:
        if diff >= threshold:
            if cur is None:
                cur = {"start": sec, "end": sec, "peak": diff, "peak_sec": sec, "frame": frame}
            else:
                cur["end"] = sec
                if diff > cur["peak"]:
                    cur.update(peak=diff, peak_sec=sec, frame=frame)
        elif cur is not None:
            events.append(cur)
            cur = None
    if cur is not None:
        events.append(cur)
    return events


def make_grid(events, path, thumb_w=240, cols=4):
    # 이벤트 대표 프레임을 가로 cols장씩 이어 붙이고, 각 썸네일에 시각을 적는다
    thumbs = []
    for e in events:
        img = Image.fromarray(cv2.cvtColor(e["frame"], cv2.COLOR_BGR2RGB))
        img = img.resize((thumb_w, int(img.height * thumb_w / img.width)))
        ImageDraw.Draw(img).text((6, 6), hms(e["peak_sec"]), fill="yellow")
        thumbs.append(img)
    th = thumbs[0].height
    rows = (len(thumbs) + cols - 1) // cols
    grid = Image.new("RGB", (thumb_w * min(cols, len(thumbs)), th * rows))
    for i, img in enumerate(thumbs):
        grid.paste(img, (i % cols * thumb_w, i // cols * th))
    grid.save(path)


def write_notes(events, path, video_name):
    lines = [f"# {video_name} 하이라이트", "", "| 시각 | 구간 | 변화량 |", "|---|---|---|"]
    for e in events:
        lines.append(f"| {hms(e['peak_sec'])} | {hms(e['start'])}~{hms(e['end'])} | {e['peak']:.1f} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="영상에서 변화가 큰 구간의 프레임 저장")
    parser.add_argument("video")
    parser.add_argument("--threshold", type=float, default=8, help="이벤트로 볼 변화량 (기본 8)")
    parser.add_argument("--step", type=int, default=5, help="N프레임마다 비교")
    parser.add_argument("--out", default="output", help="결과 저장 폴더")
    parser.add_argument("--max-frames", type=int, default=12, help="저장할 최대 이벤트 수")
    args = parser.parse_args()

    events = detect_events(frame_diffs(args.video, args.step), args.threshold)
    # 너무 많으면 변화량이 큰 순서대로 자르고, 다시 시간순으로 정렬한다
    events = sorted(sorted(events, key=lambda e: -e["peak"])[: args.max_frames], key=lambda e: e["start"])

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for n, e in enumerate(events, 1):
        path = out / f"frame_{n:02d}_{e['peak_sec']:.1f}s.jpg"
        cv2.imwrite(str(path), e["frame"])
        print(f"{n:02d}  {e['start']:.1f}s~{e['end']:.1f}s  peak={e['peak']:.1f}  -> {path.name}")
    if events:
        make_grid(events, out / "grid.jpg")
        write_notes(events, out / "notes.md", Path(args.video).name)
    print(f"이벤트 {len(events)}개 저장: {out}")


if __name__ == "__main__":
    main()
