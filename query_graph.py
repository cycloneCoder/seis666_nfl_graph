import os
import networkx as nx
import anthropic
from dotenv import load_dotenv

# Load API key from .env file
load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# --- LOAD THE KNOWLEDGE GRAPH ---
GRAPH_FILE = "nfl_graph_2019_2023.graphml"
print(f"Loading knowledge graph from {GRAPH_FILE}...")
G = nx.read_graphml(GRAPH_FILE)
print(f"Graph loaded: {G.number_of_nodes():,} entities, {G.number_of_edges():,} relationships\n")


def get_node_type(node):
    """Get the type of a node (Team, Player, Stadium, etc.)."""
    return G.nodes[node].get("type", "Unknown")


def get_node_position(node):
    """Get the position of a player node."""
    return G.nodes[node].get("position", "")


def find_matching_nodes(query):
    """Find nodes in the graph that match terms in the user's question."""
    query_upper = query.upper()
    query_lower = query.lower()
    matches = []

    for node in G.nodes():
        node_str = str(node)
        # Match team abbreviations (e.g., "KC", "BUF") or player/stadium names
        if node_str.upper() in query_upper or node_str.lower() in query_lower:
            matches.append(node)
        # Also check for partial name matches (e.g., "Mahomes" matches "P.Mahomes")
        for word in query.split():
            if len(word) > 3 and word.lower() in node_str.lower():
                if node not in matches:
                    matches.append(node)

    return matches


def detect_topic_query(question):
    """Detect if the question is about a broad topic (penalties, sacks, etc.)
    and return aggregated data across all teams/players for that topic."""
    question_lower = question.lower()
    context_lines = []

    # --- PENALTY QUERIES ---
    if any(word in question_lower for word in ["penalty", "penalties", "penalized", "flagged", "flag"]):
        # Aggregate penalty counts per team, with per-season breakdown
        team_penalties = {}
        for source, target, data in G.edges(data=True):
            if data.get("relation") == "COMMITTED_PENALTY":
                team = source
                if team not in team_penalties:
                    team_penalties[team] = {"total": 0, "seasons": {}, "types": {}}
                total = int(data.get("total_all_time", 0))
                team_penalties[team]["total"] += total
                # Per-season
                for k, v in data.items():
                    if k not in ("relation", "total_all_time") and k.isdigit():
                        team_penalties[team]["seasons"][k] = team_penalties[team]["seasons"].get(k, 0) + int(v)
                # Track penalty types
                penalty_type = target
                team_penalties[team]["types"][penalty_type] = team_penalties[team]["types"].get(penalty_type, 0) + total

        context_lines.append("\n=== PENALTY DATA (All Teams) ===")
        for team, info in sorted(team_penalties.items(), key=lambda x: -x[1]["total"]):
            seasons_str = ", ".join(f"{yr}: {ct}" for yr, ct in sorted(info["seasons"].items()))
            top_types = sorted(info["types"].items(), key=lambda x: -x[1])[:3]
            types_str = ", ".join(f"{t}: {c}" for t, c in top_types)
            context_lines.append(f"  {team}: {info['total']} total [{seasons_str}] | Top types: {types_str}")

    # --- SACK QUERIES ---
    if any(word in question_lower for word in ["sack", "sacks", "sacked", "pass rush", "pressure"]):
        player_sacks = {}
        for source, target, data in G.edges(data=True):
            if data.get("relation") == "SACKED":
                sacker = source
                if sacker not in player_sacks:
                    player_sacks[sacker] = {"total": 0, "seasons": {}, "victims": {}}
                total = int(data.get("total_all_time", 0))
                player_sacks[sacker]["total"] += total
                for k, v in data.items():
                    if k not in ("relation", "total_all_time") and k.isdigit():
                        player_sacks[sacker]["seasons"][k] = player_sacks[sacker]["seasons"].get(k, 0) + int(v)
                player_sacks[sacker]["victims"][target] = player_sacks[sacker]["victims"].get(target, 0) + total

        context_lines.append("\n=== SACK LEADERS (All Players) ===")
        for player, info in sorted(player_sacks.items(), key=lambda x: -x[1]["total"])[:25]:
            seasons_str = ", ".join(f"{yr}: {ct}" for yr, ct in sorted(info["seasons"].items()))
            top_victims = sorted(info["victims"].items(), key=lambda x: -x[1])[:3]
            victims_str = ", ".join(f"{v}: {c}" for v, c in top_victims)
            context_lines.append(f"  {player}: {info['total']} total [{seasons_str}] | Top victims: {victims_str}")

    # --- INTERCEPTION QUERIES ---
    if any(word in question_lower for word in ["intercept", "interception", "interceptions", "picked off", "int"]):
        player_ints = {}
        for source, target, data in G.edges(data=True):
            if data.get("relation") == "INTERCEPTED":
                interceptor = source
                if interceptor not in player_ints:
                    player_ints[interceptor] = {"total": 0, "seasons": {}, "victims": {}}
                total = int(data.get("total_all_time", 0))
                player_ints[interceptor]["total"] += total
                for k, v in data.items():
                    if k not in ("relation", "total_all_time") and k.isdigit():
                        player_ints[interceptor]["seasons"][k] = player_ints[interceptor]["seasons"].get(k, 0) + int(v)
                player_ints[interceptor]["victims"][target] = player_ints[interceptor]["victims"].get(target, 0) + total

        context_lines.append("\n=== INTERCEPTION LEADERS (All Players) ===")
        for player, info in sorted(player_ints.items(), key=lambda x: -x[1]["total"])[:25]:
            seasons_str = ", ".join(f"{yr}: {ct}" for yr, ct in sorted(info["seasons"].items()))
            top_victims = sorted(info["victims"].items(), key=lambda x: -x[1])[:3]
            victims_str = ", ".join(f"{v}: {c}" for v, c in top_victims)
            context_lines.append(f"  {player}: {info['total']} total [{seasons_str}] | Top victims: {victims_str}")

    # --- STADIUM / HOME FIELD QUERIES ---
    if any(word in question_lower for word in ["stadium", "stadiums", "venue", "home field", "played at"]):
        team_stadiums = {}
        for source, target, data in G.edges(data=True):
            if data.get("relation") == "PLAYED_AT":
                team = source
                stadium = target
                total = int(data.get("total_all_time", 0))
                if team not in team_stadiums:
                    team_stadiums[team] = {}
                team_stadiums[team][stadium] = total

        context_lines.append("\n=== STADIUM DATA (All Teams) ===")
        for team, stadiums in sorted(team_stadiums.items()):
            for stadium, count in sorted(stadiums.items(), key=lambda x: -x[1]):
                context_lines.append(f"  {team} played at {stadium}: {count} games")

    return "\n".join(context_lines) if context_lines else None


def extract_subgraph_context(nodes, max_depth=1):
    """Extract relevant context from the graph around matched nodes."""
    context_lines = []

    for node in nodes:
        node_type = get_node_type(node)
        position = get_node_position(node)
        pos_str = f" ({position})" if position else ""
        context_lines.append(f"\n=== {node} [Type: {node_type}{pos_str}] ===")

        # Get all outgoing edges (relationships FROM this node)
        for _, target, data in G.out_edges(node, data=True):
            relation = data.get("relation", "CONNECTED_TO")
            total = data.get("total_all_time", "")
            total_str = f" (total: {total})" if total else ""

            # Include per-season stats if available
            season_stats = {k: v for k, v in data.items()
                          if k not in ("relation", "total_all_time") and k.isdigit()}
            season_str = ""
            if season_stats:
                parts = [f"{yr}: {count}" for yr, count in sorted(season_stats.items())]
                season_str = f" [{', '.join(parts)}]"

            target_type = get_node_type(target)
            context_lines.append(
                f"  --[{relation}]--> {target} [{target_type}]{total_str}{season_str}"
            )

        # Get all incoming edges (relationships TO this node)
        for source, _, data in G.in_edges(node, data=True):
            relation = data.get("relation", "CONNECTED_TO")
            total = data.get("total_all_time", "")
            total_str = f" (total: {total})" if total else ""

            season_stats = {k: v for k, v in data.items()
                          if k not in ("relation", "total_all_time") and k.isdigit()}
            season_str = ""
            if season_stats:
                parts = [f"{yr}: {count}" for yr, count in sorted(season_stats.items())]
                season_str = f" [{', '.join(parts)}]"

            source_type = get_node_type(source)
            context_lines.append(
                f"  <--[{relation}]-- {source} [{source_type}]{total_str}{season_str}"
            )

    return "\n".join(context_lines)


def get_graph_summary():
    """Generate a high-level summary of the graph for the system prompt."""
    node_types = {}
    for node in G.nodes():
        ntype = get_node_type(node)
        node_types[ntype] = node_types.get(ntype, 0) + 1

    edge_types = {}
    for _, _, data in G.edges(data=True):
        rel = data.get("relation", "UNKNOWN")
        edge_types[rel] = edge_types.get(rel, 0) + 1

    summary = "GRAPH SCHEMA:\n"
    summary += "Entity types: " + ", ".join(
        f"{t} ({c})" for t, c in sorted(node_types.items(), key=lambda x: -x[1])
    ) + "\n"
    summary += "Relationship types: " + ", ".join(
        f"{t} ({c})" for t, c in sorted(edge_types.items(), key=lambda x: -x[1])
    ) + "\n"
    summary += f"Seasons covered: 2019-2023\n"
    summary += f"Total entities: {G.number_of_nodes():,} | Total relationships: {G.number_of_edges():,}"

    return summary


def ask_with_graph(question):
    """Ask Claude a question with knowledge graph context."""
    # Find relevant nodes by name matching
    matched_nodes = find_matching_nodes(question)

    # Extract subgraph context from matched nodes
    if matched_nodes:
        graph_context = extract_subgraph_context(matched_nodes[:15])
        context_note = f"\nMatched {len(matched_nodes)} entities in the graph (showing top 15)."
    else:
        graph_context = ""
        context_note = ""

    # Also check for topic-based queries (penalties, sacks, etc.)
    topic_context = detect_topic_query(question)
    if topic_context:
        graph_context = graph_context + "\n" + topic_context if graph_context else topic_context
        context_note += "\nTopic-level aggregated data included."

    if not graph_context:
        graph_context = "No specific entities matched the query."
        context_note = "\nNo direct entity matches found. Answering from graph schema only."

    # Build the system prompt with graph context
    graph_summary = get_graph_summary()
    system_prompt = f"""You are an NFL analytics assistant powered by a structured knowledge graph.
You have access to play-by-play derived data from NFL seasons 2019-2023.

{graph_summary}

GRAPH DATA RELEVANT TO THIS QUERY:
{graph_context}
{context_note}

INSTRUCTIONS:
- Use the graph data above to give specific, data-backed answers.
- Reference actual numbers from the graph (pass counts, sack counts, etc.).
- When showing season-by-season trends, use the per-season stats from edges.
- If the graph doesn't contain enough information, say so clearly.
- Be concise and analytical."""

    # Call Claude API
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": question}]
    )

    return message.content[0].text, matched_nodes, graph_context


def ask_without_graph(question):
    """Ask Claude the same question WITHOUT graph context (for before/after comparison)."""
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system="You are an NFL analytics assistant. Answer questions about the NFL based on your general knowledge.",
        messages=[{"role": "user", "content": question}]
    )

    return message.content[0].text


# --- INTERACTIVE MODE ---
if __name__ == "__main__":
    print("=" * 60)
    print("  NFL Knowledge Graph + AI System")
    print("  Powered by Claude API + NetworkX Graph (2019-2023)")
    print("=" * 60)
    print("\nCommands:")
    print("  Type a question to query WITH the knowledge graph")
    print("  Type 'compare: <question>' to see before/after comparison")
    print("  Type 'quit' to exit\n")

    while True:
        user_input = input("Your question: ").strip()

        if user_input.lower() in ('quit', 'exit', 'q'):
            print("Goodbye!")
            break

        if not user_input:
            continue

        # Before/after comparison mode
        if user_input.lower().startswith("compare:"):
            question = user_input[8:].strip()
            print("\n--- WITHOUT GRAPH (Raw AI) ---")
            answer_without = ask_without_graph(question)
            print(answer_without)

            print("\n--- WITH GRAPH (Graph-Enhanced AI) ---")
            answer_with, nodes, context = ask_with_graph(question)
            print(answer_with)
            print(f"\n[Graph matched {len(nodes)} entities]")

        else:
            # Normal graph-enhanced query
            answer, nodes, context = ask_with_graph(user_input)
            print(f"\n{answer}")
            print(f"\n[Graph matched {len(nodes)} entities]")

        print()
