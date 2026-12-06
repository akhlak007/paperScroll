"""Structured Storyboard schema compiled deterministically into reel.v1 JSON."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from .pipeline import StrictModel

ALLOWED_COMPONENTS = (
    "neuralNetwork",
    "transformerAttention",
    "roboticArm",
    "algorithmSteps",
    "functionGraph",
    "barChart",
    "flowchart",
    "visionPipeline",
    "matrixTransform",
    "dataFlow",
)

ComponentName = Literal[
    "neuralNetwork",
    "transformerAttention",
    "roboticArm",
    "algorithmSteps",
    "functionGraph",
    "barChart",
    "flowchart",
    "visionPipeline",
    "matrixTransform",
    "dataFlow",
]

TransitionName = Literal["fade", "slideUp", "zoom"]


class ComponentParams(StrictModel):
    """Flat cross-runtime component parameters; scene validation selects the subset."""

    layers: list[int] | None = Field(default=None, min_length=2, max_length=6)
    tokens: list[str] | None = Field(default=None, min_length=2, max_length=6)
    reach: float | None = Field(default=None, ge=0.2, le=1.0)
    lift: float | None = Field(default=None, ge=0.2, le=1.0)
    labels: list[str] | None = Field(default=None, min_length=2, max_length=8)
    function: Literal["sin", "quadratic", "sigmoid"] | None = None
    values: list[float] | None = Field(default=None, min_length=2, max_length=8)
    value_labels: list[str] | None = Field(default=None, min_length=2, max_length=8)
    stages: list[str] | None = Field(default=None, min_length=2, max_length=6)
    rotation_degrees: float | None = Field(default=None, ge=-90.0, le=90.0)
    scale: float | None = Field(default=None, ge=0.4, le=1.8)
    nodes: list[str] | None = Field(default=None, min_length=3, max_length=8)


_PARAM_FIELDS: dict[str, frozenset[str]] = {
    "neuralNetwork": frozenset({"layers", "labels"}),
    "transformerAttention": frozenset({"tokens", "labels"}),
    "roboticArm": frozenset({"reach", "lift", "labels"}),
    "algorithmSteps": frozenset({"labels"}),
    "functionGraph": frozenset({"function", "labels"}),
    "barChart": frozenset({"values", "labels", "value_labels"}),
    "flowchart": frozenset({"labels"}),
    "visionPipeline": frozenset({"stages"}),
    "matrixTransform": frozenset({"rotation_degrees", "scale", "labels"}),
    "dataFlow": frozenset({"nodes"}),
}

_REQUIRED_PARAM_FIELDS: dict[str, frozenset[str]] = {
    "neuralNetwork": frozenset({"layers", "labels"}),
    "transformerAttention": frozenset({"tokens", "labels"}),
    "roboticArm": frozenset({"reach", "lift", "labels"}),
    "algorithmSteps": frozenset({"labels"}),
    "functionGraph": frozenset({"function", "labels"}),
    "barChart": frozenset({"values", "labels", "value_labels"}),
    "flowchart": frozenset({"labels"}),
    "visionPipeline": frozenset({"stages"}),
    "matrixTransform": frozenset({"rotation_degrees", "scale", "labels"}),
    "dataFlow": frozenset({"nodes"}),
}


class StoryboardScene(StrictModel):
    id: str = Field(min_length=1, max_length=24)
    purpose: Literal["hook", "problem", "solution", "mechanism", "result", "limitation"]
    title: str = Field(min_length=1, max_length=48)
    narration: str = Field(min_length=1, max_length=280)
    caption: str = Field(min_length=1, max_length=220)
    component: ComponentName
    component_params: ComponentParams
    accent_color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$", default="#16A89E")
    transition: TransitionName = "fade"
    motion_focus: Literal["highlight", "zoom_in", "pan_right", "draw"] = "highlight"
    claim_ids: list[str] = Field(default_factory=list, max_length=6)
    is_illustrative: bool = False
    duration_share: float = Field(gt=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_component_params(self) -> "StoryboardScene":
        supplied = {
            name
            for name, value in self.component_params.model_dump().items()
            if value is not None
        }
        allowed = _PARAM_FIELDS[self.component]
        required = _REQUIRED_PARAM_FIELDS[self.component]
        unsupported = sorted(supplied - allowed)
        missing = sorted(required - supplied)
        if unsupported:
            raise ValueError(
                f"{self.component} component_params contains unsupported fields: {unsupported}"
            )
        if missing:
            raise ValueError(
                f"{self.component} component_params requires fields: {missing}"
            )
        if self.component == "barChart":
            lengths = {
                len(self.component_params.values or []),
                len(self.component_params.labels or []),
                len(self.component_params.value_labels or []),
            }
            if len(lengths) != 1:
                raise ValueError("barChart values, labels, and value_labels must align")
            values = self.component_params.values or []
            if any(value < 0.0 or value > 1.0 for value in values):
                raise ValueError("barChart values must be normalized within 0..1")
        layers = self.component_params.layers or []
        if any(value < 1 or value > 12 for value in layers):
            raise ValueError("neuralNetwork layers must contain integers within 1..12")
        for field_name in supplied:
            value = getattr(self.component_params, field_name)
            if isinstance(value, list) and any(
                isinstance(item, str) and (not item.strip() or len(item) > 40)
                for item in value
            ):
                raise ValueError(f"{field_name} must contain non-empty labels <= 40 chars")
        return self


class Storyboard(StrictModel):
    paper_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=120)
    subtitle: str = Field(min_length=1, max_length=120)
    duration_ms: int = Field(ge=1000, le=60000)
    scenes: list[StoryboardScene] = Field(min_length=3, max_length=10)
