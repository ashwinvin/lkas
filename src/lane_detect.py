import typing
from ultralytics import YOLO
import torch
import abc


class Detector(abc.ABCMeta):
    @abc.abstractmethod
    def process(self, raw_image: bytes, height: int, width: int) -> typing.Any:
        pass


class YOLOLaneDetector(Detector):
    def __init__(self) -> None:
        self.model = YOLO("yolo11s-seg.pt")

    def process_frame(self, image: bytes, height: int, width: int):
        array = torch.frombuffer(image, dtype=torch.uint8)
        array = array.reshape((height, width, 4))
        array = array[:, :, :3]
        array = array.flip((0, 1, 2)).permute(2, 0, 1).unsqueeze(0).float()
        array = array / 255.0
        return array

    def process(self, raw_image: bytes, height: int, width: int):
        image = self.process_frame(raw_image, height, width)
        results = self.model(image)
        return results
