# NFL Knowledge Graph + AI System

**SEIS 666 — Digital Transformation with Generative AI (Spring 2026)**
**Track A: Knowledge Graph + AI System**

An AI-powered NFL analytics system that demonstrates how structured context (a knowledge graph) dramatically improves AI output quality compared to raw prompting.

---

## What This Project Does

1. **Builds a knowledge graph** from real NFL play-by-play data (2019–2023) using the `nflreadpy` library
2. **Feeds that graph into Claude's API** as structured context when answering questions
3. **Demonstrates the delta** — the same questions answered with and without the graph, showing how structured intelligence beats raw prompting

## Project Structure

```
seis666_nfl_graph/
├── build_graph.py       # Fetches NFL data and builds the knowledge graph
├── query_graph.py       # AI integration — queries the graph via Claude API
├── SCHEMA.md            # Graph schema documentation (entity types, relationships, rules)
├── test_network.py      # Simple test script for verifying Python/network setup
├── .env                 # API key (not committed — see Setup)
├── .gitignore           # Excludes secrets, venv, and large data files
└── README.md            # This file
```

## Setup

### Prerequisites

- Python 3.12+
- An Anthropic API key ([console.anthropic.com](https://console.anthropic.com))

### Installation

1. Clone the repo:
   ```bash
   git clone https://github.com/YOUR_USERNAME/seis666_nfl_graph.git
   cd seis666_nfl_graph
   ```

2. Create a virtual environment (recommended: outside of OneDrive to avoid sync issues):
   ```bash
   python -m venv C:\dev\nfl_venv
   C:\dev\nfl_venv\Scripts\Activate.ps1
   ```

3. Install dependencies:
   ```bash
   pip install nflreadpy pandas networkx psutil anthropic python-dotenv pyarrow
   ```

4. Create a `.env` file in the project root:
   ```
   ANTHROPIC_API_KEY=sk-ant-your-key-here
   ```

## Usage

### Step 1: Build the Knowledge Graph

```bash
python build_graph.py
```

This downloads NFL play-by-play data one season at a time (2019–2023), processes it into a NetworkX directed graph, and saves it as `nfl_graph_2019_2023.graphml`.

The script includes memory safety checks and will abort if system memory exceeds 85%. Close other applications if needed before running.

**Output:** ~2,200 entities and ~13,400 relationships from ~175,000 plays.

### Step 2: Query the Graph with AI

```bash
python query_graph.py
```

This starts an interactive session where you can ask NFL questions. The system:
- Searches the graph for entities mentioned in your question
- Detects topic-level queries (penalties, sacks, interceptions) and aggregates data
- Injects the relevant graph data into Claude's system prompt
- Returns a data-backed answer

### Before/After Comparison

Use the `compare:` prefix to see the same question answered with and without the graph:

```
Your question: compare: Who did Patrick Mahomes throw to most often?
```

This produces two answers side by side — one from raw Claude (general knowledge only) and one from graph-enhanced Claude (with specific play-by-play data). The difference demonstrates why structured context matters.

## Graph Schema

See [SCHEMA.md](SCHEMA.md) for full documentation. Summary:

**Entity Types:** Player (~1,900), Team (32), Stadium (~33), Penalty (~24), Season (5)

**Relationship Types:** THREW_TO, SACKED, INTERCEPTED, PLAYED_FOR, PLAYED_AT, COMMITTED_PENALTY, PLAYED_IN_SEASON

All stat-tracked edges include per-season counts and all-time totals.

## Known Limitations

- **Penalty counts are undercounted** — only penalties occurring on pass/run plays are captured; special teams and pre-snap penalties on non-offensive plays are excluded
- **Player names are abbreviated** — sourced as-is from nflreadpy (e.g., `P.Mahomes`), so rare name collisions are theoretically possible
- **Player positions are contextual** — a player's position reflects the role they last appeared in, not their official roster position

## Data Source

- [nflverse/nflverse-data](https://github.com/nflverse/nflverse-data) via the `nflreadpy` Python library
- Play-by-play data covering all regular season and playoff games, 2019–2023

## Built With

- **Python 3.12** — core language
- **NetworkX** — graph construction and storage
- **nflreadpy** — NFL play-by-play data access
- **Anthropic Claude API** — AI reasoning layer
- **Claude (Cowork)** — used as an AI development partner throughout the build process
