from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).parent
COUNT = "신규등록 대수"
GROUP = "비교 그룹"


def chart(frame, x, color, period, trend=False):
    if frame.empty:
        st.info("선택 범위에 자료 없음")
        return
    if trend:
        fig = px.line(frame, x=x, y=COUNT, color=color, markers=True)
    else:
        fig = px.bar(frame, x=x, y=COUNT, color=color, text_auto=",d")
    fig.update_traces(hovertemplate=("%{x}" if trend else period + " · %{x}") +
                      "<br>%{y:,d}대<extra>%{fullData.name}</extra>")
    fig.update_xaxes(type="category")
    fig.update_yaxes(rangemode="tozero", tickformat=",d")
    st.plotly_chart(fig, width="stretch")


def render():
    data = pd.read_csv(ROOT / "ev_registrations.csv")
    months = sorted(data["기간"].unique())
    start, end = st.sidebar.select_slider("기간", months, value=(months[0], months[-1]))
    groups = st.sidebar.multiselect("비교 그룹", data[GROUP].unique(), default=data[GROUP].unique())
    scoped = data[data[GROUP].isin(groups)]
    brands = st.sidebar.multiselect("브랜드", sorted(scoped["브랜드"].unique()),
                                    placeholder="선택한 그룹의 모든 브랜드")
    if brands:
        scoped = scoped[scoped["브랜드"].isin(brands)]
    models = st.sidebar.multiselect("모델", sorted(scoped["모델"].unique()), placeholder="모든 확인 모델")
    if models:
        scoped = scoped[scoped["모델"].isin(models)]
    selected = scoped[scoped["기간"].between(start, end)]
    period = start if start == end else f"{start} ~ {end}"
    st.title("수입 전기차 신규등록")
    st.caption("국내 신차 등록 · 승용차 및 픽업 · 마지막 집계 2025년 12월")
    st.write("집계 대상 브랜드  ·  " + " · ".join(sorted(data["브랜드"].unique())))
    st.caption("공개 월표에서 BEV로 식별한 모델만 더했습니다. 5대 미만 비공개 및 구동 방식 미확인 모델은 합계에서 제외합니다.")
    active = [m for m in months if start <= m <= end]
    previous = [(pd.Period(m, freq="M") - len(active)).strftime("%Y-%m") for m in active]
    prior = scoped[scoped["기간"].isin(previous)]
    def coverage(frame, periods):
        return [set(frame.loc[frame["기간"].eq(m), "모델"]) for m in periods]
    delta = None
    if coverage(selected, active) == coverage(prior, previous) and prior[COUNT].sum() > 0:
        delta = f"{(selected[COUNT].sum() / prior[COUNT].sum() - 1):+.1%} · 직전 동일 길이 기간"
    st.metric("집계 대상 브랜드 합계 · 확인 모델 소계", "자료 없음" if selected.empty else
              f"{selected[COUNT].sum():,}대", delta)
    st.caption(f"집계 기간 {period}")
    st.subheader("그룹별 월간 신규등록 추이")
    common = selected.groupby("모델")["기간"].nunique()
    balanced = selected[selected["모델"].isin(common[common == len(active)].index)]
    st.caption(f"{period} · 모든 선택 월에 대수가 확인된 공통 모델 {balanced['모델'].nunique()}종")
    chart(balanced.groupby(["기간", GROUP], as_index=False)[COUNT].sum(), "기간", GROUP, period, True)
    st.subheader("기존 수입차 브랜드 비교")
    st.caption(f"{period} · 선택한 브랜드의 확인 모델 소계")
    traditional = selected[selected[GROUP] == "기존 수입차 브랜드"]
    chart(traditional.groupby("브랜드", as_index=False)[COUNT].sum().sort_values(COUNT, ascending=False),
          "브랜드", "브랜드", period)
    st.subheader("모델별 신규등록 순위")
    st.caption(f"{period} · 공개 대수가 있는 월의 합계")
    ranking = selected.groupby(["브랜드", "모델"], as_index=False)[COUNT].sum().sort_values(COUNT, ascending=False)
    chart(ranking, "모델", "브랜드", period)
    with st.expander("모델별 월 자료와 출처"):
        if not scoped.empty:
            grid = scoped.pivot(index=["브랜드","모델"], columns="기간", values=COUNT).reindex(columns=active)
            st.dataframe(grid.astype("Int64").astype("string").fillna("자료 없음"))
    st.markdown((ROOT / "EV_SOURCES.md").read_text(encoding="utf-8"))
