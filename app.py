import os
import json
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
import pdfplumber
from docx import Document
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

st.set_page_config(page_title="AI Test Case Generator", layout="wide")

st.title("🤖 AI Test Case Generator")
st.write("Generate software test cases using Requirements, Website URL, Bug Details, PDF/DOCX, and Screenshots.")

website_url = st.text_input(
    "🌐 Website / Page URL",
    placeholder="https://example.com/login"
)

uploaded_file = st.file_uploader(
    "📄 Upload Requirement Document (PDF / DOCX)",
    type=["pdf", "docx"]
)

requirement = st.text_area(
    "📝 Enter Requirement",
    height=180,
    placeholder="Example: Login page should allow users to login using mobile number and password."
)

bug_description = st.text_area(
    "🐞 Bug Description (Optional)",
    height=120,
    placeholder="Example: Login button is not clickable after entering valid credentials."
)

uploaded_image = st.file_uploader(
    "📷 Upload Screenshot / UI Image (Optional)",
    type=["png", "jpg", "jpeg"]
)

if uploaded_image is not None:
    st.image(uploaded_image, caption="Uploaded Screenshot", width=500)


def read_pdf(file):
    text = ""

    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

    return text


def read_docx(file):
    doc = Document(file)
    text = ""

    for para in doc.paragraphs:
        text += para.text + "\n"

    return text


file_requirement = ""

if uploaded_file is not None:
    if uploaded_file.name.endswith(".pdf"):
        file_requirement = read_pdf(uploaded_file)

    elif uploaded_file.name.endswith(".docx"):
        file_requirement = read_docx(uploaded_file)

    st.success("Requirement document loaded successfully.")

    with st.expander("View Extracted Requirement"):
        st.write(file_requirement)


def generate_test_cases(requirement, file_requirement, website_url, bug_description):
    prompt = f"""
You are a Senior QA Engineer.

Generate software test cases based on the details below.

Website URL:
{website_url}

Requirement Document:
{file_requirement}

Additional Requirement:
{requirement}

Bug Description:
{bug_description}

Return ONLY valid JSON array.

Each object should have these exact keys:
TC ID, Module, Feature, Test Scenario, Test Steps,
Expected Result, Actual Result, Status, Severity, Priority, Remarks.

Generate 15 beginner-friendly test cases.
Include functional, positive, negative, UI, boundary, regression, and basic security test cases.
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()

    return json.loads(text)


if st.button("Generate Test Cases"):
    if (
        requirement.strip() == ""
        and file_requirement.strip() == ""
        and bug_description.strip() == ""
        and website_url.strip() == ""
    ):
        st.warning("Please enter requirement, upload document, enter website URL, or bug description.")
    else:
        with st.spinner("Generating test cases..."):
            try:
                test_cases = generate_test_cases(
                    requirement,
                    file_requirement,
                    website_url,
                    bug_description
                )

                df = pd.DataFrame(test_cases)

                st.success("Test cases generated successfully!")
                st.dataframe(df, use_container_width=True)

                excel_file = "test_cases.xlsx"
                df.to_excel(excel_file, index=False)

                with open(excel_file, "rb") as file:
                    st.download_button(
                        label="Download Excel",
                        data=file,
                        file_name="test_cases.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )

            except Exception as e:
                st.error("Error while generating test cases.")
                st.write(e)