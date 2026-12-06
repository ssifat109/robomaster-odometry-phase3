"""Read 720p robot video and detect printed AprilTag 36h11 IDs 1-3."""
import math
import queue
import threading
import time
from datetime import datetime


class AprilTagCamera:
    def __init__(self, camera, alpha_px=905, video_writer=None, target_fps=15):
        import cv2
        self.camera = camera
        self.alpha_px = alpha_px
        self.video_writer = video_writer
        self.target_fps = target_fps
        self.detector = cv2.aruco.ArucoDetector(
            cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11),
            cv2.aruco.DetectorParameters())
        self.queue = queue.Queue(maxsize=512)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.error = None

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join(timeout=2)

    def _loop(self):
        last_processed = 0.0
        while not self.stop_event.is_set():
            try:
                frame = self.camera.read_cv2_image(timeout=1, strategy="newest")
                if frame is None:
                    continue
                now = time.monotonic()
                if now - last_processed < 1.0 / self.target_fps:
                    continue
                last_processed = now
                corners, ids, _ = self.detector.detectMarkers(frame)
                if self.video_writer is not None:
                    import cv2
                    annotated = frame.copy()
                    stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    cv2.rectangle(annotated, (8, 8), (325, 76), (15, 16, 25), -1)
                    cv2.putText(annotated, "ROBOT CAMERA  " + stamp, (17, 36),
                                cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 1, cv2.LINE_AA)
                    cv2.putText(annotated, "AprilTag 36h11 | 15 fps", (17, 61),
                                cv2.FONT_HERSHEY_SIMPLEX, .55, (85, 213, 250), 1, cv2.LINE_AA)
                    self.video_writer.write(annotated)
                if ids is None:
                    continue
                angles = {}
                for points, marker_id in zip(corners, ids.flatten()):
                    tag = int(marker_id)
                    if tag in (1, 2, 3):
                        u = float(points.reshape(4, 2)[:, 0].mean())
                        angles[tag] = math.atan2(frame.shape[1] / 2 - u, self.alpha_px * frame.shape[1] / 1280)
                if angles:
                    try:
                        self.queue.put_nowait((now, angles))
                    except queue.Full:
                        self.queue.get_nowait()
                        self.queue.put_nowait((now, angles))
            except queue.Empty:
                continue
            except Exception as exc:
                self.error = exc
                return
