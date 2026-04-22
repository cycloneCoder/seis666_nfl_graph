import nflreadpy as nfl
import pandas as pd
import networkx as nx
import psutil
import gc

# --- MEMORY SAFETY CHECK ---
mem = psutil.virtual_memory()
print(f"System Memory: {mem.percent}% used ({mem.available / (1024**3):.1f} GB available)")
if mem.percent > 85:
    print("WARNING: Memory usage is above 85%. Close other apps before running this script.")
    print("Exiting to prevent system instability.")
    exit(1)

# --- CONFIGURATION ---
SEASONS = list(range(2019, 2024))  # 5 seasons: 2019, 2020, 2021, 2022, 2023

# Columns we need for our ontology (everything else gets dropped immediately)
COLS_TO_KEEP = [
    'posteam', 'defteam', 'game_id', 'down', 'play_type',
    'passer_player_name', 'receiver_player_name', 'rusher_player_name',
    'sack', 'sack_player_name', 'interception', 'interception_player_name',
    'solo_tackle_1_player_name', 'stadium', 'penalty', 'penalty_team', 'penalty_type'
]

# --- GRAPH SETUP ---
G = nx.DiGraph()

def update_edge_stat(graph, node1, node2, relation, season):
    """Update or create an edge with per-season counting."""
    if graph.has_edge(node1, node2):
        graph[node1][node2][season] = graph[node1][node2].get(season, 0) + 1
        graph[node1][node2]['total_all_time'] = graph[node1][node2].get('total_all_time', 0) + 1
    else:
        graph.add_edge(node1, node2, relation=relation, total_all_time=1, **{season: 1})

def process_season_into_graph(df_clean, G):
    """Process a cleaned DataFrame of plays into the graph."""
    for row in df_clean.itertuples(index=False):
        team = row.posteam
        defteam = row.defteam
        game_id = row.game_id
        season = str(game_id).split('_')[0]

        if pd.isna(team) or pd.isna(defteam) or pd.isna(game_id):
            continue

        # --- ENTITIES & TEMPORAL DATA ---
        G.add_node(team, type="Team")
        G.add_node(defteam, type="Team")
        G.add_node(season, type="Season")
        G.add_edge(team, season, relation="PLAYED_IN_SEASON")

        # --- STADIUMS ---
        if pd.notna(row.stadium):
            G.add_node(row.stadium, type="Stadium")
            update_edge_stat(G, team, row.stadium, "PLAYED_AT", season)

        # --- PENALTIES ---
        if getattr(row, 'penalty', 0) == 1 and pd.notna(row.penalty_type) and pd.notna(row.penalty_team):
            G.add_node(row.penalty_type, type="Penalty")
            update_edge_stat(G, row.penalty_team, row.penalty_type, "COMMITTED_PENALTY", season)

        # --- OFFENSE ---
        if row.play_type == 'pass' and pd.notna(row.passer_player_name):
            passer = row.passer_player_name
            G.add_node(passer, type="Player", position="QB")
            G.add_edge(passer, team, relation="PLAYED_FOR")

            if pd.notna(row.receiver_player_name):
                receiver = row.receiver_player_name
                G.add_node(receiver, type="Player", position="Target")
                G.add_edge(receiver, team, relation="PLAYED_FOR")
                update_edge_stat(G, passer, receiver, "THREW_TO", season)

        elif row.play_type == 'run' and pd.notna(row.rusher_player_name):
            rusher = row.rusher_player_name
            G.add_node(rusher, type="Player", position="Runner")
            G.add_edge(rusher, team, relation="PLAYED_FOR")

        # --- DEFENSE ---
        if getattr(row, 'sack', 0) == 1 and pd.notna(row.sack_player_name) and pd.notna(row.passer_player_name):
            sacker = row.sack_player_name
            G.add_node(sacker, type="Player", position="Defense")
            update_edge_stat(G, sacker, row.passer_player_name, "SACKED", season)

        if getattr(row, 'interception', 0) == 1 and pd.notna(row.interception_player_name) and pd.notna(row.passer_player_name):
            interceptor = row.interception_player_name
            G.add_node(interceptor, type="Player", position="Defense")
            update_edge_stat(G, interceptor, row.passer_player_name, "INTERCEPTED", season)

# --- BATCH PROCESSING: ONE SEASON AT A TIME ---
print(f"Building NFL Knowledge Graph for {len(SEASONS)} seasons: {SEASONS[0]}-{SEASONS[-1]}")
print("Processing one season at a time to stay within memory limits.\n")

total_plays = 0
for year in SEASONS:
    print(f"  [{year}] Downloading...", end=" ", flush=True)

    # Download one season
    pbp_data = nfl.load_pbp([year])
    df = pbp_data.to_pandas()

    # Filter to pass/run plays and keep only needed columns
    df_clean = df[(df['play_type'] == 'pass') | (df['play_type'] == 'run')].copy()
    df_clean = df_clean.dropna(subset=['posteam', 'game_id'])
    existing_cols = [c for c in COLS_TO_KEEP if c in df_clean.columns]
    df_clean = df_clean[existing_cols]

    play_count = len(df_clean)
    total_plays += play_count
    print(f"{play_count:,} plays.", end=" ", flush=True)

    # Process into graph
    process_season_into_graph(df_clean, G)

    # Free ALL memory from this season before loading the next
    del pbp_data, df, df_clean
    gc.collect()

    mem = psutil.virtual_memory()
    print(f"Memory: {mem.percent}% used.")

    # Safety valve: abort if memory gets too high mid-run
    if mem.percent > 90:
        print(f"\nWARNING: Memory hit {mem.percent}%. Stopping early to prevent crash.")
        print("The graph contains all seasons processed so far.")
        break

# --- OUTPUT ---
print(f"\n--- GRAPH GENERATION COMPLETE ---")
print(f"Seasons processed: {SEASONS[0]}-{SEASONS[-1]}")
print(f"Total plays processed: {total_plays:,}")
print(f"Total Unique Entities (Nodes): {G.number_of_nodes():,}")
print(f"Total Unique Relationships (Edges): {G.number_of_edges():,}")

print("\nSaving graph to disk...")
nx.write_graphml(G, "nfl_graph_2019_2023.graphml")
print("Saved to nfl_graph_2019_2023.graphml")
print(f"Final memory: {psutil.virtual_memory().percent}% used")
