from typing import Any
from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str = Field(..., description="Unique node identifier in graph (entity_id or evidence_id)")
    label: str = Field(..., description="Display label (canonical name or filename)")
    type: str = Field(..., description="Node classification label (PERSON, PHONE, EMAIL, EVIDENCE, etc.)")
    properties: dict[str, Any] = Field(default_factory=dict, description="Node property dictionary")


class GraphEdge(BaseModel):
    id: str = Field(..., description="Unique edge identifier in graph")
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    type: str = Field(..., description="Relationship type label (CONNECTED_TO, TRANSFERRED_TO, etc.)")
    properties: dict[str, Any] = Field(default_factory=dict, description="Edge provenance & metadata dictionary")


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class PathResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    path_length: int = Field(..., description="Total number of edges in shortest path")


class GraphProjectionResponse(BaseModel):
    nodes_created: int
    nodes_updated: int
    relationships_created: int
    relationships_updated: int
    evidence_projected: int
    duration_ms: float
    projection_status: str


class GraphStatsResponse(BaseModel):
    node_count: int
    relationship_count: int
    entity_count: int
    evidence_count: int
    relationship_types: list[str]
    entity_types: list[str]
    is_stale: bool = Field(default=False, description="True if PostgreSQL has newer entities/evidence than projected in Neo4j")
