"""
Snowflake AI サービス利用クレジット可視化ダッシュボード
"""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(
    page_title="AI Services Credit Usage",
    page_icon="🤖",
    layout="wide"
)

st.title("Snowflake AI サービス利用クレジット ダッシュボード")

# Snowflake接続
conn = st.connection("snowflake")


@st.cache_data(ttl=600)
def load_cortex_aisql_usage(start_date: str, end_date: str) -> pd.DataFrame:
    """Cortex AI SQL Functions の利用履歴を取得"""
    query = f"""
    SELECT 
        DATE_TRUNC('DAY', USAGE_TIME) AS USAGE_DATE,
        MODEL_NAME,
        FUNCTION_NAME,
        SUM(TOKEN_CREDITS) AS TOTAL_CREDITS,
        SUM(TOKENS) AS TOTAL_TOKENS,
        COUNT(*) AS REQUEST_COUNT
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AISQL_USAGE_HISTORY
    WHERE USAGE_TIME >= '{start_date}'
      AND USAGE_TIME < '{end_date}'
    GROUP BY 1, 2, 3
    ORDER BY 1 DESC
    """
    return conn.query(query)


@st.cache_data(ttl=600)
def load_cortex_analyst_usage(start_date: str, end_date: str) -> pd.DataFrame:
    """Cortex Analyst の利用履歴を取得"""
    query = f"""
    SELECT 
        DATE_TRUNC('DAY', START_TIME) AS USAGE_DATE,
        USERNAME,
        SUM(CREDITS) AS TOTAL_CREDITS,
        SUM(REQUEST_COUNT) AS TOTAL_REQUESTS
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_ANALYST_USAGE_HISTORY
    WHERE START_TIME >= '{start_date}'
      AND START_TIME < '{end_date}'
    GROUP BY 1, 2
    ORDER BY 1 DESC
    """
    return conn.query(query)


@st.cache_data(ttl=600)
def load_cortex_search_usage(start_date: str, end_date: str) -> pd.DataFrame:
    """Cortex Search の利用履歴を取得"""
    query = f"""
    SELECT 
        DATE_TRUNC('DAY', USAGE_DATE) AS USAGE_DATE,
        DATABASE_NAME,
        SCHEMA_NAME,
        SERVICE_NAME,
        CONSUMPTION_TYPE,
        SUM(CREDITS) AS TOTAL_CREDITS
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_SEARCH_DAILY_USAGE_HISTORY
    WHERE USAGE_DATE >= '{start_date}'
      AND USAGE_DATE < '{end_date}'
    GROUP BY 1, 2, 3, 4, 5
    ORDER BY 1 DESC
    """
    return conn.query(query)


@st.cache_data(ttl=600)
def load_cortex_fine_tuning_usage(start_date: str, end_date: str) -> pd.DataFrame:
    """Cortex Fine-tuning の利用履歴を取得"""
    query = f"""
    SELECT 
        DATE_TRUNC('DAY', START_TIME) AS USAGE_DATE,
        MODEL_NAME,
        SUM(TOKEN_CREDITS) AS TOTAL_CREDITS,
        SUM(TOKENS) AS TOTAL_TOKENS
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_FINE_TUNING_USAGE_HISTORY
    WHERE START_TIME >= '{start_date}'
      AND START_TIME < '{end_date}'
    GROUP BY 1, 2
    ORDER BY 1 DESC
    """
    return conn.query(query)


@st.cache_data(ttl=600)
def load_cortex_document_processing_usage(start_date: str, end_date: str) -> pd.DataFrame:
    """Cortex Document Processing の利用履歴を取得"""
    query = f"""
    SELECT 
        DATE_TRUNC('DAY', START_TIME) AS USAGE_DATE,
        FUNCTION_NAME,
        MODEL_NAME,
        SUM(CREDITS_USED) AS TOTAL_CREDITS,
        SUM(PAGE_COUNT) AS TOTAL_PAGES,
        SUM(DOCUMENT_COUNT) AS TOTAL_DOCUMENTS
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_DOCUMENT_PROCESSING_USAGE_HISTORY
    WHERE START_TIME >= '{start_date}'
      AND START_TIME < '{end_date}'
    GROUP BY 1, 2, 3
    ORDER BY 1 DESC
    """
    return conn.query(query)


def aggregate_by_period(df: pd.DataFrame, date_col: str, value_col: str, period: str) -> pd.DataFrame:
    """指定した期間で集計"""
    if df.empty:
        return df
    
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col])
    
    if period == "日次":
        df["PERIOD"] = df[date_col].dt.date
    elif period == "週次":
        df["PERIOD"] = df[date_col].dt.to_period("W").dt.start_time.dt.date
    else:  # 月次
        df["PERIOD"] = df[date_col].dt.to_period("M").dt.start_time.dt.date
    
    return df.groupby("PERIOD")[value_col].sum().reset_index()


# サイドバー: フィルタ設定
with st.sidebar:
    st.header("フィルタ設定")
    
    # 期間選択
    st.subheader("期間選択")
    default_end = datetime.now().date()
    default_start = default_end - timedelta(days=30)
    
    date_range = st.date_input(
        "日付範囲",
        value=(default_start, default_end),
        max_value=default_end
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = date_range[0]
        end_date = default_end
    
    # 集計期間
    st.subheader("集計期間")
    aggregation_period = st.radio(
        "集計単位",
        options=["日次", "週次", "月次"],
        horizontal=True
    )
    
    # サービス選択
    st.subheader("サービス選択")
    services = st.multiselect(
        "表示するサービス",
        options=[
            "Cortex AI Functions",
            "Cortex Analyst",
            "Cortex Search",
            "Cortex Fine-tuning",
            "Document Processing"
        ],
        default=[
            "Cortex AI Functions",
            "Cortex Analyst",
            "Cortex Search",
            "Cortex Fine-tuning",
            "Document Processing"
        ]
    )

# 日付フォーマット
start_str = start_date.strftime("%Y-%m-%d")
end_str = (end_date + timedelta(days=1)).strftime("%Y-%m-%d")

# データ読み込み
aisql_df = pd.DataFrame()
analyst_df = pd.DataFrame()
search_df = pd.DataFrame()
finetuning_df = pd.DataFrame()
docproc_df = pd.DataFrame()

if "Cortex AI Functions" in services:
    aisql_df = load_cortex_aisql_usage(start_str, end_str)

if "Cortex Analyst" in services:
    analyst_df = load_cortex_analyst_usage(start_str, end_str)

if "Cortex Search" in services:
    search_df = load_cortex_search_usage(start_str, end_str)

if "Cortex Fine-tuning" in services:
    finetuning_df = load_cortex_fine_tuning_usage(start_str, end_str)

if "Document Processing" in services:
    docproc_df = load_cortex_document_processing_usage(start_str, end_str)

# 総クレジット計算
total_aisql = aisql_df["TOTAL_CREDITS"].sum() if not aisql_df.empty else 0
total_analyst = analyst_df["TOTAL_CREDITS"].sum() if not analyst_df.empty else 0
total_search = search_df["TOTAL_CREDITS"].sum() if not search_df.empty else 0
total_finetuning = finetuning_df["TOTAL_CREDITS"].sum() if not finetuning_df.empty else 0
total_docproc = docproc_df["TOTAL_CREDITS"].sum() if not docproc_df.empty else 0
grand_total = total_aisql + total_analyst + total_search + total_finetuning + total_docproc

# KPIセクション
st.subheader("クレジット消費サマリー")
with st.container(horizontal=True):
    st.metric("総クレジット消費", f"{grand_total:,.4f}", border=True)
    if "Cortex AI Functions" in services:
        st.metric("AI Functions", f"{total_aisql:,.4f}", border=True)
    if "Cortex Analyst" in services:
        st.metric("Analyst", f"{total_analyst:,.4f}", border=True)
    if "Cortex Search" in services:
        st.metric("Search", f"{total_search:,.4f}", border=True)
    if "Cortex Fine-tuning" in services:
        st.metric("Fine-tuning", f"{total_finetuning:,.4f}", border=True)
    if "Document Processing" in services:
        st.metric("Doc Processing", f"{total_docproc:,.4f}", border=True)

# サービス別内訳チャート
st.subheader("サービス別クレジット内訳")
breakdown_data = []
if total_aisql > 0:
    breakdown_data.append({"サービス": "AI Functions", "クレジット": total_aisql})
if total_analyst > 0:
    breakdown_data.append({"サービス": "Analyst", "クレジット": total_analyst})
if total_search > 0:
    breakdown_data.append({"サービス": "Search", "クレジット": total_search})
if total_finetuning > 0:
    breakdown_data.append({"サービス": "Fine-tuning", "クレジット": total_finetuning})
if total_docproc > 0:
    breakdown_data.append({"サービス": "Doc Processing", "クレジット": total_docproc})

if breakdown_data:
    breakdown_df = pd.DataFrame(breakdown_data)
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.bar_chart(breakdown_df, x="サービス", y="クレジット", horizontal=True)
    with col2:
        with st.container(border=True):
            st.dataframe(breakdown_df, hide_index=True, use_container_width=True)
else:
    st.info("選択した期間にデータがありません。")

# 時系列チャート
st.subheader(f"クレジット消費推移（{aggregation_period}）")

# 各サービスの時系列データを統合
time_series_data = []

if not aisql_df.empty:
    agg_aisql = aggregate_by_period(aisql_df, "USAGE_DATE", "TOTAL_CREDITS", aggregation_period)
    agg_aisql["サービス"] = "AI Functions"
    agg_aisql.columns = ["日付", "クレジット", "サービス"]
    time_series_data.append(agg_aisql)

if not analyst_df.empty:
    agg_analyst = aggregate_by_period(analyst_df, "USAGE_DATE", "TOTAL_CREDITS", aggregation_period)
    agg_analyst["サービス"] = "Analyst"
    agg_analyst.columns = ["日付", "クレジット", "サービス"]
    time_series_data.append(agg_analyst)

if not search_df.empty:
    agg_search = aggregate_by_period(search_df, "USAGE_DATE", "TOTAL_CREDITS", aggregation_period)
    agg_search["サービス"] = "Search"
    agg_search.columns = ["日付", "クレジット", "サービス"]
    time_series_data.append(agg_search)

if not finetuning_df.empty:
    agg_ft = aggregate_by_period(finetuning_df, "USAGE_DATE", "TOTAL_CREDITS", aggregation_period)
    agg_ft["サービス"] = "Fine-tuning"
    agg_ft.columns = ["日付", "クレジット", "サービス"]
    time_series_data.append(agg_ft)

if not docproc_df.empty:
    agg_dp = aggregate_by_period(docproc_df, "USAGE_DATE", "TOTAL_CREDITS", aggregation_period)
    agg_dp["サービス"] = "Doc Processing"
    agg_dp.columns = ["日付", "クレジット", "サービス"]
    time_series_data.append(agg_dp)

if time_series_data:
    combined_ts = pd.concat(time_series_data, ignore_index=True)
    with st.container(border=True):
        st.line_chart(combined_ts, x="日付", y="クレジット", color="サービス")
else:
    st.info("選択した期間にデータがありません。")

# 詳細タブ
st.subheader("サービス別詳細")
tabs = st.tabs([s for s in services])

for i, service in enumerate(services):
    with tabs[i]:
        if service == "Cortex AI Functions" and not aisql_df.empty:
            col1, col2 = st.columns(2)
            with col1:
                with st.container(border=True):
                    st.markdown("**モデル別クレジット**")
                    model_summary = aisql_df.groupby("MODEL_NAME").agg({
                        "TOTAL_CREDITS": "sum",
                        "TOTAL_TOKENS": "sum",
                        "REQUEST_COUNT": "sum"
                    }).reset_index()
                    model_summary.columns = ["モデル", "クレジット", "トークン", "リクエスト数"]
                    st.dataframe(model_summary, hide_index=True, use_container_width=True)
            with col2:
                with st.container(border=True):
                    st.markdown("**関数別クレジット**")
                    func_summary = aisql_df.groupby("FUNCTION_NAME").agg({
                        "TOTAL_CREDITS": "sum",
                        "REQUEST_COUNT": "sum"
                    }).reset_index()
                    func_summary.columns = ["関数", "クレジット", "リクエスト数"]
                    st.dataframe(func_summary, hide_index=True, use_container_width=True)
            
            with st.container(border=True):
                st.markdown("**詳細データ**")
                st.dataframe(aisql_df, hide_index=True, use_container_width=True)
        
        elif service == "Cortex Analyst" and not analyst_df.empty:
            col1, col2 = st.columns(2)
            with col1:
                with st.container(border=True):
                    st.markdown("**ユーザー別クレジット**")
                    user_summary = analyst_df.groupby("USERNAME").agg({
                        "TOTAL_CREDITS": "sum",
                        "TOTAL_REQUESTS": "sum"
                    }).reset_index()
                    user_summary.columns = ["ユーザー", "クレジット", "リクエスト数"]
                    st.dataframe(user_summary, hide_index=True, use_container_width=True)
            with col2:
                with st.container(border=True):
                    st.markdown("**日別推移**")
                    st.bar_chart(analyst_df, x="USAGE_DATE", y="TOTAL_CREDITS")
            
            with st.container(border=True):
                st.markdown("**詳細データ**")
                st.dataframe(analyst_df, hide_index=True, use_container_width=True)
        
        elif service == "Cortex Search" and not search_df.empty:
            col1, col2 = st.columns(2)
            with col1:
                with st.container(border=True):
                    st.markdown("**サービス別クレジット**")
                    svc_summary = search_df.groupby("SERVICE_NAME").agg({
                        "TOTAL_CREDITS": "sum"
                    }).reset_index()
                    svc_summary.columns = ["サービス名", "クレジット"]
                    st.dataframe(svc_summary, hide_index=True, use_container_width=True)
            with col2:
                with st.container(border=True):
                    st.markdown("**消費タイプ別**")
                    type_summary = search_df.groupby("CONSUMPTION_TYPE").agg({
                        "TOTAL_CREDITS": "sum"
                    }).reset_index()
                    type_summary.columns = ["消費タイプ", "クレジット"]
                    st.dataframe(type_summary, hide_index=True, use_container_width=True)
            
            with st.container(border=True):
                st.markdown("**詳細データ**")
                st.dataframe(search_df, hide_index=True, use_container_width=True)
        
        elif service == "Cortex Fine-tuning" and not finetuning_df.empty:
            col1, col2 = st.columns(2)
            with col1:
                with st.container(border=True):
                    st.markdown("**モデル別クレジット**")
                    ft_summary = finetuning_df.groupby("MODEL_NAME").agg({
                        "TOTAL_CREDITS": "sum",
                        "TOTAL_TOKENS": "sum"
                    }).reset_index()
                    ft_summary.columns = ["モデル", "クレジット", "トークン"]
                    st.dataframe(ft_summary, hide_index=True, use_container_width=True)
            with col2:
                with st.container(border=True):
                    st.markdown("**日別推移**")
                    st.bar_chart(finetuning_df, x="USAGE_DATE", y="TOTAL_CREDITS")
            
            with st.container(border=True):
                st.markdown("**詳細データ**")
                st.dataframe(finetuning_df, hide_index=True, use_container_width=True)
        
        elif service == "Document Processing" and not docproc_df.empty:
            col1, col2 = st.columns(2)
            with col1:
                with st.container(border=True):
                    st.markdown("**関数別クレジット**")
                    dp_func_summary = docproc_df.groupby("FUNCTION_NAME").agg({
                        "TOTAL_CREDITS": "sum",
                        "TOTAL_PAGES": "sum",
                        "TOTAL_DOCUMENTS": "sum"
                    }).reset_index()
                    dp_func_summary.columns = ["関数", "クレジット", "ページ数", "ドキュメント数"]
                    st.dataframe(dp_func_summary, hide_index=True, use_container_width=True)
            with col2:
                with st.container(border=True):
                    st.markdown("**モデル別クレジット**")
                    dp_model_summary = docproc_df.groupby("MODEL_NAME").agg({
                        "TOTAL_CREDITS": "sum"
                    }).reset_index()
                    dp_model_summary.columns = ["モデル", "クレジット"]
                    st.dataframe(dp_model_summary, hide_index=True, use_container_width=True)
            
            with st.container(border=True):
                st.markdown("**詳細データ**")
                st.dataframe(docproc_df, hide_index=True, use_container_width=True)
        
        else:
            st.info("選択した期間にデータがありません。")

# フッター
st.divider()
st.caption(f"データ取得期間: {start_date} ~ {end_date} | 最終更新: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
