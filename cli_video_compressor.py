# import cv2
# import numpy as np
# import os
# import json
# import sys
# from pathlib import Path
# from typing import List, Tuple, Dict

# def extract_frames(video_path: str, resize_to: Tuple[int, int] = (100, 100)) -> List[np.ndarray]:
#     cap = cv2.VideoCapture(str(video_path))
#     if not cap.isOpened():
#         print(f"[Error] Cannot open video: {video_path}")
#         return []

#     frames = []
#     while cap.isOpened():
#         ret, frame = cap.read()
#         if not ret:
#             break
#         # frame = cv2.resize(frame, resize_to)
#         if resize_to is not None:
#             frame = cv2.resize(frame, resize_to)
#         frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#         frames.append(frame)
#     cap.release()
#     return frames

# def build_pixel_table(frames: List[np.ndarray]) -> Tuple[Dict[Tuple[int, int, int], int], Dict[int, Tuple[int, int, int]], List[List[int]], Tuple[int, int]]:
#     pixel_to_id = {}
#     id_to_pixel = {}
#     frame_signatures = []
#     next_id = 0
#     height, width, _ = frames[0].shape

#     for frame in frames:
#         signature = []
#         for row in frame:
#             for pixel in row:
#                 key = tuple(pixel)
#                 if key not in pixel_to_id:
#                     pixel_to_id[key] = next_id
#                     id_to_pixel[next_id] = key
#                     next_id += 1
#                 signature.append(pixel_to_id[key])
#         frame_signatures.append(signature)
#     return pixel_to_id, id_to_pixel, frame_signatures, (width, height)

# def save_compressed_data(output_dir: Path, pixel_table: Dict[int, Tuple[int, int, int]], frame_signatures: List[List[int]], metadata: dict):
#     output_dir.mkdir(parents=True, exist_ok=True)
#     np.save(output_dir / "pixel_table.npy", pixel_table)
#     for idx, sig in enumerate(frame_signatures):
#         np.save(output_dir / f"signature_{idx:04d}.npy", sig)
#     with open(output_dir / "metadata.json", "w") as f:
#         json.dump(metadata, f)

# # def compress_video_file(video_path: Path, dest_dir: Path, resize_to=(100, 100)):
# def compress_video_file(video_path: Path, dest_dir: Path, resize_to=None):

#     print(f"Processing {video_path.name}...")
#     frames = extract_frames(video_path, resize_to)
#     if not frames:
#         print(f"[Warning] Skipped empty or unreadable video: {video_path.name}")
#         return

#     p2id, id2p, signatures, size = build_pixel_table(frames)
#     output_dir = (dest_dir / video_path.stem).resolve()
#     metadata = {
#         "frame_size": size,
#         "fps": 5,
#         "frame_count": len(signatures),
#         "source_filename": video_path.name
#     }
#     save_compressed_data(output_dir, id2p, signatures, metadata)
#     print(f"[OK] Compressed {video_path.name} into {output_dir}")

# def main(source_folder: str, destination_folder: str):
#     src = Path(source_folder).resolve()
#     dest = Path(destination_folder).resolve()
#     if not src.exists() or not src.is_dir():
#         print(f"[Error] Source folder not found: {src}")
#         return
#     dest.mkdir(parents=True, exist_ok=True)

#     video_files = list(src.glob("*.mp4"))
#     if not video_files:
#         print(f"[Warning] No MP4 files found in {src}")
#         return

#     for video in video_files:
#         compress_video_file(video, dest)

# if __name__ == "__main__":
#     if len(sys.argv) != 3:
#         print("Usage: python video_compressor.py <source_folder> <destination_folder>")
#         sys.exit(1)
#     main(sys.argv[1], sys.argv[2])
