from typing import Any
from pydantic import BaseModel, Field


class EntityMetricItem(BaseModel):
    entity_id: str = Field(..., description="Canonical entity ID")
    canonical_name: str = Field(..., description="Display label for canonical entity")
    entity_type: str = Field(..., description="Entity subtype label (PERSON, PHONE, EMAIL, etc.)")
    score: float = Field(..., description="Computed metric score")
    rank: int = Field(..., description="Rank position (1-based)")
    explanation: str = Field("", description="Deterministic explanation of metric result")


class DegreeCentralityItem(BaseModel):
    entity_id: str = Field(..., description="Canonical entity ID")
    canonical_name: str = Field(..., description="Display label for canonical entity")
    entity_type: str = Field(..., description="Entity subtype label")
    degree: int = Field(..., description="Total degree (connections)")
    in_degree: int = Field(0, description="Incoming connection count")
    out_degree: int = Field(0, description="Outgoing connection count")
    rank: int = Field(..., description="Rank position (1-based)")
    explanation: str = Field("", description="Deterministic explanation of degree result")


class CommunityMemberItem(BaseModel):
    entity_id: str = Field(..., description="Entity ID")
    canonical_name: str = Field(..., description="Entity name")
    entity_type: str = Field(..., description="Entity subtype label")


class CommunityItem(BaseModel):
    community_id: int = Field(..., description="Cluster identifier")
    member_count: int = Field(..., description="Total entities in community")
    representative_entities: list[CommunityMemberItem] = Field(
        default_factory=list, description="Top central representative entities in community"
    )
    entity_type_counts: dict[str, int] = Field(
        default_factory=dict, description="Breakdown of entity types in cluster"
    )
    dominant_relationships: list[str] = Field(
        default_factory=list, description="Dominant relationship types within cluster"
    )
    internal_relationship_count: int = Field(0, description="Count of internal relationships")
    explanation: str = Field("", description="Deterministic summary of cluster structure")


class HighValueTransferItem(BaseModel):
    source_entity_id: str
    source_name: str
    target_entity_id: str
    target_name: str
    amount: float
    timestamp: str | None = None
    evidence_id: str | None = None
    explanation: str = Field("Potentially noteworthy high-value transfer pattern.")


class RepeatedTransferItem(BaseModel):
    source_entity_id: str
    source_name: str
    target_entity_id: str
    target_name: str
    transaction_count: int
    total_amount: float
    first_seen: str | None = None
    last_seen: str | None = None
    explanation: str = Field("Potentially noteworthy repeated transfer pattern.")


class RapidChainItem(BaseModel):
    source_entity_id: str
    source_name: str
    middle_entity_id: str
    middle_name: str
    target_entity_id: str
    target_name: str
    time_window_hours: float
    first_timestamp: str | None = None
    second_timestamp: str | None = None
    explanation: str = Field("Potentially noteworthy rapid transfer chain pattern.")


class FanPatternItem(BaseModel):
    hub_entity_id: str
    hub_name: str
    hub_type: str
    connected_entity_count: int
    total_amount: float
    connected_entities: list[dict[str, Any]] = Field(default_factory=list)
    explanation: str = Field("Potentially noteworthy fan pattern detected.")


class TransactionPatternsResponse(BaseModel):
    high_value_transfers: list[HighValueTransferItem] = Field(default_factory=list)
    repeated_transfers: list[RepeatedTransferItem] = Field(default_factory=list)
    rapid_chains: list[RapidChainItem] = Field(default_factory=list)
    fan_in: list[FanPatternItem] = Field(default_factory=list)
    fan_out: list[FanPatternItem] = Field(default_factory=list)


class TimelineDataPoint(BaseModel):
    date: str = Field(..., description="ISO Date string (YYYY-MM-DD)")
    event_count: int = Field(..., description="Count of events/relationships on this date")
    relationship_counts: dict[str, int] = Field(
        default_factory=dict, description="Breakdown by relationship type"
    )


class TimelineAnalyticsResponse(BaseModel):
    first_observed: str | None = None
    last_observed: str | None = None
    total_activity_count: int = 0
    daily_timeline: list[TimelineDataPoint] = Field(default_factory=list)
    relationship_type_breakdown: dict[str, int] = Field(default_factory=dict)


class EntityAnalyticsDetailResponse(BaseModel):
    entity_id: str
    canonical_name: str
    entity_type: str
    pagerank_score: float = 0.0
    pagerank_rank: int = 0
    degree: int = 0
    in_degree: int = 0
    out_degree: int = 0
    betweenness_score: float = 0.0
    betweenness_rank: int = 0
    community_id: int | None = None
    community_size: int | None = None
    neighbor_count: int = 0
    relationship_counts: dict[str, int] = Field(default_factory=dict)
    activity_summary: dict[str, Any] = Field(default_factory=dict)


class AnalyticsOverviewResponse(BaseModel):
    node_count: int = 0
    relationship_count: int = 0
    community_count: int = 0
    top_pagerank_entities: list[EntityMetricItem] = Field(default_factory=list)
    top_degree_entities: list[DegreeCentralityItem] = Field(default_factory=list)
    top_betweenness_entities: list[EntityMetricItem] = Field(default_factory=list)
    transaction_summary: dict[str, Any] = Field(default_factory=dict)
    timeline_summary: dict[str, Any] = Field(default_factory=dict)
    analytics_engine: str = Field(..., description="neo4j-gds or networkx-fallback")
    is_stale: bool = Field(False, description="True if PostgreSQL has newer data than Neo4j")
    generated_at: str
