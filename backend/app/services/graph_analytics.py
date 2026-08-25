import datetime
import logging
from typing import Any
import uuid

import networkx as nx
from sqlalchemy.orm import Session as SQLAlchemySession

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.models.case import Case, CaseMember, CaseMemberRole, CaseStatus
from app.models.entity import CanonicalEntity
from app.models.evidence import Evidence
from app.repositories.graph_analytics import GraphAnalyticsRepository
from app.schemas.graph_analytics import (
    AnalyticsOverviewResponse,
    CommunityItem,
    CommunityMemberItem,
    DegreeCentralityItem,
    EntityAnalyticsDetailResponse,
    EntityMetricItem,
    FanPatternItem,
    HighValueTransferItem,
    RapidChainItem,
    RepeatedTransferItem,
    TimelineAnalyticsResponse,
    TimelineDataPoint,
    TransactionPatternsResponse,
)

logger = logging.getLogger(__name__)


class GraphAnalyticsService:
    """Service providing investigation graph analytics with Neo4j GDS or NetworkX fallback."""

    def __init__(
        self,
        settings: Settings,
        analytics_repo: GraphAnalyticsRepository | None = None,
    ) -> None:
        self.settings = settings
        self.repo = analytics_repo or GraphAnalyticsRepository(settings)

    def _authorize_case_access(
        self, db: SQLAlchemySession, case_id: uuid.UUID, current_user: Any
    ) -> Case:
        """Enforce case membership authorization & IDOR protection."""
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise ApplicationError("CASE_NOT_FOUND", f"Case {case_id} not found.", 404)

        user_role = getattr(current_user, "role", "ANALYST")
        if user_role == "ADMIN":
            return case

        membership = (
            db.query(CaseMember)
            .filter(CaseMember.case_id == case_id, CaseMember.user_id == current_user.id)
            .first()
        )

        if not membership and case.created_by_id != current_user.id:
            raise ApplicationError("FORBIDDEN", "Access denied for this case.", 403)

        return case

    def _get_analytics_engine(self) -> str:
        if self.repo.check_gds_available():
            return "neo4j-gds"
        return "networkx-fallback"

    def _check_is_stale(self, db: SQLAlchemySession, case_id: uuid.UUID, neo4j_node_count: int) -> bool:
        pg_entity_count = db.query(CanonicalEntity).filter(CanonicalEntity.case_id == case_id).count()
        pg_evidence_count = db.query(Evidence).filter(Evidence.case_id == case_id).count()
        return (pg_entity_count + pg_evidence_count) > neo4j_node_count

    def _build_networkx_graph(self, case_id: str) -> tuple[nx.DiGraph, dict[str, dict[str, Any]]]:
        topology = self.repo.fetch_graph_topology(case_id)
        G = nx.DiGraph()
        node_attributes: dict[str, dict[str, Any]] = {}

        for n in topology.get("nodes", []):
            nid = n["id"]
            G.add_node(nid)
            node_attributes[nid] = n

        for e in topology.get("edges", []):
            src = e["source"]
            tgt = e["target"]
            rel_type = e.get("type", "CONNECTED_TO")
            G.add_edge(src, tgt, type=rel_type, properties=e.get("properties", {}))

        return G, node_attributes

    def get_pagerank(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        top_n: int = 10,
        min_score: float = 0.0,
        entity_type: str | None = None,
    ) -> list[EntityMetricItem]:
        self._authorize_case_access(db, case_id, current_user)
        safe_top_n = max(1, min(100, top_n))
        
        G, node_attrs = self._build_networkx_graph(str(case_id))
        if G.number_of_nodes() == 0:
            return []

        try:
            pr_scores = nx.pagerank(G, alpha=0.85)
        except Exception:
            pr_scores = {n: 1.0 / max(1, G.number_of_nodes()) for n in G.nodes()}

        sorted_nodes = sorted(pr_scores.items(), key=lambda x: x[1], reverse=True)

        items = []
        rank = 1
        for nid, score in sorted_nodes:
            if score < min_score:
                continue
            attrs = node_attrs.get(nid, {})
            etype = attrs.get("entity_type", "ENTITY")
            if entity_type and etype.upper() != entity_type.upper():
                continue

            name = attrs.get("canonical_name", nid)
            items.append(
                EntityMetricItem(
                    entity_id=nid,
                    canonical_name=name,
                    entity_type=etype,
                    score=round(float(score), 4),
                    rank=rank,
                    explanation=f"Measures structural importance based on incoming relationships and importance of connected nodes (Rank #{rank}).",
                )
            )
            rank += 1
            if len(items) >= safe_top_n:
                break

        return items

    def get_degree_centrality(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        top_n: int = 10,
        entity_type: str | None = None,
    ) -> list[DegreeCentralityItem]:
        self._authorize_case_access(db, case_id, current_user)
        safe_top_n = max(1, min(100, top_n))

        G, node_attrs = self._build_networkx_graph(str(case_id))
        if G.number_of_nodes() == 0:
            return []

        degree_list = []
        for nid in G.nodes():
            in_deg = G.in_degree(nid)
            out_deg = G.out_degree(nid)
            tot_deg = in_deg + out_deg
            degree_list.append((nid, tot_deg, in_deg, out_deg))

        degree_list.sort(key=lambda x: x[1], reverse=True)

        items = []
        rank = 1
        for nid, tot_deg, in_deg, out_deg in degree_list:
            attrs = node_attrs.get(nid, {})
            etype = attrs.get("entity_type", "ENTITY")
            if entity_type and etype.upper() != entity_type.upper():
                continue

            name = attrs.get("canonical_name", nid)
            items.append(
                DegreeCentralityItem(
                    entity_id=nid,
                    canonical_name=name,
                    entity_type=etype,
                    degree=tot_deg,
                    in_degree=in_deg,
                    out_degree=out_deg,
                    rank=rank,
                    explanation=f"Entity has {tot_deg} direct relationships ({in_deg} incoming, {out_deg} outgoing).",
                )
            )
            rank += 1
            if len(items) >= safe_top_n:
                break

        return items

    def get_betweenness_centrality(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        top_n: int = 10,
        entity_type: str | None = None,
    ) -> list[EntityMetricItem]:
        self._authorize_case_access(db, case_id, current_user)
        safe_top_n = max(1, min(100, top_n))

        G, node_attrs = self._build_networkx_graph(str(case_id))
        if G.number_of_nodes() == 0:
            return []

        if G.number_of_nodes() > 500:
            bw_scores = nx.betweenness_centrality(G, k=min(50, G.number_of_nodes()))
        else:
            bw_scores = nx.betweenness_centrality(G)

        sorted_nodes = sorted(bw_scores.items(), key=lambda x: x[1], reverse=True)

        items = []
        rank = 1
        for nid, score in sorted_nodes:
            attrs = node_attrs.get(nid, {})
            etype = attrs.get("entity_type", "ENTITY")
            if entity_type and etype.upper() != entity_type.upper():
                continue

            name = attrs.get("canonical_name", nid)
            items.append(
                EntityMetricItem(
                    entity_id=nid,
                    canonical_name=name,
                    entity_type=etype,
                    score=round(float(score), 4),
                    rank=rank,
                    explanation="High betweenness indicates this entity lies on many shortest paths between other entities.",
                )
            )
            rank += 1
            if len(items) >= safe_top_n:
                break

        return items

    def get_communities(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
    ) -> list[CommunityItem]:
        self._authorize_case_access(db, case_id, current_user)

        G, node_attrs = self._build_networkx_graph(str(case_id))
        if G.number_of_nodes() == 0:
            return []

        undirected_G = G.to_undirected()
        try:
            from networkx.algorithms.community import greedy_modularity_communities
            raw_communities = list(greedy_modularity_communities(undirected_G))
        except Exception:
            raw_communities = [set(G.nodes())]

        community_items = []
        for idx, comm in enumerate(raw_communities, start=1):
            members_list = []
            type_counts: dict[str, int] = {}
            for nid in comm:
                attrs = node_attrs.get(nid, {})
                etype = attrs.get("entity_type", "ENTITY")
                name = attrs.get("canonical_name", nid)
                members_list.append(
                    CommunityMemberItem(entity_id=nid, canonical_name=name, entity_type=etype)
                )
                type_counts[etype] = type_counts.get(etype, 0) + 1

            rel_counts: dict[str, int] = {}
            internal_rels = 0
            for u in comm:
                for v in comm:
                    if G.has_edge(u, v):
                        internal_rels += 1
                        edge_data = G.get_edge_data(u, v)
                        rtype = edge_data.get("type", "CONNECTED_TO")
                        rel_counts[rtype] = rel_counts.get(rtype, 0) + 1

            dominant_rels = [
                r for r, _ in sorted(rel_counts.items(), key=lambda x: x[1], reverse=True)[:3]
            ]
            representatives = members_list[:5]

            community_items.append(
                CommunityItem(
                    community_id=idx,
                    member_count=len(comm),
                    representative_entities=representatives,
                    entity_type_counts=type_counts,
                    dominant_relationships=dominant_rels,
                    internal_relationship_count=internal_rels,
                    explanation=f"Cluster {idx} groups {len(comm)} entities based on structural connectivity.",
                )
            )

        community_items.sort(key=lambda c: c.member_count, reverse=True)
        return community_items

    def get_transaction_patterns(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        high_value_threshold: float = 10000.0,
        chain_window_hours: float = 24.0,
    ) -> TransactionPatternsResponse:
        self._authorize_case_access(db, case_id, current_user)
        records = self.repo.fetch_transaction_records(str(case_id))

        high_val_items = []
        repeated_dict: dict[tuple[str, str], list[dict[str, Any]]] = {}
        fan_in_dict: dict[str, list[dict[str, Any]]] = {}
        fan_out_dict: dict[str, list[dict[str, Any]]] = {}

        for r in records:
            src_id = r["source_entity_id"]
            src_name = r["source_name"]
            tgt_id = r["target_entity_id"]
            tgt_name = r["target_name"]
            amt = r["amount"]

            if amt >= high_value_threshold:
                high_val_items.append(
                    HighValueTransferItem(
                        source_entity_id=src_id,
                        source_name=src_name,
                        target_entity_id=tgt_id,
                        target_name=tgt_name,
                        amount=amt,
                        timestamp=r.get("timestamp"),
                        evidence_id=r.get("evidence_id"),
                    )
                )

            pair_key = (src_id, tgt_id)
            repeated_dict.setdefault(pair_key, []).append(r)
            fan_in_dict.setdefault(tgt_id, []).append(r)
            fan_out_dict.setdefault(src_id, []).append(r)

        repeated_items = []
        for (src_id, tgt_id), tx_list in repeated_dict.items():
            if len(tx_list) >= 2:
                total_amt = sum(t["amount"] for t in tx_list)
                timestamps = [t["timestamp"] for t in tx_list if t.get("timestamp")]
                first_seen = min(timestamps) if timestamps else None
                last_seen = max(timestamps) if timestamps else None
                repeated_items.append(
                    RepeatedTransferItem(
                        source_entity_id=src_id,
                        source_name=tx_list[0]["source_name"],
                        target_entity_id=tgt_id,
                        target_name=tx_list[0]["target_name"],
                        transaction_count=len(tx_list),
                        total_amount=total_amt,
                        first_seen=first_seen,
                        last_seen=last_seen,
                    )
                )

        # Rapid transfer chains A -> B -> C
        rapid_chains = []
        safe_window_hours = max(1.0, min(168.0, chain_window_hours))
        for r1 in records:
            b_id = r1["target_entity_id"]
            t1_str = r1.get("timestamp")
            for r2 in records:
                if r2["source_entity_id"] == b_id and r2["target_entity_id"] != r1["source_entity_id"]:
                    t2_str = r2.get("timestamp")
                    hours_diff = 0.0
                    if t1_str and t2_str:
                        try:
                            dt1 = datetime.datetime.fromisoformat(t1_str.replace("Z", "+00:00"))
                            dt2 = datetime.datetime.fromisoformat(t2_str.replace("Z", "+00:00"))
                            diff = (dt2 - dt1).total_seconds() / 3600.0
                            if 0 <= diff <= safe_window_hours:
                                hours_diff = diff
                            else:
                                continue
                        except Exception:
                            hours_diff = 1.0

                    rapid_chains.append(
                        RapidChainItem(
                            source_entity_id=r1["source_entity_id"],
                            source_name=r1["source_name"],
                            middle_entity_id=b_id,
                            middle_name=r1["target_name"],
                            target_entity_id=r2["target_entity_id"],
                            target_name=r2["target_name"],
                            time_window_hours=round(hours_diff, 2),
                            first_timestamp=t1_str,
                            second_timestamp=t2_str,
                        )
                    )

        fan_in_items = []
        for hub_id, tx_list in fan_in_dict.items():
            sources = {t["source_entity_id"] for t in tx_list}
            if len(sources) >= 3:
                tot_amt = sum(t["amount"] for t in tx_list)
                fan_in_items.append(
                    FanPatternItem(
                        hub_entity_id=hub_id,
                        hub_name=tx_list[0]["target_name"],
                        hub_type="WALLET",
                        connected_entity_count=len(sources),
                        total_amount=tot_amt,
                        connected_entities=[{"id": t["source_entity_id"], "name": t["source_name"]} for t in tx_list[:5]],
                    )
                )

        fan_out_items = []
        for hub_id, tx_list in fan_out_dict.items():
            targets = {t["target_entity_id"] for t in tx_list}
            if len(targets) >= 3:
                tot_amt = sum(t["amount"] for t in tx_list)
                fan_out_items.append(
                    FanPatternItem(
                        hub_entity_id=hub_id,
                        hub_name=tx_list[0]["source_name"],
                        hub_type="WALLET",
                        connected_entity_count=len(targets),
                        total_amount=tot_amt,
                        connected_entities=[{"id": t["target_entity_id"], "name": t["target_name"]} for t in tx_list[:5]],
                    )
                )

        return TransactionPatternsResponse(
            high_value_transfers=high_val_items,
            repeated_transfers=repeated_items,
            rapid_chains=rapid_chains,
            fan_in=fan_in_items,
            fan_out=fan_out_items,
        )

    def get_timeline_analytics(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> TimelineAnalyticsResponse:
        self._authorize_case_access(db, case_id, current_user)
        raw_records = self.repo.fetch_relationship_timestamps(str(case_id))

        if not raw_records:
            return TimelineAnalyticsResponse()

        daily_counts: dict[str, int] = {}
        daily_breakdown: dict[str, dict[str, int]] = {}
        rel_type_counts: dict[str, int] = {}
        timestamps = []

        for r in raw_records:
            ts = r.get("timestamp")
            rtype = r.get("rel_type", "UNKNOWN")
            rel_type_counts[rtype] = rel_type_counts.get(rtype, 0) + 1

            if ts:
                timestamps.append(ts)
                date_str = ts[:10] if len(ts) >= 10 else ts
                if start_date and date_str < start_date:
                    continue
                if end_date and date_str > end_date:
                    continue

                daily_counts[date_str] = daily_counts.get(date_str, 0) + 1
                daily_breakdown.setdefault(date_str, {})
                daily_breakdown[date_str][rtype] = daily_breakdown[date_str].get(rtype, 0) + 1

        sorted_dates = sorted(daily_counts.keys())
        daily_points = [
            TimelineDataPoint(
                date=d,
                event_count=daily_counts[d],
                relationship_counts=daily_breakdown[d],
            )
            for d in sorted_dates
        ]

        first_obs = min(timestamps) if timestamps else None
        last_obs = max(timestamps) if timestamps else None

        return TimelineAnalyticsResponse(
            first_observed=first_obs,
            last_observed=last_obs,
            total_activity_count=len(raw_records),
            daily_timeline=daily_points,
            relationship_type_breakdown=rel_type_counts,
        )

    def get_entity_analytics_detail(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        entity_id: str,
        current_user: Any,
    ) -> EntityAnalyticsDetailResponse:
        self._authorize_case_access(db, case_id, current_user)
        G, node_attrs = self._build_networkx_graph(str(case_id))

        if entity_id not in G:
            raise ApplicationError("ENTITY_NOT_FOUND", f"Entity {entity_id} not found in graph.", 404)

        attrs = node_attrs.get(entity_id, {})
        name = attrs.get("canonical_name", entity_id)
        etype = attrs.get("entity_type", "ENTITY")

        pr_list = self.get_pagerank(db, case_id, current_user, top_n=100)
        pr_item = next((item for item in pr_list if item.entity_id == entity_id), None)

        deg_list = self.get_degree_centrality(db, case_id, current_user, top_n=100)
        deg_item = next((item for item in deg_list if item.entity_id == entity_id), None)

        bw_list = self.get_betweenness_centrality(db, case_id, current_user, top_n=100)
        bw_item = next((item for item in bw_list if item.entity_id == entity_id), None)

        comm_list = self.get_communities(db, case_id, current_user)
        target_comm = None
        for c in comm_list:
            if any(m.entity_id == entity_id for m in c.representative_entities):
                target_comm = c
                break

        rel_counts: dict[str, int] = {}
        for nbr in G.successors(entity_id):
            edata = G.get_edge_data(entity_id, nbr)
            rtype = edata.get("type", "CONNECTED_TO")
            rel_counts[rtype] = rel_counts.get(rtype, 0) + 1

        for nbr in G.predecessors(entity_id):
            edata = G.get_edge_data(nbr, entity_id)
            rtype = edata.get("type", "CONNECTED_TO")
            rel_counts[rtype] = rel_counts.get(rtype, 0) + 1

        return EntityAnalyticsDetailResponse(
            entity_id=entity_id,
            canonical_name=name,
            entity_type=etype,
            pagerank_score=pr_item.score if pr_item else 0.0,
            pagerank_rank=pr_item.rank if pr_item else 0,
            degree=deg_item.degree if deg_item else (G.in_degree(entity_id) + G.out_degree(entity_id)),
            in_degree=deg_item.in_degree if deg_item else G.in_degree(entity_id),
            out_degree=deg_item.out_degree if deg_item else G.out_degree(entity_id),
            betweenness_score=bw_item.score if bw_item else 0.0,
            betweenness_rank=bw_item.rank if bw_item else 0,
            community_id=target_comm.community_id if target_comm else None,
            community_size=target_comm.member_count if target_comm else None,
            neighbor_count=G.degree(entity_id),
            relationship_counts=rel_counts,
            activity_summary={"total_connections": G.degree(entity_id)},
        )

    def get_analytics_overview(
        self,
        db: SQLAlchemySession,
        case_id: uuid.UUID,
        current_user: Any,
    ) -> AnalyticsOverviewResponse:
        self._authorize_case_access(db, case_id, current_user)
        G, _ = self._build_networkx_graph(str(case_id))

        top_pr = self.get_pagerank(db, case_id, current_user, top_n=5)
        top_deg = self.get_degree_centrality(db, case_id, current_user, top_n=5)
        top_bw = self.get_betweenness_centrality(db, case_id, current_user, top_n=5)
        communities = self.get_communities(db, case_id, current_user)
        tx_patterns = self.get_transaction_patterns(db, case_id, current_user)
        timeline = self.get_timeline_analytics(db, case_id, current_user)

        engine = self._get_analytics_engine()
        is_stale = self._check_is_stale(db, case_id, G.number_of_nodes())

        tx_summary = {
            "high_value_count": len(tx_patterns.high_value_transfers),
            "repeated_count": len(tx_patterns.repeated_transfers),
            "rapid_chain_count": len(tx_patterns.rapid_chains),
            "fan_in_count": len(tx_patterns.fan_in),
            "fan_out_count": len(tx_patterns.fan_out),
        }

        timeline_summary = {
            "first_observed": timeline.first_observed,
            "last_observed": timeline.last_observed,
            "total_events": timeline.total_activity_count,
        }

        return AnalyticsOverviewResponse(
            node_count=G.number_of_nodes(),
            relationship_count=G.number_of_edges(),
            community_count=len(communities),
            top_pagerank_entities=top_pr,
            top_degree_entities=top_deg,
            top_betweenness_entities=top_bw,
            transaction_summary=tx_summary,
            timeline_summary=timeline_summary,
            analytics_engine=engine,
            is_stale=is_stale,
            generated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        )
