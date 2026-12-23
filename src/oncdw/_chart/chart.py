from typing import TYPE_CHECKING

import pandas as pd
import streamlit as st

from ._altair import Altair, _chart_st_wrapper

if TYPE_CHECKING:
    from .._client import ONCDW


def _show_latest_timestamp(
    df, ylabel, now, time_diff_threshold: pd.Timedelta | None = None
):
    time_diff_threshold = (
        time_diff_threshold if time_diff_threshold else pd.Timedelta(1, "h")
    )
    if not df["datetime"].dropna().empty:
        latest_df_timestamp = pd.Timestamp(df["datetime"].max())
        if latest_df_timestamp.tzinfo is not None:
            latest_df_timestamp = latest_df_timestamp.tz_convert("UTC").tz_localize(
                None
            )
        message = f"The latest UTC timestamp for {ylabel} is: {latest_df_timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
        time_diff: pd.Timedelta = now - latest_df_timestamp
        if time_diff < time_diff_threshold:
            show = st.info
        else:
            show = st.warning
            message = (
                f"{message}, which is {time_diff.total_seconds() / 3600:.2f} hours ago"
            )
        show(message)


class Chart:
    def __init__(self, client: "ONCDW") -> None:
        self._client = client

    def time_series(self, df, ylabel, color, shade, st_wrapper):
        _show_latest_timestamp(df, ylabel, self._client.now)
        return Altair.time_series(df, ylabel, color, shade, st_wrapper)

    def time_series_two_sensors(
        self,
        df1,
        ylabel1,
        sensor_type1,
        color1,
        df2,
        ylabel2,
        sensor_type2,
        color2,
        shade,
        st_wrapper,
        label1=None,
        label2=None,
    ):
        _show_latest_timestamp(df1, label1 or ylabel1, self._client.now)
        _show_latest_timestamp(df2, label2 or ylabel2, self._client.now)
        return Altair.time_series_two_sensors(
            df1,
            ylabel1,
            sensor_type1,
            color1,
            df2,
            ylabel2,
            sensor_type2,
            color2,
            shade,
            st_wrapper,
            label1=label1,
            label2=label2,
        )

    def compare_two_sensors(
        self,
        df1,
        ylabel1,
        sensor_type1,
        color1,
        df2,
        ylabel2,
        sensor_type2,
        color2,
        st_wrapper,
        label1=None,
        label2=None,
    ):
        chart = Altair.compare_two_sensors(
            df1,
            ylabel1,
            sensor_type1,
            color1,
            df2,
            ylabel2,
            sensor_type2,
            color2,
            False,
            label1=label1,
            label2=label2,
        )
        _show_latest_timestamp(df1, label1 or ylabel1, self._client.now)
        _show_latest_timestamp(df2, label2 or ylabel2, self._client.now)
        return _chart_st_wrapper(chart, st_wrapper)

    def time_series_multiple(
        self,
        df,
        st_wrapper,
    ):
        return Altair.time_series_multiple(df, st_wrapper)

    def table_archive_files(self, df, st_wrapper):
        return Altair.table_archive_files(df, st_wrapper)

    def heatmap_archive_files(self, df, st_wrapper):
        return Altair.heatmap_archive_files(df, st_wrapper)

    def image(self, url: str, st_wrapper: bool):
        if not st_wrapper:
            return url
        return st.image(url)

    def scatter_plot(self, df, st_wrapper):
        return Altair.scatter_plot(df, st_wrapper)

    def map(self, df, initial_view_state, st_wrapper):
        return Altair.map(
            df,
            initial_view_state=initial_view_state,
            st_wrapper=st_wrapper,
        )
