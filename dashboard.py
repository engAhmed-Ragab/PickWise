"""Optional read-only interactive UI. Run: python -m streamlit run dashboard.py"""
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dashboard_support as support
from dashboard_navigation import render_navigation_page
import equilibria
import metrics
import responses
import warehouse
from contracts import ACTIONS

st.set_page_config(page_title="PickWise | Robot Cooperation", page_icon="📦",
                   layout="wide", initial_sidebar_state="auto")

ROOT = Path(__file__).resolve().parent
COLORS = {"greedy": "#64748b", "uniform": "#60a5fa", "nash": "#8b5cf6",
          "adaptive": "#d97706", "transfer": "#0f9488", "split": "#334155"}
LABELS = {p: p.title() for p in metrics.POLICIES}
LABELS["split"] = "Fixed split"
PHASES = {"normal": "Normal", "rush": "Rush", "recovery": "Recovery"}
DESCRIPTIONS = {
    "greedy": "Chooses the higher posted order value, ignoring the other robot.",
    "uniform": "Chooses A or B with equal probability.",
    "nash": "Uses the normal mixed equilibrium and pure B during rush.",
    "adaptive": "Uses belief-based expected payoffs, inertia and exploration.",
    "transfer": "Same adaptive decisions, with a two-point transfer on successful rush splits.",
    "split": "Coordinated reference: R1 is assigned A and R2 is assigned B.",
}

st.markdown("""
<style>
.block-container {max-width: 1480px; padding-top: 2.2rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {border-right: 1px solid #e2e8f0;}
[data-testid="stSidebar"] .stMarkdown h2 {color:#0f766e; letter-spacing:-.03em;}
[data-testid="stMetric"] {background:white;border:1px solid #e2e8f0;
    border-radius:12px;padding:13px 15px;box-shadow:0 3px 8px #0f172a06;}
[data-testid="stMetricValue"] {color:#10243a;font-weight:650;letter-spacing:-.035em;}
.pw-header{padding:23px 26px 22px;border-radius:18px;
 background:linear-gradient(115deg,#11243a 0%,#173e49 65%,#0b716c 100%);color:white;
 margin-bottom:22px;box-shadow:0 10px 24px #0f172a18;}
.pw-header h1{font-size:33px;line-height:1.14;margin:5px 0 8px;color:white;padding:0;letter-spacing:-.04em}
.pw-header p{margin:0;color:#d9efed;font-size:15px;max-width:800px}
.pw-kicker{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:#8de4d9;font-weight:700}
.pw-phase{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;margin:5px 0 15px}
.pw-phase div{padding:10px 12px;border-radius:8px;background:#e8edf3;color:#334155;font-size:12px;font-weight:600}
.pw-phase div.current{background:#0f766e;color:#fff;}
.pw-phase div.rush.current{background:#b45309;color:white}
.pw-phase small{display:block;opacity:.85;font-size:11px;}
.pw-board{background:#fff;border:1px solid #dfe7ef;border-radius:14px;
 padding:16px;box-shadow:0 4px 14px #0f172a06;color:#10243a;}
.pw-board h3{margin:0;padding:0;color:#10243a;font-size:20px;letter-spacing:-.02em;}
.pw-boardtop{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:12px}
.pw-tag{font-size:11px;font-weight:750;white-space:nowrap;padding:5px 9px;border-radius:999px}
.pw-good{color:#0f766e;background:#ccfbf1}.pw-bad{color:#9f1239;background:#ffe4e6}
.pw-floor{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;
 background:#f3f6fa;border:1px solid #e2e8f0;padding:11px;border-radius:10px;}
.pw-order{border:1px solid #dbe4ee;border-radius:9px;background:white;min-height:122px;padding:10px}
.pw-order.a{border-top:4px solid #2563eb}.pw-order.b{border-top:4px solid #d97706}
.pw-order.conflict{background:#fff1f2;border-color:#fda4af;border-top:4px solid #be123c}
.pw-order-title{display:flex;justify-content:space-between;align-items:center;gap:4px;font-weight:750;font-size:15px}
.pw-order-value{font-size:12px;color:#475569;white-space:nowrap}
.pw-chips{display:flex;gap:6px;flex-wrap:wrap;align-items:center;min-height:54px;margin-top:10px}
.pw-chip{display:inline-flex;align-items:center;gap:5px;border-radius:8px;padding:7px 9px;
 color:#fff;font-weight:700;font-size:13px;background:#2563eb}
.pw-chip.r2{background:#0f766e}
.pw-dot{display:inline-block;width:12px;height:12px;border-radius:4px;border:2px solid white}
.pw-empty{color:#64748b;font-size:13px}
.pw-status{font-size:11px;color:#475569;margin:7px 0 0}
.pw-rewards{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-top:12px}
.pw-r{background:#f1f5f9;border-radius:8px;padding:9px;display:flex;flex-direction:column}
.pw-r b{font-size:21px;line-height:1.2;letter-spacing:-.03em}.pw-r span{font-size:11px;color:#475569}
.pw-robot-table{width:100%;font-size:13px;margin-top:12px;border-collapse:collapse}
.pw-robot-table td,.pw-robot-table th{padding:7px 4px;text-align:left;border-bottom:1px solid #eef2f7}
.pw-robot-table th{color:#64748b;font-size:11px;font-weight:650}
.pw-note{font-size:12px;color:#64748b;margin-top:11px}
@media(max-width:720px){.pw-header{padding:17px}.pw-header h1{font-size:26px}
 .pw-order-title{display:block}.pw-rewards{grid-template-columns:repeat(3,1fr)}}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def cached_replay(policy, seed):
    return support.replay(policy, seed)


@st.cache_data(show_spinner="Running production simulation and aggregating seed-level results...")
def cached_batch(seeds):
    return support.batch_analysis(seeds)


def hero(title, subtitle):
    st.markdown(f"""
    <div class="pw-header"><div class="pw-kicker">PickWise / Warehouse cooperation</div>
    <h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>""", unsafe_allow_html=True)


def phase_strip(phase):
    blocks = []
    for name, interval in (("normal", "01–100"), ("rush", "101–200"), ("recovery", "201–300")):
        cls = f"{'rush ' if name == 'rush' else ''}{'current' if name == phase else ''}"
        blocks.append(f'<div class="{cls}">{PHASES[name]}<small>Rounds {interval}</small></div>')
    st.markdown('<div class="pw-phase">' + ''.join(blocks) + '</div>', unsafe_allow_html=True)


def round_board(row):
    """Display logged assignments, not a fabricated navigation trajectory."""
    status = "Duplicate claim" if row["duplicate"] else ("Successful split" if row["jobs"] == 2 else f'{row["jobs"]} completed')
    good = row["jobs"] == 2 and not row["duplicate"]
    parts = []
    for order, value in (("A", warehouse.A_VALUE), ("B", row["b"])):
        ids = [rid for rid, action in ((1, row["x"]), (2, row["y"])) if action == order]
        chips = ''.join(f'<span class="pw-chip r{rid}"><i class="pw-dot"></i>R{rid}</span>' for rid in ids)
        state = ("Duplicate · one job" if len(ids) == 2 else "Completed · one job" if ids else "Unserved")
        parts.append(f'<div class="pw-order {order.lower()} {"conflict" if len(ids)==2 else ""}">'
                     f'<div class="pw-order-title">Order {order}<span class="pw-order-value">{value:g} pts</span></div>'
                     f'<div class="pw-chips">{chips or """<span class="pw-empty">No claimant</span>"""}</div>'
                     f'<div class="pw-status">{state}</div></div>')
    waiting = [f"R{rid}" for rid, action in ((1,row["x"]),(2,row["y"])) if action=="W"]
    note = f'Waiting: {", ".join(waiting)}' if waiting else "Both robots submitted private decisions."
    label = LABELS[row["policy"]]
    markup = f"""
    <div class="pw-board">
      <div class="pw-boardtop"><h3>{escape(label)}</h3>
      <span class="pw-tag {'pw-good' if good else 'pw-bad'}">{escape(status)}</span></div>
      <div class="pw-floor">{''.join(parts)}</div>
      <div class="pw-rewards">
        <div class="pw-r"><span>Jobs completed</span><b>{row["jobs"]}/2</b></div>
        <div class="pw-r"><span>Team points</span><b>{row["r1"]+row["r2"]:g}</b></div>
        <div class="pw-r"><span>Transfer rule k</span><b>{row["k"]:g}</b></div>
      </div>
      <table class="pw-robot-table"><thead><tr><th>Robot</th><th>Action</th><th>Belief P(A)</th><th>Reward</th></tr></thead><tbody>
      <tr><td><strong>R1</strong></td><td>{row["x"]}</td><td>{row["q1"]:.2%}</td><td>{row["r1"]:g} pts</td></tr>
      <tr><td><strong>R2</strong></td><td>{row["y"]}</td><td>{row["q2"]:.2%}</td><td>{row["r2"]:g} pts</td></tr>
      </tbody></table><div class="pw-note">{escape(note)} Beliefs are pre-update.</div>
    </div>"""
    st.markdown(markup, unsafe_allow_html=True)


def chart_style(fig, height=310):
    fig.update_layout(height=height, margin=dict(l=8, r=10, b=5, t=20),
                      font=dict(family="Arial", color="#334155", size=12),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
                      legend=dict(orientation="h", y=1.04, x=0),
                      hovermode="x unified")
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#e2e8f0", zeroline=False)
    return fig


def trace_chart(traces, t):
    fig = go.Figure()
    for p, trace in traces.items():
        frame = pd.DataFrame(trace)
        rolling = frame.jobs.rolling(10, min_periods=1).mean()
        fig.add_trace(go.Scatter(x=frame.t, y=rolling, name=LABELS[p],
                                  line=dict(color=COLORS[p], width=2.7),
                                  hovertemplate="%{y:.2f} jobs/round<extra>%{fullData.name}</extra>"))
    fig.add_vrect(x0=100.5, x1=200.5, fillcolor="#f59e0b", opacity=0.11, line_width=0)
    fig.add_vline(x=t, line_dash="dot", line_color="#334155")
    fig.update_yaxes(range=[0, 2.06], title="Jobs / round")
    fig.update_xaxes(range=[1, 300], title="Round")
    return chart_style(fig)


def explanation_panel(trace, t):
    st.caption("Exact agent decision replay: same pre-round state and 3 RNG draws per robot.")
    for info in support.decisions(trace, t):
        st.markdown(f'**Robot {info["robot"]} → {info["action"]}** · previous {info["previous"]} · belief {info["q"]:.4f} → {info["next_q"]:.4f}')
        st.write(info["reason"])
        st.caption("Random draws (u, v, w): " + ", ".join(f"{v:.5f}" for v in info["draws"]))


def set_round(value):
    st.session_state["round_cursor"] = int(value)


def simulation_page():
    hero("Live simulation", "Replay actual robot decisions. Inspect how the rush incentive changes a decentralized allocation, round by round.")
    left, right, third = st.columns([1.6, 1, 1])
    with left:
        mode = st.selectbox("View", ["Adaptive vs Transfer", "Single policy"], key="view")
    with right:
        seed = int(st.number_input("Random seed", min_value=0, max_value=999999, value=0, step=1, key="demo_seed"))
    with third:
        playing = st.toggle("Autoplay", value=False, key="autoplay")
    if mode == "Single policy":
        policy = st.selectbox("Decision policy", list(metrics.POLICIES), index=4, format_func=lambda p: LABELS[p], key="demo_policy")
        policies = [policy]
        st.caption(DESCRIPTIONS[policy])
    else:
        policies = ["adaptive", "transfer"]
        st.caption("Matched seed and phase schedule. Only the rush transfer rule differs.")
    if "round_cursor" not in st.session_state:
        st.session_state.round_cursor = 101
    traces = {p: cached_replay(p, seed) for p in policies}

    @st.fragment(run_every=0.8 if playing else None)
    def replay_view():
        if playing and st.session_state.round_cursor < warehouse.TOTAL_ROUNDS:
            st.session_state.round_cursor += 1
        t = st.slider("Round", 1, warehouse.TOTAL_ROUNDS, key="round_cursor", disabled=playing)
        nav = st.columns(6)
        for col, title, value in zip(nav, ["Start", "Previous", "Next", "End normal", "Rush starts", "Recovery"],
                                     [1, max(1, t-1), min(300, t+1), 100, 101, 201]):
            col.button(title, on_click=set_round, args=(value,), disabled=playing, use_container_width=True)
        if playing and t == warehouse.TOTAL_ROUNDS:
            st.info("Replay complete. Turn off Autoplay to select another round.")
        phase = traces[policies[0]][t-1]["phase"]
        phase_strip(phase)
        cards = st.columns(len(policies))
        for col, p in zip(cards, policies):
            with col:
                round_board(traces[p][t-1])
        if len(policies) == 2:
            a, b = traces["adaptive"][t-1], traces["transfer"][t-1]
            m1, m2, m3 = st.columns(3)
            m1.metric("Round", f"{t} / 300")
            m2.metric("Transfer jobs change", f'{b["jobs"] - a["jobs"]:+d}', help="Transfer minus adaptive completed orders in this round.")
            m3.metric("Team reward change", f'{b["r1"]+b["r2"]-a["r1"]-a["r2"]:+g} pts')
        st.markdown("#### Throughput over the complete run")
        st.caption("Actual 10-round trailing average (first nine rounds use available observations). The vertical marker is the displayed round; orange band is rush.")
        st.plotly_chart(trace_chart(traces, t), use_container_width=True, config={"displayModeBar": False})
        if not playing:
            with st.expander("Inspect exact decision reasoning"):
                for p in policies:
                    st.markdown(f"**{LABELS[p]}**")
                    explanation_panel(traces[p], t)
            with st.expander("Inspect current round record"):
                rows = pd.DataFrame([traces[p][t-1] for p in policies])
                st.dataframe(rows, hide_index=True, use_container_width=True)
            st.download_button("Download selected replay CSV", pd.DataFrame([r for p in policies for r in traces[p]]).to_csv(index=False),
                               file_name=f"pickwise_seed_{seed}.csv", mime="text/csv", use_container_width=False)
    replay_view()


def experiment_page():
    hero("Experiment results", "Run the complete policy comparison through the production runner. Explore mean performance and seed-to-seed variability.")
    n = st.select_slider("Seeds per policy (0 to n−1)", options=[1, 5, 10, 20, 30], value=30, key="n_seeds")
    summary, pairs, stats = cached_batch(n)
    table = pd.DataFrame(summary)
    lookup = {(r["policy"], r["phase"]): r for r in summary}
    a, b = lookup["adaptive", "rush"], lookup["transfer", "rush"]
    cols = st.columns(4)
    cols[0].metric("Validated rounds", f"{6*n*warehouse.TOTAL_ROUNDS:,}")
    cols[1].metric("Transfer rush throughput", f'{b["throughput_mean"]:.3f}', f'{stats["mean_difference"]:+.3f} vs adaptive')
    cols[2].metric("Transfer duplicate rate", f'{b["duplicate_rate_mean"]:.2f}%', f'{b["duplicate_rate_mean"]-a["duplicate_rate_mean"]:+.2f} pp', delta_color="inverse")
    cols[3].metric("Positive paired seeds", f'{stats["positive"]}/{stats["pairs"]}')
    st.caption("Metrics use the same seed range for each policy. Fixed split is the centralized coordinated reference, not decentralized intelligence.")
    metric_specs = {"Throughput (jobs/round)":("throughput", "Jobs / round"),
                    "Duplicate rate (%)":("duplicate_rate","Duplicate rounds (%)"),
                    "Team payoff (points/round)":("team_payoff","Team points / round"),
                    "Reward gap (points/round)":("reward_gap","Absolute reward gap")}
    chosen = st.selectbox("Comparison metric", list(metric_specs), key="analysis_metric")
    metric, axis = metric_specs[chosen]
    fig = go.Figure()
    for p in metrics.POLICIES:
        rows = [lookup[p, ph] for ph in metrics.PHASES]
        errors = [r[f"{metric}_sd"] or 0.0 for r in rows]
        fig.add_bar(x=[PHASES[r["phase"]] for r in rows], y=[r[f"{metric}_mean"] for r in rows],
                    error_y=dict(type="data", array=errors, visible=n>1, thickness=1.2),
                    name=LABELS[p], marker_color=COLORS[p],
                    hovertemplate="%{y:.3f}<extra>%{fullData.name}</extra>")
    fig.update_layout(barmode="group", hovermode="closest")
    fig.update_yaxes(title=axis, rangemode="tozero")
    st.plotly_chart(chart_style(fig, 365), use_container_width=True, config={"displayModeBar":False})
    st.caption("Error bars are ±1 sample standard deviation of seed means (shown only when at least two seeds are used).")
    pcol,rcol=st.columns([1.4,1])
    with pcol:
        st.markdown("#### Paired rush improvement")
        paired_fig=go.Figure(go.Bar(x=[p["seed"] for p in pairs], y=[p["difference"] for p in pairs],
                              marker_color=["#0f9488" if p["difference"]>0 else "#be123c" if p["difference"]<0 else "#64748b" for p in pairs],
                              hovertemplate="Seed %{x}<br>%{y:+.3f} jobs/round<extra></extra>"))
        paired_fig.add_hline(y=stats["mean_difference"], line_dash="dash", line_color="#334155",
                            annotation_text=f'Mean {stats["mean_difference"]:+.3f}', annotation_position="top right")
        paired_fig.update_xaxes(title="Matched seed", dtick=max(1, n//10))
        paired_fig.update_yaxes(title="Transfer − Adaptive")
        st.plotly_chart(chart_style(paired_fig, 280), use_container_width=True, config={"displayModeBar":False})
    with rcol:
        st.markdown("#### Rush performance")
        rush=table[table.phase=="rush"].copy()
        rush["policy"]=rush.policy.map(LABELS)
        st.dataframe(rush[["policy","throughput_mean","team_payoff_mean","reward_gap_mean"]].rename(columns={
            "policy":"Policy","throughput_mean":"Jobs/round","team_payoff_mean":"Team pts","reward_gap_mean":"Reward gap"}),
            hide_index=True, use_container_width=True, column_config={
                "Jobs/round":st.column_config.NumberColumn(format="%.3f"),
                "Team pts":st.column_config.NumberColumn(format="%.2f"),
                "Reward gap":st.column_config.NumberColumn(format="%.2f")})
        st.caption(f'{stats["positive"]} positive · {stats["zero"]} zero · {stats["negative"]} negative. Reward gap may increase even when throughput improves.')
    with st.expander("Recovery metrics"):
        rec=table[table.phase=="recovery"][["policy","recovered_runs","unrecovered_runs","recovery_time_mean","recovery_time_sd"]].copy()
        rec["policy"]=rec.policy.map(LABELS)
        st.dataframe(rec.rename(columns={"policy":"Policy","recovered_runs":"Recovered","unrecovered_runs":"Unrecovered",
                                        "recovery_time_mean":"Mean rounds (conditional)","recovery_time_sd":"SD"}),
                     hide_index=True,use_container_width=True)
        st.caption("Recovery = first consecutive 10-round window with at least 18 completed jobs. Unrecovered runs are counted separately.")
    with st.expander("Full aggregate results"):
        st.dataframe(table, hide_index=True, use_container_width=True)
    one,two=st.columns(2)
    one.download_button("Download aggregate CSV",table.to_csv(index=False),file_name=f"summary_{n}_seeds.csv",mime="text/csv")
    two.download_button("Download matched-pair CSV",pd.DataFrame(pairs).to_csv(index=False),file_name=f"paired_rush_{n}_seeds.csv",mime="text/csv")


def theory_page():
    hero("Game theory lab", "Inspect the production payoff matrix, strict elimination, best responses and computed Nash equilibria.")
    scenario=st.radio("Game scenario", ["Normal / recovery","Rush — no transfer","Rush — transfer"], horizontal=True, key="game_scenario")
    b,k={"Normal / recovery":(warehouse.NORMAL_B_VALUE,0),
         "Rush — no transfer":(warehouse.RUSH_B_VALUE,0),
         "Rush — transfer":(warehouse.RUSH_B_VALUE,warehouse.RUSH_TRANSFER)}[scenario]
    matrix, reduction, solution=support.game_analysis(b,k)
    m1,m2,m3=st.columns(3)
    m1.metric("Order A",f"{warehouse.A_VALUE:g} pts")
    m2.metric("Order B",f"{b:g} pts")
    m3.metric("Split transfer k",f"{k:g} pts")
    c1,c2=st.columns([1.3,1])
    with c1:
        st.markdown("#### Normal-form payoff matrix")
        payoff=pd.DataFrame([[f"({matrix[x,y][0]:g}, {matrix[x,y][1]:g})" for y in ACTIONS] for x in ACTIONS],
                            index=[f"R1: {x}" for x in ACTIONS],columns=[f"R2: {y}" for y in ACTIONS])
        def mark(row):
            x=row.name[-1]
            return ["background-color:#d1fae5;color:#065f46;font-weight:bold" if (x,y) in solution.pure else "" for y in ACTIONS]
        st.dataframe(payoff.style.apply(mark,axis=1),use_container_width=True)
        st.caption("Cells (R1 reward, R2 reward). Green = pure Nash equilibrium. W means wait.")
    with c2:
        st.markdown("#### Equilibria & rationalizable strategies")
        st.write("**Pure Nash:** " + (", ".join(f"({x}, {y})" for x,y in solution.pure) or "None"))
        st.write("**Surviving R1:** " + ", ".join(reduction.r1))
        st.write("**Surviving R2:** " + ", ".join(reduction.r2))
        if solution.mixed:
            st.write(f"**Interior A/B mixed Nash:** R1 P(A) = {solution.mixed[0]:.4f}; R2 P(A) = {solution.mixed[1]:.4f}")
        else:
            st.write("**Interior A/B mixed Nash:** None")
        if scenario=="Normal / recovery":
            leader, replies=equilibria.observed_normal(matrix)
            st.write(f"**Observed sequential game:** R1 picks {leader}; R2 replies {replies[leader]}.")
    with st.expander("Strict dominance elimination log", expanded=False):
        if reduction.log:
            st.dataframe(pd.DataFrame([{"Robot":d.player,"Removed":d.removed,"Dominating action":d.dominator} for d in reduction.log]),
                         hide_index=True,use_container_width=True)
        else:
            st.write("No strictly dominated action was eliminated.")
    st.markdown("#### Belief-based expected payoff")
    q=st.slider("Belief q = probability that the other robot chooses A (conditional on A/B)",0.0,1.0,0.5,0.01,key="belief_q")
    ea,eb=responses.scores(q,b,k)
    e1,e2,e3=st.columns(3)
    e1.metric("Expected A",f"{ea:.2f} pts")
    e2.metric("Expected B",f"{eb:.2f} pts")
    e3.metric("Best response (A/B)","A" if ea>eb else "B" if eb>ea else "A or B")
    qs=[i/100 for i in range(101)]
    scores=[responses.scores(p,b,k) for p in qs]
    fig=go.Figure()
    fig.add_scatter(x=qs,y=[s[0] for s in scores],name="Expected payoff A",line=dict(color="#2563eb",width=3))
    fig.add_scatter(x=qs,y=[s[1] for s in scores],name="Expected payoff B",line=dict(color="#d97706",width=3))
    fig.add_vline(x=q,line_dash="dot",line_color="#334155")
    fig.update_xaxes(title="Belief q = P(other selects A)")
    fig.update_yaxes(title="Expected points")
    st.plotly_chart(chart_style(fig,310),use_container_width=True,config={"displayModeBar":False})
    st.caption("The solver and expected scores call M2/M3 directly; an interior mixed equilibrium is not the adaptive policy.")
    with st.expander("Observed-game diagrams"):
        path=ROOT/"figures"/"m3_game_trees.png"
        if path.exists():
            st.image(str(path),use_container_width=True)
        else:
            st.caption("The existing team figure was not found in figures/.")


with st.sidebar:
    st.markdown("## PickWise")
    st.caption("Game theory · multi-agent system")
    page=st.radio("Workspace",["Live simulation","Warehouse simulator","Experiment results","Game theory lab"],label_visibility="collapsed",key="page")
    st.divider()
    st.markdown("**Demo sequence**")
    st.write("1. Replay round 100 → 101\n2. Watch warehouse navigation\n3. Compare results and payoff incentives")
    st.divider()
    st.caption("Game decisions and illustrative grid navigation are separate. The UI does not write team results files.")

if page=="Live simulation":
    simulation_page()
elif page=="Warehouse simulator":
    render_navigation_page(hero, LABELS)
elif page=="Experiment results":
    experiment_page()
else:
    theory_page()
