export interface GraphNode {
  id: string;
  label: string;
  type: string;
  properties: Record<string, unknown>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  properties: Record<string, unknown>;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface PathData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  path_length: number;
}

export interface GraphProjectionResult {
  nodes_created: number;
  nodes_updated: number;
  relationships_created: number;
  relationships_updated: number;
  evidence_projected: number;
  duration_ms: number;
  projection_status: string;
}

export interface GraphStats {
  node_count: number;
  relationship_count: number;
  entity_count: number;
  evidence_count: number;
  relationship_types: string[];
  entity_types: string[];
  is_stale?: boolean;
}
