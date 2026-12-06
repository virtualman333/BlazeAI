from enum import Enum


class Modality(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    MODEL3D = "model3d"
    WORLD = "world"


class Capability(str, Enum):
    TEXT_TO_IMAGE = "text_to_image"
    IMAGE_TO_IMAGE = "image_to_image"
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_TO_VIDEO = "image_to_video"
    TEXT_TO_3D = "text_to_3d"
    IMAGE_TO_3D = "image_to_3d"
    TEXT_GENERATION = "text_generation"
    WORLD_GENERATION = "world_generation"


KIND_TO_CAPABILITY: dict[str, Capability] = {
    "image": Capability.TEXT_TO_IMAGE,
    "video": Capability.TEXT_TO_VIDEO,
    "image3d": Capability.TEXT_TO_3D,
    "agent": Capability.TEXT_GENERATION,
    "world": Capability.WORLD_GENERATION,
    "text": Capability.TEXT_GENERATION,
}


CAPABILITY_TO_MODALITY: dict[Capability, Modality] = {
    Capability.TEXT_TO_IMAGE: Modality.IMAGE,
    Capability.IMAGE_TO_IMAGE: Modality.IMAGE,
    Capability.TEXT_TO_VIDEO: Modality.VIDEO,
    Capability.IMAGE_TO_VIDEO: Modality.VIDEO,
    Capability.TEXT_TO_3D: Modality.MODEL3D,
    Capability.IMAGE_TO_3D: Modality.MODEL3D,
    Capability.TEXT_GENERATION: Modality.TEXT,
    Capability.WORLD_GENERATION: Modality.WORLD,
}
