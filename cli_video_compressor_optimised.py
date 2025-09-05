import cv2
import numpy as np
import json
import sys
import time
from pathlib import Path
from typing import Dict, Tuple
from tqdm import tqdm

def compress_video_file(video_path: Path, dest_dir: Path, resize_to=None):
    print(f"\nProcessing {video_path.name}...")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"[Error] Cannot open video: {video_path}")
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = int(cap.get(cv2.CAP_PROP_FPS)) or 5

    pixel_to_id: Dict[Tuple[int, int, int], int] = {}
    id_to_pixel: Dict[int, Tuple[int, int, int]] = {}
    next_id = 0

    output_dir = (dest_dir / video_path.stem).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    frame_signatures = []
    processed_frames = 0
    start_time = time.time()

    # tqdm progress bar
    with tqdm(total=total_frames, desc=f"Compressing {video_path.name}", unit="frame") as pbar:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if resize_to is not None:
                frame = cv2.resize(frame, resize_to)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            height, width, _ = frame.shape
            signature = []
            for row in frame:
                for pixel in row:
                    key = tuple(pixel)
                    if key not in pixel_to_id:
                        pixel_to_id[key] = next_id
                        id_to_pixel[next_id] = key
                        next_id += 1
                    signature.append(pixel_to_id[key])
            frame_signatures.append(signature)

            processed_frames += 1
            pbar.update(1)

    cap.release()
    elapsed = time.time() - start_time
    print(f"\nEncoding done in {elapsed:.1f} seconds. Saving data...")

    # Sauvegarde
    np.save(output_dir / "pixel_table.npy", id_to_pixel)
    for idx, sig in enumerate(frame_signatures):
        np.save(output_dir / f"signature_{idx:04d}.npy", sig)

    metadata = {
        "frame_size": (width, height),
        "fps": fps,
        "frame_count": len(frame_signatures),
        "source_filename": video_path.name
    }
    with open(output_dir / "metadata.json", "w") as f:
        json.dump(metadata, f)

    print(f"[OK] Compressed {video_path.name} into {output_dir}")

def main(source_folder: str, destination_folder: str):
    src = Path(source_folder).resolve()
    dest = Path(destination_folder).resolve()
    if not src.exists() or not src.is_dir():
        print(f"[Error] Source folder not found: {src}")
        return
    dest.mkdir(parents=True, exist_ok=True)

    video_files = list(src.glob("*.mp4"))
    if not video_files:
        print(f"[Warning] No MP4 files found in {src}")
        return

    for video in video_files:
        compress_video_file(video, dest)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python video_compressor.py <source_folder> <destination_folder>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
