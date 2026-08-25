export interface EntityMetricItem {
  entity_id: string;
  canonical_name: string;
  entity_type: string;
  score: number;
  rank: number;
  explanation: string;
}

export interface DegreeCentralityItem {
  entity_id: string;
  canonical_name: string;
  entity_type: string;
  degree: number;
  in_degree: number;
  out_degree: number;
  rank: number;
  explanation: string;
}

export interface CommunityMemberItem {
  entity_id: string;
  canonical_name: string;
  entity_type: string;
}

export interface CommunityItem {
  community_id: number;
  member_count: number;
  representative_entities: CommunityMemberItem[];
  entity_type_counts: Record<string, number>;
  dominant_relationships: string[];
  internal_relationship_count: number;
  explanation: string;
}

export interface HighValueTransferItem {
  source_entity_id: string;
  source_name: string;
  target_entity_id: string;
  target_name: string;
  amount: number;
  timestamp?: string;
  evidence_id?: string;
  explanation: string;
}

export interface RepeatedTransferItem {
  source_entity_id: string;
  source_name: string;
  target_entity_id: string;
  target_name: string;
  transaction_count: number;
  total_amount: number;
  first_seen?: string;
  last_seen?: string;
  explanation: string;
}

export interface RapidChainItem {
  source_entity_id: string;
  source_name: string;
  middle_entity_id: string;
  middle_name: string;
  target_entity_id: string;
  target_name: string;
  time_window_hours: number;
  first_timestamp?: string;
  second_timestamp?: string;
  explanation: string;
}

export interface FanPatternItem {
  hub_entity_id: string;
  hub_name: string;
  hub_type: string;
  connected_entity_count: number;
  total_amount: number;
  connected_entities: { id: string; name: string }[];
  explanation: string;
}

export interface TransactionPatternsResponse {
  high_value_transfers: HighValueTransferItem[];
  repeated_transfers: RepeatedTransferItem[];
  rapid_chains: RapidChainItem[];
  fan_in: FanPatternItem[];
  fan_out: FanPatternItem[];
}

export interface TimelineDataPoint {
  date: string;
  event_count: number;
  relationship_counts: Record<string, number>;
}

export interface TimelineAnalyticsResponse {
  first_observed?: string;
  last_observed?: string;
  total_activity_count: number;
  daily_timeline: TimelineDataPoint[];
  relationship_type_breakdown: Record<string, number>;
}

export interface EntityAnalyticsDetailResponse {
  entity_id: string;
  canonical_name: string;
  entity_type: string;
  pagerank_score: number;
  pagerank_rank: number;
  degree: number;
  in_degree: number;
  out_degree: number;
  betweenness_score: number;
  betweenness_rank: number;
  community_id?: number;
  community_size?: number;
  neighbor_count: number;
  relationship_counts: Record<string, number>;
  activity_summary: Record<string, unknown>;
}

export interface AnalyticsOverviewResponse {
  node_count: number;
  relationship_count: number;
  community_count: number;
  top_pagerank_entities: EntityMetricItem[];
  top_degree_entities: DegreeCentralityItem[];
  top_betweenness_entities: EntityMetricItem[];
  transaction_summary: Record<string, number>;
  timeline_summary: Record<string, unknown>;
  analytics_engine: string;
  is_stale: boolean;
  generated_at: string;
}
