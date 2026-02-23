import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from textblob import TextBlob
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.platypus import Image as RLImage
from reportlab.platypus import HRFlowable
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

st.set_page_config(page_title="Mentor Performance Dashboard", layout="wide")
st.title("📊 Mentor Performance Analysis Dashboard")

uploaded_file = st.file_uploader("Upload Feedback CSV File", type=["csv"])

if uploaded_file is not None:

    df = pd.read_csv(uploaded_file)
    df.columns = df.columns.str.strip()
    st.success("File Uploaded Successfully!")

    rating_columns = [
        "How do you rate the availability of the mentor?",
        "How do you rate the response from the mentor?",
        "How do you rate the doubt clarification and quality of your discussion with the mentor?"
    ]

    feedback_col = "Overall Feedback/ Improvement Required (if any)"
    email_col = "Email Address"   # ✅ Added

    mentor_list = df["Mentor Name"].dropna().unique()
    selected_mentor = st.selectbox("Select Mentor", mentor_list)

    mentor_df = df[df["Mentor Name"] == selected_mentor].copy()
    total_feedback = len(mentor_df)

    st.subheader(f"📌 Performance Analysis for: {selected_mentor}")
    st.write("Total Feedback Received:", total_feedback)

    rating_figs = []
    avg_values = []

    metric_names = [
        "Avg Availability",
        "Avg Response",
        "Avg Doubt Clarification"
    ]

    # ================= RATING ANALYSIS =================

    for i, col in enumerate(rating_columns):

        mentor_df[col] = pd.to_numeric(mentor_df[col], errors="coerce")

        avg_rating = mentor_df[col].mean()
        total_responses = mentor_df[col].count()
        avg_values.append(round(avg_rating, 2))

        col1, col2 = st.columns(2)
        col1.metric(metric_names[i], round(avg_rating, 2))
        col2.metric("Total Responses", total_responses)

        rating_counts = mentor_df[col].value_counts().sort_index()

        fig, ax = plt.subplots()
        rating_counts.plot(kind='bar', ax=ax)

        for x, v in enumerate(rating_counts):
            ax.text(x, v + 0.1, str(v), ha='center', fontweight='bold')

        ax.set_title(col)
        ax.set_xlabel("Rating")
        ax.set_ylabel("Count")

        st.pyplot(fig)
        rating_figs.append(fig)

    overall_rating = round(sum(avg_values) / 3, 2)
    st.metric("Overall Rating", overall_rating)

    # ================= SENTIMENT ANALYSIS =================

    st.markdown("## 🧠 Sentiment Analysis")

    def get_sentiment(text):
        polarity = TextBlob(str(text)).sentiment.polarity
        if polarity > 0:
            return "Positive"
        elif polarity < 0:
            return "Negative"
        else:
            return "Neutral"

    sentiment_fig = None
    positive_count = negative_count = neutral_count = 0

    sentiment_df = mentor_df.dropna(subset=[feedback_col]).copy()

    if len(sentiment_df) > 0:

        sentiment_df["Sentiment"] = sentiment_df[feedback_col].apply(get_sentiment)
        sentiment_counts = sentiment_df["Sentiment"].value_counts()

        positive_count = sentiment_counts.get("Positive", 0)
        negative_count = sentiment_counts.get("Negative", 0)
        neutral_count = sentiment_counts.get("Neutral", 0)

        col1, col2, col3 = st.columns(3)
        col1.metric("Positive Reviews", positive_count)
        col2.metric("Negative Reviews", negative_count)
        col3.metric("Neutral Reviews", neutral_count)

        sentiment_fig, ax2 = plt.subplots()
        sentiment_counts.plot(kind="bar", ax=ax2)

        for x, v in enumerate(sentiment_counts):
            ax2.text(x, v + 0.1, str(v), ha='center', fontweight='bold')

        ax2.set_title("Sentiment Distribution")
        ax2.set_xlabel("Sentiment")
        ax2.set_ylabel("Count")

        st.pyplot(sentiment_fig)

        # ======= FILTER DROPDOWN =======

        st.markdown("### 📋 Review Details")

        sentiment_filter = st.selectbox(
            "Filter Reviews By Sentiment",
            ["All", "Positive", "Negative", "Neutral"]
        )

        filtered_df = sentiment_df.copy()

        if sentiment_filter != "All":
            filtered_df = filtered_df[
                filtered_df["Sentiment"] == sentiment_filter
            ]

        st.write(f"Total Reviews Shown: {len(filtered_df)}")

        # ✅ Email Address added here
        st.dataframe(
            filtered_df[[email_col, "Mentor Name", feedback_col, "Sentiment"]],
            use_container_width=True
        )

    # ================= SUMMARY TABLE =================

    st.markdown("## 📊 Overall Mentor Performance Summary")

    summary_list = []

    for mentor in df["Mentor Name"].dropna().unique():

        temp_df = df[df["Mentor Name"] == mentor].copy()

        for col in rating_columns:
            temp_df[col] = pd.to_numeric(temp_df[col], errors="coerce")

        avg1 = temp_df[rating_columns[0]].mean()
        avg2 = temp_df[rating_columns[1]].mean()
        avg3 = temp_df[rating_columns[2]].mean()

        overall_rating_summary = round((avg1 + avg2 + avg3) / 3, 2)

        summary_list.append({
            "Mentor": mentor,
            "Feedback": len(temp_df),
            "Availability": round(avg1, 2),
            "Response": round(avg2, 2),
            "Doubt Clarification": round(avg3, 2),
            "Overall": overall_rating_summary
        })

    summary_df = pd.DataFrame(summary_list)
    summary_df = summary_df.sort_values(by="Overall", ascending=False)

    st.dataframe(summary_df, use_container_width=True)

    # ================= PDF HELPERS =================

    def add_border(canvas_obj, doc):
        canvas_obj.saveState()
        width, height = A4
        margin = 20
        canvas_obj.setStrokeColor(colors.darkblue)
        canvas_obj.setLineWidth(3)
        canvas_obj.rect(margin, margin,
                        width - 2 * margin,
                        height - 2 * margin)
        canvas_obj.restoreState()

    def fig_to_image(fig):
        img_buffer = BytesIO()
        fig.savefig(img_buffer, format="png", bbox_inches="tight")
        img_buffer.seek(0)
        return img_buffer

    # ================= INDIVIDUAL PDF =================

    def generate_individual_pdf():

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        header_style = ParagraphStyle(
            name='HeaderStyle',
            parent=styles['Title'],
            fontSize=26,
            alignment=1,
            textColor=colors.red
        )

        subtitle_style = ParagraphStyle(
            name='SubtitleStyle',
            parent=styles['Heading2'],
            alignment=1,
            textColor=colors.darkblue
        )

        elements.append(Paragraph("Innomatics Research Labs", header_style))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Mentor Progress Report", subtitle_style))
        elements.append(Spacer(1, 20))
        elements.append(HRFlowable(width="80%", thickness=2, color=colors.grey))
        elements.append(Spacer(1, 20))

        elements.append(Paragraph(f"<b>Mentor Name:</b> {selected_mentor}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Total Number of Feedbacks: </b> {total_feedback}", styles["Normal"]))
        elements.append(Spacer(1, 20))

        table_data = [
            ["Performance Metric", "Average Rating"],
            ["Availability", avg_values[0]],
            ["Response", avg_values[1]],
            ["Doubt Clarification", avg_values[2]],
            [
                Paragraph("<b>Overall Rating</b>", styles["Normal"]),
                Paragraph(f"<b>{overall_rating}</b>", styles["Normal"])
            ]
        ]

        table = Table(table_data, colWidths=[3.5*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.darkblue),
            ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
            ('ALIGN',(0,0),(-1,-1),'CENTER'),
            ('GRID', (0,0), (-1,-1), 1, colors.grey)
        ]))

        elements.append(table)
        elements.append(Spacer(1, 25))

        for fig in rating_figs:
            img = fig_to_image(fig)
            elements.append(RLImage(img, width=400, height=250))
            elements.append(Spacer(1, 20))

        elements.append(Paragraph("<b>Sentiment Summary</b>", styles["Heading3"]))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"Positive Reviews: {positive_count}", styles["Normal"]))
        elements.append(Paragraph(f"Negative Reviews: {negative_count}", styles["Normal"]))
        elements.append(Paragraph(f"Neutral Reviews: {neutral_count}", styles["Normal"]))
        elements.append(Spacer(1, 15))

        if sentiment_fig:
            img = fig_to_image(sentiment_fig)
            elements.append(RLImage(img, width=400, height=250))

        doc.build(elements, onFirstPage=add_border, onLaterPages=add_border)
        buffer.seek(0)
        return buffer

    # ================= SUMMARY PDF =================

    def generate_summary_pdf():

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        header_style = ParagraphStyle(
            name='HeaderStyle',
            parent=styles['Title'],
            fontSize=26,
            alignment=1,
            textColor=colors.red
        )

        subtitle_style = ParagraphStyle(
            name='SubtitleStyle',
            parent=styles['Heading2'],
            alignment=1,
            textColor=colors.darkblue
        )

        elements.append(Paragraph("Innomatics Research Labs", header_style))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Overall Mentor Performance Summary Report", subtitle_style))
        elements.append(Spacer(1, 20))
        elements.append(HRFlowable(width="80%", thickness=2, color=colors.grey))
        elements.append(Spacer(1, 20))

        table_data = [summary_df.columns.tolist()] + summary_df.values.tolist()
        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.darkblue),
            ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
            ('GRID', (0,0), (-1,-1), 1, colors.grey),
            ('ALIGN',(0,0),(-1,-1),'CENTER')
        ]))

        elements.append(table)

        doc.build(elements, onFirstPage=add_border, onLaterPages=add_border)
        buffer.seek(0)
        return buffer

    st.download_button("📄 Download Individual Mentor PDF",
                       generate_individual_pdf(),
                       f"{selected_mentor}_Progress_Report.pdf",
                       "application/pdf")

    st.download_button("📄 Download Overall Summary PDF",
                       generate_summary_pdf(),
                       "Overall_Mentor_Performance_Summary.pdf",
                       "application/pdf")

else:
    st.info("Please upload a CSV file to begin.")