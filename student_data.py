from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_option_menu import option_menu


st.set_page_config(page_title="Student Result Analysis", layout="wide")

DATA_PATH = Path(__file__).parent / "Data" / "student_data.csv"
SUBJECT_ORDER = ["Math", "Science", "English", "SSt", "Hindi"]


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    df["Class"] = df["Class"].astype(str)
    return df


def get_grade(avg_marks: float) -> str:
    if avg_marks >= 90:
        return "A+"
    if avg_marks >= 80:
        return "A"
    if avg_marks >= 70:
        return "B"
    if avg_marks >= 60:
        return "C"
    if avg_marks >= 50:
        return "D"
    return "F"


def get_category(avg_marks: float) -> str:
    if avg_marks >= 90:
        return "Excellent"
    if avg_marks >= 75:
        return "Strong"
    if avg_marks >= 60:
        return "Average"
    return "Needs Support"


def build_student_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("Name")
        .agg(
            Class=("Class", "first"),
            Total_Marks=("Marks", "sum"),
            Average_Marks=("Marks", "mean"),
            Highest_Mark=("Marks", "max"),
            Lowest_Mark=("Marks", "min"),
            Subjects_Attempted=("Subject", "nunique"),
        )
        .reset_index()
    )
    summary["Average_Marks"] = summary["Average_Marks"].round(2)
    summary["Grade"] = summary["Average_Marks"].apply(get_grade)
    summary["Category"] = summary["Average_Marks"].apply(get_category)
    summary["Rank"] = summary["Total_Marks"].rank(method="dense", ascending=False).astype(int)
    summary = summary.sort_values(["Total_Marks", "Average_Marks"], ascending=False)
    return summary


st.title("Student Result Analysis")
st.write("Explore student marks, rankings, topper insights, and subject performance.")

df = load_data()
student_summary = build_student_summary(df)

with st.sidebar:
    selected = option_menu(
        menu_title="Menu",
        options=["Raw Data", "Student Result", "Topper", "Search Student", "Subject Analysis"],
        icons=["table", "bar-chart", "trophy", "search", "book"],
        default_index=0,
    )


if selected == "Raw Data":
    st.subheader("Raw Data")
    col1, col2, col3 = st.columns(3)
    col1.metric("Records", len(df))
    col2.metric("Students", df["Name"].nunique())
    col3.metric("Average Marks", round(df["Marks"].mean(), 2) if not df.empty else 0)
    st.dataframe(df, use_container_width=True)
    st.download_button(
        "Download filtered data",
        df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_student_data.csv",
        mime="text/csv",
    )

elif selected == "Student Result":
    st.subheader("Student Performance Summary")
    if student_summary.empty:
        st.info("No data available for the selected filters.")
    else:
        top_row = student_summary.iloc[0]
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Top Student", top_row["Name"])
        col2.metric("Top Total Marks", int(top_row["Total_Marks"]))
        col3.metric("Class Average", round(student_summary["Average_Marks"].mean(), 2))
        col4.metric("Pass Rate", f"{round((student_summary['Average_Marks'] >= 40).mean() * 100, 1)}%")

        st.dataframe(student_summary, use_container_width=True)

        fig = px.bar(
            student_summary,
            x="Name",
            y="Total_Marks",
            color="Category",
            hover_data=["Average_Marks", "Grade", "Rank"],
            title="Total Marks by Student",
        )
        st.plotly_chart(fig, use_container_width=True)

        pivot_df = (
            df.pivot_table(index="Name", columns="Subject", values="Marks", aggfunc="sum")
            .fillna(0)
            .reindex(columns=SUBJECT_ORDER, fill_value=0)
        )
        fig, ax = plt.subplots(figsize=(10, 5))
        pivot_df.plot(kind="bar", stacked=True, ax=ax)
        ax.set_title("Subject-wise Marks by Student")
        ax.set_xlabel("Student")
        ax.set_ylabel("Marks")
        ax.legend(title="Subject", bbox_to_anchor=(1.02, 1), loc="upper left")
        st.pyplot(fig)

elif selected == "Topper":
    st.subheader("Topper Insights")
    if student_summary.empty:
        st.info("No topper information available for the selected filters.")
    else:
        topper_row = student_summary.iloc[0]
        top_three = student_summary.head(3)[["Name", "Total_Marks", "Average_Marks", "Grade"]]
        col1, col2, col3 = st.columns(3)
        col1.metric("Topper", topper_row["Name"])
        col2.metric("Total Marks", int(topper_row["Total_Marks"]))
        col3.metric("Average Marks", topper_row["Average_Marks"])
        st.write(f"{topper_row['Name']} is currently leading with grade {topper_row['Grade']}.")
        st.dataframe(top_three, use_container_width=True)

        subject_topper = (
            df.loc[df.groupby("Subject")["Marks"].idxmax(), ["Subject", "Name", "Marks"]]
            .sort_values("Subject")
            .reset_index(drop=True)
        )
        st.markdown("#### Subject toppers")
        st.dataframe(subject_topper, use_container_width=True)

elif selected == "Search Student":
    st.subheader("Search Student")
    student_names = sorted(df["Name"].unique())
    selected_student = st.selectbox("Select a student", student_names) if student_names else None
    if not selected_student:
        st.info("No student data available.")
    else:
        student_data = df[df["Name"] == selected_student].copy()
        student_total = student_data["Marks"].sum()
        student_avg = round(student_data["Marks"].mean(), 2)
        class_avg = round(df["Marks"].mean(), 2)
        student_grade = get_grade(student_avg)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Student", selected_student)
        col2.metric("Total Marks", int(student_total))
        col3.metric("Average Marks", student_avg)
        col4.metric("Grade", student_grade)

        comparison = pd.DataFrame(
            {
                "Metric": ["Student Average", "Class Average"],
                "Marks": [student_avg, class_avg],
            }
        )
        fig = px.bar(comparison, x="Metric", y="Marks", color="Metric", title="Student vs Class Average")
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Subject performance")
        st.dataframe(student_data[["Subject", "Marks"]].sort_values("Subject"), use_container_width=True)

elif selected == "Subject Analysis":
    st.subheader("Subject Analysis")
    if df.empty:
        st.info("No subject data available.")
    else:
        subject_summary = (
            df.groupby("Subject")
            .agg(
                Students=("Name", "nunique"),
                Average_Marks=("Marks", "mean"),
                Highest_Mark=("Marks", "max"),
                Lowest_Mark=("Marks", "min"),
            )
            .reindex(SUBJECT_ORDER)
            .dropna(how="all")
            .reset_index()
        )
        subject_summary["Average_Marks"] = subject_summary["Average_Marks"].round(2)
        st.dataframe(subject_summary, use_container_width=True)

        col1, col2, col3 = st.columns(3)
        best_subject = subject_summary.sort_values("Average_Marks", ascending=False).iloc[0]
        weakest_subject = subject_summary.sort_values("Average_Marks", ascending=True).iloc[0]
        col1.metric("Best Subject", best_subject["Subject"])
        col2.metric("Best Average", best_subject["Average_Marks"])
        col3.metric("Weakest Subject", weakest_subject["Subject"])

        fig = px.bar(
            subject_summary,
            x="Subject",
            y="Average_Marks",
            color="Average_Marks",
            title="Average Marks by Subject",
        )
        st.plotly_chart(fig, use_container_width=True)

        subject_distribution = px.box(
            df,
            x="Subject",
            y="Marks",
            points="all",
            title="Marks Distribution by Subject",
        )
        st.plotly_chart(subject_distribution, use_container_width=True)
    