"""Streamlit view for the optional discrete A* navigation layer."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dashboard_support
import metrics
import warehouse_navigation as nav

ROBOT_COLORS = ("#2563eb", "#0f766e")
PHASE_LABELS = {"normal": "Normal", "rush": "Rush", "recovery": "Recovery"}


@st.cache_data(show_spinner=False)
def replay(policy, seed):
    return dashboard_support.replay(policy, seed)


@st.cache_data(show_spinner=False)
def navigation(x, y):
    return nav.plan_navigation(x, y)


def reset_tick():
    st.session_state.nav_tick = 0


def jump_to_round(value):
    st.session_state.nav_round = value
    reset_tick()


def set_tick(value):
    st.session_state.nav_tick = int(value)


def move_count(route, tick):
    cutoff = min(tick, route.finish_tick)
    return sum(a != b for a, b in zip(route.cells[:cutoff], route.cells[1:cutoff+1]))


def map_figure(result, tick):
    """Illustrative grid, actual planned cells; one tick = one grid step/wait."""
    fig = go.Figure()
    for x0, x1, y0, y1 in nav.SHELVES:
        fig.add_shape(type="rect", x0=x0-.46, x1=x1+.46, y0=y0-.46, y1=y1+.46,
                      fillcolor="#526377", line=dict(color="#394b60",width=1), layer="below")
        for y in range(y0,y1):
            fig.add_shape(type="line",x0=x0-.42,x1=x1+.42,y0=y+.5,y1=y+.5,
                          line=dict(color="#8493a4",width=1),layer="below")
        for x in range(x0,x1):
            fig.add_shape(type="line",x0=x+.5,x1=x+.5,y0=y0-.42,y1=y1+.42,
                          line=dict(color="#8493a4",width=1),layer="below")
    for i, (label, cell) in enumerate(nav.DESTINATIONS.items()):
        x,y=cell
        color="#2563eb" if label=="A" else "#d97706"
        fig.add_shape(type="rect", x0=x-.46,x1=x+.46,y0=y-.46,y1=y+.46,
                     fillcolor="#dbeafe" if label=="A" else "#ffedd5",
                     line=dict(color=color,width=2),layer="below")
        fig.add_annotation(x=x,y=y+.75,text=f"<b>ORDER {label}</b>",showarrow=False,
                           font=dict(color=color,size=12),yanchor="bottom")
    for rid,(x,y) in enumerate(nav.DOCKS,1):
        fig.add_shape(type="rect",x0=x-.44,x1=x+.44,y0=y-.44,y1=y+.44,
                      fillcolor="#e2e8f0",line=dict(color="#94a3b8",width=1.5),layer="below")
        fig.add_annotation(x=x,y=y-.65,text=f"Dock {rid}",showarrow=False,
                           font=dict(color="#64748b",size=10),yanchor="top")
    # Thin dashed lines preview the planned full trip. Thick solid lines show the
    # elapsed trajectory. Robot markers appear last so they stay visible.
    for rid,route in enumerate(result.routes):
        color=ROBOT_COLORS[rid]
        full=route.cells
        fig.add_trace(go.Scatter(x=[p[0] for p in full],y=[p[1] for p in full],mode="lines",
                                 line=dict(color=color,width=2,dash="dot"),opacity=.46,
                                 hoverinfo="skip",showlegend=False))
        visited=full[:min(tick,route.finish_tick)+1]
        fig.add_trace(go.Scatter(x=[p[0] for p in visited],y=[p[1] for p in visited],mode="lines",
                                 line=dict(color=color,width=3),hoverinfo="skip",showlegend=False))
    for rid,route in enumerate(result.routes):
        x,y=nav.position(route.cells,tick)
        fig.add_trace(go.Scatter(x=[x],y=[y],mode="markers+text",text=[f"R{rid+1}"],
                                 textposition="middle center",textfont=dict(color="white",size=11),
                                 marker=dict(size=27,color=ROBOT_COLORS[rid],symbol="square",
                                             line=dict(color="white",width=1.5)),
                                 name=f"Robot {rid+1}",
                                 hovertemplate=f"Robot {rid+1}<br>Cell (%{{x}}, %{{y}})<br>{route.status_at(tick)}<extra></extra>",
                                 showlegend=False))
    fig.update_layout(height=400,margin=dict(l=4,r=4,t=10,b=8),showlegend=False,
                      paper_bgcolor="#ffffff",plot_bgcolor="#f1f5f9",
                      dragmode=False,hovermode="closest")
    fig.update_xaxes(range=[-.55,nav.WIDTH-.45],dtick=1,showticklabels=False,
                     gridcolor="#dce4ec",zeroline=False,fixedrange=True)
    fig.update_yaxes(range=[-1.0,nav.HEIGHT-.12],dtick=1,showticklabels=False,
                     gridcolor="#dce4ec",zeroline=False,scaleanchor="x",scaleratio=1,
                     fixedrange=True)
    return fig


def board(row, result, tick, label):
    st.markdown(f"#### {label}")
    if row["duplicate"]:
        st.warning(f'Game action: {row["x"]}/{row["y"]} — duplicate claim. Job counted once.', icon="⚠️")
    else:
        st.success(f'Game action: {row["x"]}/{row["y"]} — {row["jobs"]} distinct job(s).', icon="✅")
    k1,k2,k3=st.columns(3)
    k1.metric("Game jobs",f'{row["jobs"]}/2')
    k2.metric("Game points",f'{row["r1"]+row["r2"]:g}')
    k3.metric("Transfer k",f'{row["k"]:g}')
    st.plotly_chart(map_figure(result,tick),use_container_width=True,
                    config={"displayModeBar":False,"scrollZoom":False},
                    key=f"nav_plot_{row['policy']}")
    st.caption("Shelves are obstacles · blue R1 · teal R2 · dotted planned route · solid travelled route")
    status=pd.DataFrame([{"Robot":f"R{i+1}","Target":r.action,
                          "Cell":str(nav.position(r.cells,tick)),"Travelled":move_count(r,tick),
                          "State":r.status_at(tick)}
                         for i,r in enumerate(result.routes)])
    st.dataframe(status,hide_index=True,use_container_width=True)
    st.markdown("**Navigation plan — independent of game rewards**")
    k1,k2,k3=st.columns(3)
    k1.metric("Route steps",sum(r.moves for r in result.routes),help="Total grid-cell movement, both trips, including return.")
    k2.metric("Trip ticks",result.horizon,help="Makespan in discrete simulation ticks, not physical seconds.")
    k3.metric("Unsafe ticks",len(nav.unsafe_ticks(result)),help="Verified vertex and opposite-direction edge conflicts in the scheduled plan.")
    with st.expander(f"Route details · {label}", expanded=False):
        st.write(f"Traffic waits: {sum(r.wait_ticks for r in result.routes)} ticks (one service dwell per visiting robot excluded).")
        st.write(f"Independent static routes would have {len(nav.independent_conflict_ticks(row['y'],result))} unsafe tick(s) in this layout.")
        st.caption("R1 has scheduling priority. R2 uses space-time A* against R1's reservation table. Both return to their own dock; W remains parked.")
        st.dataframe(pd.DataFrame([{"Robot":f"R{i+1}","Arrival tick":r.arrival_tick,
                                    "Return tick":r.finish_tick,"Moves":r.moves,
                                    "Traffic waits":r.wait_ticks} for i,r in enumerate(result.routes)]),
                     hide_index=True,use_container_width=True)


def render_navigation_page(hero, labels):
    hero("Warehouse simulator", "A* routes on a discrete warehouse grid. Watch the real game decisions turn into obstacle-free robot motion with collision-aware scheduling.")
    st.caption("Illustrative kinematic grid model — no real robot dynamics, acceleration, sensors or physical time. Original game payoffs and results remain unchanged.")
    cols=st.columns([1.5,1,1])
    with cols[0]:
        mode=st.selectbox("Navigation view",["Adaptive vs Transfer","Single policy"],key="nav_mode",on_change=reset_tick)
    with cols[1]:
        seed=int(st.number_input("Navigation seed",min_value=0,max_value=999999,value=0,key="nav_seed",on_change=reset_tick))
    with cols[2]:
        speed=st.selectbox("Playback speed",["Slow","Normal","Fast"],index=1,key="nav_speed")
    if mode=="Single policy":
        p=st.selectbox("Navigation policy",list(metrics.POLICIES),index=4,
                       format_func=lambda p:labels[p],key="nav_policy",on_change=reset_tick)
        policies=[p]
    else:
        policies=["adaptive","transfer"]
    if "nav_round" not in st.session_state:
        st.session_state.nav_round=101
    t=st.slider("Game round (production decision)",1,300,key="nav_round",on_change=reset_tick)
    quick=st.columns(3)
    quick[0].button("Round 100 · Normal",on_click=jump_to_round,args=(100,),use_container_width=True)
    quick[1].button("Round 101 · Rush",on_click=jump_to_round,args=(101,),use_container_width=True)
    quick[2].button("Round 201 · Recovery",on_click=jump_to_round,args=(201,),use_container_width=True)
    rows={p:replay(p,seed)[t-1] for p in policies}
    plans={p:navigation(r["x"],r["y"]) for p,r in rows.items()}
    horizon=max(n.horizon for n in plans.values())
    st.info(f"Game round {t} · {PHASE_LABELS[rows[policies[0]]['phase']]} · matched seed {seed}. The movement timeline below restarts at each selected game round.")
    if "nav_tick" not in st.session_state:
        st.session_state.nav_tick=0
    if st.session_state.nav_tick>horizon:
        st.session_state.nav_tick=0
    autoplay=st.toggle("Play navigation animation",value=False,key="nav_autoplay")
    interval={"Slow":1.0,"Normal":0.65,"Fast":0.4}[speed]

    @st.fragment(run_every=interval if autoplay else None)
    def animation():
        if autoplay and st.session_state.nav_tick<horizon:
            st.session_state.nav_tick+=1
        if horizon:
            tick=st.slider("Movement tick",0,horizon,key="nav_tick",disabled=autoplay)
        else:
            tick=0
            st.caption("No route required: both robots remain at their docks.")
        commands=st.columns(4)
        for col,label,val in zip(commands,["Reset to docks","Previous tick","Next tick","Finish"],
                                 [0,max(0,tick-1),min(horizon,tick+1),horizon]):
            col.button(label,on_click=set_tick,args=(val,),disabled=autoplay,use_container_width=True)
        st.progress(tick/horizon if horizon else 1.0,text=f"Movement tick {tick}/{horizon}" if horizon else "No movement")
        if autoplay and tick==horizon:
            st.caption("Trip finished. Turn off Play to reset or step manually.")
        boards=st.columns(len(policies))
        for col,p in zip(boards,policies):
            with col:
                board(rows[p],plans[p],tick,labels[p])
        if len(policies)==2:
            a,b=plans["adaptive"],plans["transfer"]
            a_steps=sum(r.moves for r in a.routes)
            b_steps=sum(r.moves for r in b.routes)
            st.markdown("#### Navigation comparison for this game round")
            c1,c2,c3=st.columns(3)
            c1.metric("Transfer − adaptive steps",f"{b_steps-a_steps:+d}",help="Simulated grid steps only; not part of the game objective.")
            c2.metric("Transfer − adaptive trip ticks",f"{b.horizon-a.horizon:+d}")
            c3.metric("Game jobs change",f'{rows["transfer"]["jobs"]-rows["adaptive"]["jobs"]:+d}')
        st.caption("A duplicate order claim is a strategic allocation conflict, not a physical collision. The collision-free schedule does not change who receives the original game payoff.")
    animation()
