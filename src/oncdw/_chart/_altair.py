import altair as alt
import pandas as pd
import pydeck
import streamlit as st


def _chart_st_wrapper(chart, st_wrapper):
    if st_wrapper:
        return st.altair_chart(chart, width="stretch")
    else:
        return chart


class Altair:
    @staticmethod
    def time_series(
        df: pd.DataFrame,
        ylabel: str,
        color: str,
        shade: bool,
        st_wrapper: bool,
        interactive: bool = True,
    ):
        # --- CUSTOM OCEANOGRAPHIC AXIS CONFIGURATIONS ---
        # Multi-line array trick: Date on top, Time on bottom
        x_axis_custom = alt.Axis(
            title="UTC",
            titleFontWeight="bold",
            titleFontSize=14,
            labelAngle=0,               
            labelAlign="center",        
            labelExpr="[timeFormat(datum.value, '%d %b %Y'), timeFormat(datum.value, '%H:%M:%S')]",
            tickCount=8,
            # --- ADD THESE THREE LINES ---
            grid=True,               # Force vertical grid lines
            gridColor="#e0e0e0",     # Match the grey of the horizontal lines
            gridDash=[2, 2]          # Match the dashed style
        )

        y_axis_custom = alt.Axis(
            title=ylabel, 
            titleColor="black",         # Force black like the image (or use 'color' variable)
            titleFontWeight="bold",
            titleFontSize=14,
            tickCount=10                # Simulates minor grids by making major grids denser
        )
        # ------------------------------------------------

        if shade:
            df["label"] = ylabel
            band = (
                alt.Chart(df)
                .mark_errorband()
                .encode(
                    alt.Y("max:Q", axis=y_axis_custom).scale(zero=False),
                    alt.Y2("min:Q"),
                    alt.X("datetime:T", axis=x_axis_custom),
                    tooltip=alt.value(None),
                    color=alt.value(color),
                )
            )

            line = (
                alt.Chart(df)
                .mark_line(stroke=color)
                .encode(
                    alt.Y("avg:Q"),
                    alt.X("datetime:T"),
                    tooltip=[
                        alt.Tooltip(field="label", title="label"),
                        "min",
                        "max",
                        "avg",
                        alt.Tooltip(
                            "yearmonthdatehoursminutesseconds(datetime)",
                            title="datetime",
                        ),
                    ],
                )
            )

            chart = alt.layer(band, line)
        else:
            chart = (
                alt.Chart(df)
                .mark_line(stroke=color)
                .encode(
                    alt.X("datetime:T", axis=x_axis_custom),
                    alt.Y("avg:Q", axis=y_axis_custom).scale(zero=False),
                    tooltip=[
                        alt.Tooltip("avg:Q", title=ylabel),
                        alt.Tooltip(
                            "yearmonthdatehoursminutesseconds(datetime)",
                            title="datetime",
                        ),
                    ],
                )
            )

        if interactive:
            chart = chart.interactive()

        # Global config for the gridlines to apply to both X and Y
        chart = chart.configure_axis(
            grid=True,
            gridColor="#e0e0e0",
            gridDash=[2, 2],       # Dashed look similar to standard ocean plots
            labelFontSize=11
        )

        return _chart_st_wrapper(chart, st_wrapper)

    @staticmethod
    def time_series_two_sensors(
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
        interactive=True
    ):
        import altair as alt
        import pandas as pd

        # Check for explicit labels; otherwise, default to ylabel differentiation
        label1 = label1 or (ylabel1 if ylabel1 != ylabel2 else f"{ylabel1} (#1)")
        label2 = label2 or (ylabel2 if ylabel1 != ylabel2 else f"{ylabel2} (#2)")

        # --- Clean Oceanographic Axis Configuration ---
        x_axis_custom = alt.Axis(
            title="UTC",
            titleFontWeight="bold",
            titleFontSize=12,
            labelAngle=0,                           
            labelAlign="center",                    
            labelExpr="[timeFormat(datum.value, '%d %b %Y'), timeFormat(datum.value, '%H:%M:%S')]",
            tickCount=8,
            grid=True,                           
            gridColor="#e0e0e0",                 
            gridDash=[2, 2]                  
        )

        # --- 1. Prepare and Combine the Line Data ---
        df1_clean = df1[['datetime', 'avg']].copy().rename(columns={'avg': 'value'})
        df1_clean['Instrument'] = label1
        
        df2_clean = df2[['datetime', 'avg']].copy().rename(columns={'avg': 'value'})
        df2_clean['Instrument'] = label2
        
        combined_lines = pd.concat([df1_clean, df2_clean])

        # --- 2. Build the Comparison Chart (Blue vs Red) ---
        comparison_chart = alt.Chart(combined_lines).mark_line().encode(
            x=alt.X("datetime:T", axis=x_axis_custom),
            y=alt.Y("value:Q", axis=alt.Axis(title=ylabel1, titleFontWeight="bold", titleFontSize=12)).scale(zero=False),
            color=alt.Color("Instrument:N", scale=alt.Scale(domain=[label1, label2], range=["blue", "red"])),
            tooltip=["Instrument:N", "value:Q", alt.Tooltip("yearmonthdatehoursminutesseconds(datetime)", title="datetime")]
        ).properties(width="container", height=280)

        # --- 3. Compute the Absolute Variance (Resilient Time-Alignment) ---
        df1_sorted = df1[['datetime', 'avg']].sort_values('datetime').copy()
        df2_sorted = df2[['datetime', 'avg']].sort_values('datetime').copy()
        
        # Force identical timestamp precision type to prevent merge alignment crashes
        df1_sorted['datetime'] = df1_sorted['datetime'].astype('datetime64[ns]')
        df2_sorted['datetime'] = df2_sorted['datetime'].astype('datetime64[ns]')
        
        # merge aligns timestamps perfectly even if there are slight offsets
        merged = pd.merge(
            df1_sorted, 
            df2_sorted, 
            on='datetime', 
            how='outer', 
            suffixes=('_1', '_2')
        )
        merged['absolute_difference'] = (merged['avg_1'] - merged['avg_2']).abs()

        # --- 4. Build the Delta Deviation Chart ---
        diff_chart = alt.Chart(merged).mark_line(stroke="#4b0082").encode( # Dark Purple line
            x=alt.X("datetime:T", axis=x_axis_custom),
            y=alt.Y("absolute_difference:Q", axis=alt.Axis(title="Absolute Delta", titleFontWeight="bold", titleFontSize=12)).scale(zero=False),
            tooltip=[alt.Tooltip("absolute_difference:Q", title="Delta Margin"), alt.Tooltip("yearmonthdatehoursminutesseconds(datetime)", title="datetime")]
        ).properties(width="container", height=140)

        # --- 5. Synchronize Interactivity (X-Axis) and Stack Vertically ---
        if interactive:
            # A single shared selection links the timelines together perfectly.
            # Restricting it to ['x'] allows the Y-axes to scale independently.
            shared_time_axis = alt.selection_interval(
                bind='scales', 
                encodings=['x']
            )
            comparison_chart = comparison_chart.add_params(shared_time_axis)
            diff_chart = diff_chart.add_params(shared_time_axis)

        # Concatenate charts vertically and apply global axis aesthetics
        final_chart = alt.vconcat(comparison_chart, diff_chart).configure_axis(
            grid=True,
            gridColor="#e0e0e0",
            gridDash=[2, 2],
            labelFontSize=11
        )

        # Enable Interactivity globally on the stacked layout to avoid parameter duplication warnings
        if interactive:
            final_chart = final_chart.interactive()

        return _chart_st_wrapper(final_chart, st_wrapper)

    @staticmethod
    def time_series_multiple(df, st_wrapper):
        chart = (
            alt.Chart(df)
            .mark_line()
            .encode(
                x="datetime:T",
                y=alt.Y("avg:Q").scale(zero=False),
                color="label:N",
            )
            .interactive()
        )

        return _chart_st_wrapper(chart, st_wrapper)

    @staticmethod
    def table_archive_files(df, st_wrapper):
        if st_wrapper:
            return st.dataframe(
                df,
                column_config={
                    "dataProductCode": "DP Code",
                    "filename": st.column_config.LinkColumn(
                        "Filename",
                        display_text="https://.*filename=(.*?)&token=.*",
                    ),
                    "dateFrom": "From",
                    "dateTo": "To",
                    "uncompressedFileSize": "File Size",
                },
                width="stretch",
                hide_index=True,
            )
        else:
            return df

    @staticmethod
    def scatter_plot(df, st_wrapper):
        col1, col2 = df.columns[0], df.columns[1]

        chart = (
            alt.Chart(df)
            .mark_circle()
            .encode(
                alt.X(col1).scale(zero=False),
                alt.Y(col2).scale(zero=False),
                tooltip=[
                    col1,
                    col2,
                    alt.Tooltip(
                        "yearmonthdatehoursminutesseconds(sampleTimes)",
                        title="sampleTimes",
                    ),
                ],
            )
            .interactive()
        )

        return _chart_st_wrapper(chart, st_wrapper)

    @staticmethod
    def heatmap_archive_files(df, st_wrapper, marker_width=3, height_per_row=120):
        chart = (
            alt.Chart(df)
            .mark_rect(width=marker_width)
            .encode(
                x=alt.X("hoursminutes(dateFrom):T").title(None),
                y=alt.Y("monthdate(dateFrom):O").title(None),
                yOffset=alt.Row("dataProductCode:N").title(None),
                color="dataProductCode:N",
                href="filename:N",
                tooltip=[
                    alt.Tooltip(
                        "yearmonthdatehoursminutesseconds(dateFrom)", title="dateFrom"
                    ),
                    "dataProductCode",
                ],
            )
            .properties(height=height_per_row * df["dataProductCode"].nunique())
            .resolve_scale(x="independent")
            .interactive()
        )
        return _chart_st_wrapper(chart, st_wrapper)

    @staticmethod
    def map(df, initial_view_state, st_wrapper):
        point_layer = pydeck.Layer(
            "ScatterplotLayer",
            data=df,
            get_position=["lon", "lat"],
            get_color="[255, 0, 0]",
            radius_min_pixels=3,
            auto_highlight=True,
            pickable=True,
        )

        tooltip = []
        for key in [
            "locationCode",
            "location_code",
            "locationName",
            "location_name",
            "deviceCode",
            "device_code",
            "deviceName",
            "device_name",
        ]:
            if key in df.columns:
                tooltip.append(f"{key}: {{{key}}}")

        chart = pydeck.Deck(
            map_style=None,
            layers=point_layer,
            initial_view_state=initial_view_state,
            tooltip={
                "text": "\n".join(tooltip),
            },
        )
        if st_wrapper:
            return st.pydeck_chart(chart)
        else:
            return chart
