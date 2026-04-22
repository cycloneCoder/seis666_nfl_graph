# NFL Knowledge Graph — Schema Documentation

## Overview

This knowledge graph captures NFL play-by-play relationships derived from real game data (2019–2023 seasons) using the `nflreadpy` library. The graph is stored as a directed graph (NetworkX DiGraph) exported to GraphML format.

**Graph Statistics (5 seasons):**
- 2,219 entities (nodes)
- 13,382 relationships (edges)
- 174,547 plays processed

---

## Entity Types (Nodes)

| Entity Type | Count | Description | Example |
|-------------|-------|-------------|---------|
| **Player** | ~1,900+ | NFL players involved in pass, run, sack, or interception plays | `P.Mahomes`, `T.Kelce` |
| **Team** | 32 | NFL franchise abbreviations | `KC`, `BUF`, `SF` |
| **Stadium** | ~33 | Venues where games were played | `GEHA Field at Arrowhead Stadium` |
| **Penalty** | ~24 | Types of penalties committed during plays | `Defensive Holding`, `False Start` |
| **Season** | 5 | NFL season years | `2019`, `2020`, `2021`, `2022`, `2023` |

### Node Attributes

- `type` — The entity type (Player, Team, Stadium, Penalty, Season)
- `position` — Player sub-role, assigned based on how the player appears in the data:
  - `QB` — appeared as a passer
  - `Target` — appeared as a pass receiver
  - `Runner` — appeared as a rusher
  - `Defense` — appeared in a sack or interception

---

## Relationship Types (Edges)

| Relationship | From → To | Description | Has Stats? |
|-------------|-----------|-------------|------------|
| **THREW_TO** | Player (QB) → Player (Target) | Quarterback threw a pass to a receiver | Yes |
| **SACKED** | Player (Defense) → Player (QB) | Defender sacked a quarterback | Yes |
| **INTERCEPTED** | Player (Defense) → Player (QB) | Defender intercepted a quarterback's pass | Yes |
| **PLAYED_FOR** | Player → Team | Player appeared in plays for this team | No |
| **PLAYED_AT** | Team → Stadium | Team played a game at this stadium | Yes |
| **COMMITTED_PENALTY** | Team → Penalty | Team was flagged for this penalty type | Yes |
| **PLAYED_IN_SEASON** | Team → Season | Team participated in this season | No |

### Edge Attributes (for stat-tracked relationships)

Edges with `Has Stats? = Yes` carry the following attributes:

- `relation` — The relationship type name (e.g., `THREW_TO`)
- `total_all_time` — Cumulative count across all seasons
- Per-season counts stored as year keys (e.g., `2019`, `2020`, `2021`, `2022`, `2023`)

**Example:** The edge `P.Mahomes --[THREW_TO]--> T.Kelce` might have:
```
relation: THREW_TO
total_all_time: 814
2019: 136
2020: 184
2021: 158
2022: 178
2023: 158
```

---

## Graph Rules and Constraints

1. **Directed edges only** — All relationships have a defined direction (e.g., a QB throws TO a receiver, not the reverse).

2. **Player position is contextual** — A player's `position` attribute reflects the role in which they appear in the data. A player who both runs and catches may only show the last role processed. This is a known simplification.

3. **Aggregated stats, not individual plays** — Edges represent cumulative counts, not individual play records. The graph captures "P.Mahomes threw to T.Kelce 814 times" rather than storing 814 separate play nodes.

4. **One season at a time processing** — Data is fetched and processed season-by-season to manage memory constraints, then merged into a single graph. This means all seasons share the same node instances (a player who played in multiple seasons has one node with multiple edges).

5. **Filtered to offensive plays** — Only `pass` and `run` play types are included. Special teams, kickoffs, and other play types are excluded to keep the graph focused and manageable.

6. **Name-based identity** — Players are identified by abbreviated names from the source data (e.g., `P.Mahomes`). If two players share the same abbreviated name, they would be merged into one node. This is rare but possible.

---

## Data Source

- **Library:** `nflreadpy` (Python wrapper for nflverse play-by-play data)
- **Source repository:** [nflverse/nflverse-data](https://github.com/nflverse/nflverse-data)
- **Data format:** Parquet files downloaded from GitHub releases
- **Scope:** All regular season and playoff pass/run plays, 2019–2023

---

## How AI Consumes the Graph

The `query_graph.py` script implements the AI integration:

1. **Entity matching** — User questions are scanned for team names, player names, and other entities that exist in the graph.
2. **Subgraph extraction** — For each matched entity, all incoming and outgoing relationships are extracted with their per-season statistics.
3. **Context injection** — The extracted subgraph data is formatted as structured text and injected into Claude's system prompt.
4. **Structured reasoning** — Claude answers the question using specific data from the graph rather than relying on general training knowledge.

This approach demonstrates the core insight of the course: the same model with structured context dramatically outperforms the same model with raw prompts.
